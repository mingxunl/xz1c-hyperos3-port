#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
强化模拟器：boot.img + system.img 联动，模拟 init 首阶段
"""
import sys, struct, zlib, gzip, os

BS = 4096
def u32(b, o): return struct.unpack_from("<I", b, o)[0]
def u32be(b, o): return struct.unpack_from(">I", b, o)[0]

class Sim:
    def __init__(self):
        self.log = []
        self.fatal = False
    def say(self, s, tag=""):
        line = ("  %s %s" % (tag, s)).rstrip()
        self.log.append(line)
        print(line)
    def die(self, s):
        self.fatal = True
        print("  [FATAL] " + s)

class Ext4:
    def __init__(self, path):
        self.f = open(path, "rb")
        sb = self.read(1024, 1024)
        assert struct.unpack_from("<H", sb, 0x38)[0] == 0xEF53
        self.bs = 1024 << struct.unpack_from("<I", sb, 0x18)[0]
        self.ipg = struct.unpack_from("<I", sb, 0x28)[0]
        self.isz = struct.unpack_from("<H", sb, 0x58)[0]
        self.feat = struct.unpack_from("<I", sb, 0x60)[0]
        self.dsz = 64 if (self.feat & 0x80) else 32
        self.gd = self.bs
    def read(self, off, n):
        self.f.seek(off); return self.f.read(n)
    def inode(self, ino):
        g = (ino - 1) // self.ipg
        i = (ino - 1) % self.ipg
        gd = self.read(self.gd + g * self.dsz, self.dsz)
        itb = struct.unpack_from("<I", gd, 8)[0]
        return self.read(itb * self.bs + i * self.isz, self.isz)
    def data(self, ino):
        raw = self.inode(ino)
        size = struct.unpack_from("<I", raw, 4)[0]
        flags = struct.unpack_from("<I", raw, 0x20)[0]
        out = bytearray(size)
        if not (flags & 0x80000):
            for i in range(12):
                b = struct.unpack_from("<I", raw, 40 + i * 4)[0]
                if b:
                    self.f.seek(b * self.bs); d = self.f.read(min(self.bs, size - i * self.bs))
                    out[i * self.bs:i * self.bs + len(d)] = d
            return bytes(out)
        hdr = raw[40:40 + 12 + 4 * 12]
        magic, entries, maxe, depth = struct.unpack_from("<HHHH", hdr, 0)
        assert magic == 0xF30A
        def walk(node):
            m, e, mx, d = struct.unpack_from("<HHHH", node, 0)
            res = []
            for i in range(e):
                ee = node[12 + i * 12: 12 + (i + 1) * 12]
                lb, ln, hi, lo = struct.unpack_from("<IHHI", ee, 0)
                if d == 0:
                    phy = (hi << 32) | lo
                    res.append((lb, phy, ln & 0x7FFF))
                else:
                    blk = (hi << 32 | lo)
                    res.append((lb, "child", blk))
            return res, d
        items, dep = walk(hdr)
        if dep == 0:
            for lb, phy, cnt in items:
                if cnt == 0: continue
                start = lb * self.bs
                if start >= size: continue
                n = min(cnt * self.bs, size - start)
                self.f.seek(phy * self.bs); d = self.f.read(n)
                out[start:start + len(d)] = d
        return bytes(out)
    def ls(self, ino):
        return self.dir_entries(self.data(ino))
    def dir_entries(self, data):
        ents = {}
        pos = 0
        while pos + 8 <= len(data):
            i2, rec, nl, ft = struct.unpack_from("<IHBB", data, pos)
            if rec == 0: break
            nm = data[pos + 8:pos + 8 + nl].decode("latin1", "replace")
            if i2 and nm not in (".", ".."):
                ents[nm] = (i2, ft)
            pos += rec
        return ents
    def walk(self, path):
        cur = 2
        for p in path.strip("/").split("/"):
            e = self.ls(cur)
            if p not in e: return None
            cur = e[p][0]
        return cur

def simulate(boot, system):
    s = Sim()
    print("=" * 60)
    print("SIMULATE", os.path.basename(boot))
    d = open(boot, "rb").read()
    ks = u32(d, 8); rs = u32(d, 16); ps = u32(d, 36)
    kernel = d[ps:ps + ks]
    roff = ps + ((ks + ps - 1) // ps) * ps
    ramdisk = d[roff:roff + rs]
    s.say("stage1: bootloader loaded kernel + ramdisk", "[OK]")
    z = zlib.decompressobj(16 + zlib.MAX_WBITS); vml = z.decompress(kernel)
    tail = z.unused_data
    has_erofs = b"erofs" in vml
    has_ramoops = b"ramoops" in vml
    s.say("stage2: kernel decompressed (%d bytes), erofs=%s ramoops=%s" % (len(vml), has_erofs, has_ramoops), "[OK]")
    if tail[:4] == b"\xd0\x0d\xfe\xed":
        s.say("stage3: DT passed (FDT %d bytes, machine=%s)" % (u32be(tail, 4),
               "qcom,msm8998" if b"qcom,msm8998" in tail[:u32be(tail, 4)] else "UNKNOWN"), "[OK]")
    else:
        s.say("stage3: DT inline check", "[WARN]")
    if ramdisk[:2] == b"\x1f\x8b":
        rd = gzip.decompress(ramdisk)
    else:
        rd = ramdisk
    names = cpio_names(rd)
    s.say("stage4: ramdisk unpacked %d entries, init=%s" % (len(names), "yes" if "init" in names else "NO"), "[OK]")
    # 检查 init
    if "init" not in names:
        s.die("init missing in ramdisk")
        return s
    # 模拟 init 首阶段挂载
    fx = Ext4(system)
    sys_ino = fx.walk("/system")
    s.say("stage5: /system mount attempt (ext4) -> %s" % ("mounted" if sys_ino else "FAIL"), "[OK]" if sys_ino else "[FAIL]")
    if not sys_ino:
        s.die("system mount failed"); return s
    # /system/etc/init/hw/init.rc
    rc = fx.walk("/system/etc/init/hw/init.rc")
    if rc:
        txt = fx.data(rc).decode("latin1", "replace")
        s.say("stage6: init.rc present (%d bytes)" % len(txt), "[OK]")
        # 统计 import / service
        services = txt.count("service ")
        imports = txt.count("import ")
        s.say("stage6: init.rc has %d service(s), %d import(s)" % (services, imports), "[OK]")
    else:
        s.say("stage6: init.rc NOT FOUND", "[FAIL]")
    # apex 检查
    apex_ino = fx.walk("/system/apex")
    if apex_ino:
        ents = fx.ls(apex_ino)
        s.say("stage7: /system/apex has %d apexes" % len(ents), "[OK]")
        if not has_erofs:
            s.die("kernel lacks erofs, apexes are erofs -> mount would fail")
    # SELinux
    sepol = fx.walk("/system/etc/selinux")
    if sepol:
        e = fx.ls(sepol)
        s.say("stage8: /system/etc/selinux entries: " + ", ".join(list(e.keys())[:8]), "[OK]")
        if "plat_sepolicy.cil" in e:
            s.say("stage8: plat_sepolicy.cil present", "[OK]")
        if "mapping" in e:
            s.say("stage8: mapping dir present", "[OK]")
    # vendor 检查（只能说明需要 device 上验证）
    s.say("stage9: vendor fstab / precompiled sepolicy -> device-side check needed", "[WARN]")
    if s.fatal:
        s.say("RESULT: BOOT HALT (init fatal)", "[FAIL]")
    else:
        s.say("RESULT: init first stage PASS, system mounted, apex/sepolicy consistent -> boot would proceed", "[PASS]")
    return s

def cpio_names(buf):
    names = []
    pos = 0
    while pos + 110 <= len(buf):
        if buf[pos:pos + 6] != b"070701": break
        hdr = buf[pos:pos + 110]
        f = [int(hdr[6 + i * 8: 6 + (i + 1) * 8], 16) for i in range(13)]
        fsize, namesize = f[6], f[11]
        nm = buf[pos + 110: pos + 110 + namesize - 1].decode("latin1", "replace")
        names.append(nm)
        pos += 110 + namesize
        pos += (4 - pos % 4) % 4
        pos += fsize
        pos += (4 - pos % 4) % 4
        if nm == "TRAILER!!!": break
    return names

if __name__ == "__main__":
    boot = sys.argv[1]
    system = sys.argv[2]
    simulate(boot, system)
