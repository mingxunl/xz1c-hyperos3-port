#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""离线启动模拟器：按真实 bootloader 流程加载 boot.img 并输出启动日志。"""
import sys, struct, gzip, os, zlib

def u32(b, o): return struct.unpack_from("<I", b, o)[0]
def u32be(b, o): return struct.unpack_from(">I", b, o)[0]

class BootSim:
    def __init__(self, path, system_img=None):
        self.path = path
        self.system_img = system_img
        self.issues = []
    def say(self, s): print(s)
    def warn(self, s):
        self.issues.append(("WARN", s)); print("  [WARN] " + s)
    def fail(self, s):
        self.issues.append(("FAIL", s)); print("  [FAIL] " + s)

    def check_dtb(self, dtb, label):
        if dtb[:4] != b"\xd0\x0d\xfe\xed":
            self.fail("[dtb] %s not FDT" % label); return
        total = u32be(dtb, 4)
        self.say("  [dtb] %s total=%d avail=%d" % (label, total, len(dtb)))
        if total > len(dtb):
            self.fail("[dtb] truncated: need %d have %d" % (total, len(dtb))); return
        s = dtb[:total]
        self.say("  [dtb] compatible qcom,msm8998: %s" % ("yes" if b"qcom,msm8998" in s else "NO"))
        if b"qcom,msm8998" not in s: self.warn("dtb missing qcom,msm8998")
        self.say("  [dtb] ramoops: %s" % ("yes" if b"ramoops" in s else "no"))
        self.say("  [dtb] removed-dma-pool: %s" % ("yes" if b"removed-dma-pool" in s else "no"))
        for mk in (b"somc,lilac", b"sony"):
            if mk in s: self.say("  [dtb] marker %s: yes" % mk.decode())

    def run(self):
        p = self.path
        if not os.path.exists(p):
            self.fail("missing " + p); return False
        d = open(p, "rb").read()
        self.say("BOOT %s (%d bytes)" % (os.path.basename(p), len(d)))
        if d[:8] != b"ANDROID!":
            self.fail("bad magic"); return False
        ks = u32(d, 8); kaddr = u32(d, 12)
        rs = u32(d, 16); raddr = u32(d, 20)
        ss = u32(d, 24); saddr = u32(d, 28)
        tags = u32(d, 32); page = u32(d, 36)
        hv = u32(d, 40); osv = u32(d, 44)
        name = d[48:64].split(b"\x00")[0].decode("latin1", "replace")
        self.say("  header: kernel=%d@%#x ramdisk=%d@%#x page=%d name=%s loader=%d imgver=%#x"
                 % (ks, kaddr, rs, raddr, page, name, hv, osv))
        koff = page
        roff = page + ((ks + page - 1) // page) * page
        self.say("  segments: kernel@%#x ramdisk@%#x end=%#x img=%#x" % (koff, roff, roff + rs, len(d)))
        if roff + rs > len(d):
            self.warn("ramdisk beyond file")
        kernel = d[koff:koff + ks]
        ramdisk = d[roff:roff + rs]

        self.say("  [kernel] magic " + kernel[:4].hex())
        vml = None; tail = b""
        if kernel[:2] == b"\x1f\x8b":
            try:
                z = zlib.decompressobj(16 + zlib.MAX_WBITS)
                vml = z.decompress(kernel)
                tail = z.unused_data
                self.say("  [kernel] gzip -> %d bytes, tail %d" % (len(vml), len(tail)))
            except Exception as e:
                self.fail("gzip fail: %s" % e); return False
        else:
            vml = kernel
        if vml[:4] == b"\x7fELF":
            self.say("  [kernel] ELF64=%d" % (vml[4] == 2))
        elif len(vml) > 60 and vml[56:60] == b"ARM\x64":
            self.say("  [kernel] ARM64 Image header ok, size=%d" % len(vml))
        else:
            self.fail("not ELF/Image: %s" % vml[:4].hex())
        for key, label in [(b"erofs", "erofs"), (b"ramoops", "ramoops"), (b"pstore", "pstore"),
                           (b"ext4", "ext4"), (b"f2fs", "f2fs")]:
            self.say("  [kernel] %s: %s" % (label, "yes" if key in vml else "no"))

        if tail[:4] == b"\xd0\x0d\xfe\xed":
            self.check_dtb(tail, "tail")
        else:
            idx = vml.find(b"\xd0\x0d\xfe\xed")
            if idx >= 0:
                self.check_dtb(vml[idx:], "inline@%#x" % idx)
            else:
                self.warn("no FDT found")

        self.say("  [ramdisk] magic " + ramdisk[:4].hex())
        rd = None
        if ramdisk[:2] == b"\x1f\x8b":
            rd = gzip.decompress(ramdisk)
        elif ramdisk[:4] == b"\x02\x21\x4c\x18":
            self.say("  [ramdisk] LZ4 (recognized)")
        elif ramdisk[:3] == b"\x5d\x00\x00":
            self.say("  [ramdisk] LZMA (recognized)")
        else:
            rd = ramdisk
        if rd is not None:
            self.say("  [ramdisk] size %d" % len(rd))
            names = cpio_names(rd)
            self.say("  [ramdisk] entries %d" % len(names))
            self.say("  [ramdisk] first: " + ", ".join(names[:10]))
            if "init" in names: self.say("  [ramdisk] init: FOUND")
            else: self.warn("no init in ramdisk")

        if self.system_img and os.path.exists(self.system_img):
            h = open(self.system_img, "rb").read(4096)
            m = struct.unpack_from("<H", h, 0x438)[0]
            if m == 0xEF53: self.say("  [system] ext4 magic: ok")
            else: self.fail("system not ext4 (%#x)" % m)

        ok = not any(t == "FAIL" for t, _ in self.issues)
        return ok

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

def main():
    boot = sys.argv[1]
    sysimg = sys.argv[2] if len(sys.argv) > 2 else None
    sim = BootSim(boot, sysimg)
    ok = sim.run()
    print("\nRESULT:", "BOOTABLE(structural)" if ok else "FAIL")
    if sim.issues: print("ISSUES:", sim.issues)
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
