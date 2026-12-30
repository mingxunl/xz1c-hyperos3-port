import sys, os, struct, gzip, glob, hashlib
sys.path.insert(0, r"D:\hz")
import make_shim as M

# mkbootimg header v0 字段顺序：
# kernel_size, kernel_addr, ramdisk_size, ramdisk_addr, second_size, second_addr,
# tags_addr, page_size, header_version, os_version
# msm8998 机型把 DT 放在 second 段（f[4]）

def check(p):
    d = open(p, 'rb').read()
    if d[:8] != b'ANDROID!':
        return "顶部魔数不是 ANDROID!"
    f = struct.unpack_from('<10I', d, 8)
    ks, ka, rs, ra, ss, sa, tags, ps, hv, osv = f
    err = []
    if ps not in (2048, 4096, 8192, 16384, 65536) or (ps & (ps - 1)):
        err.append("page size 非法 %d" % ps)
    if hv != 0:
        err.append("header_version=%d，非 v0" % hv)
    cmd = d[64:576]
    n = len(cmd.rstrip(b'\x00'))
    if n >= 512:
        err.append("cmdline 占满 512 字节没有结束符")
    p2 = lambda n: (n + ps - 1) // ps * ps
    o_k = ps
    o_r = o_k + p2(ks)
    o_t = o_r + p2(rs)
    end = o_t + p2(ss)
    if end != len(d):
        err.append("文件长度 %d 与计算值 %d 差 %d" % (len(d), end, len(d) - end))
    k = d[o_k:o_k + ks]
    if k[:2] != b'\x1f\x8b':
        err.append("内核不是 gzip")
        raw_k = b''
    else:
        import zlib as _z
        c = _z.decompressobj(16 + _z.MAX_WBITS)
        try:
            raw_k = c.decompress(k)
        except Exception as e:
            err.append("内核解压失败 %s" % e); raw_k = b''
        if c.unused_data and c.unused_data[:4] == b'\xd0\r\xfe\xed':
            ap = len(c.unused_data)
            if ap not in (409240, 479004, 888244):
                err.append("附加 DT 长度异常 %d" % ap)
    rd = d[o_r:o_r + rs]
    try:
        raw_rd = gzip.decompress(rd)
    except Exception as e:
        err.append("ramdisk 解压失败 %s" % e); raw_rd = b''
    ents = {}
    if raw_rd:
        for e in M.walk_cpio(raw_rd):
            ents[e['name']] = e
    for need in ('init', 'init.real', 'bin/busybox'):
        if need not in ents:
            err.append("缺 %s" % need)
    if 'init.real' in ents and ents['init.real']['data'][:4] != b'\x7fELF':
        err.append("init.real 不是 ELF")
    if 'bin/busybox' in ents:
        bb = ents['bin/busybox']['data']
        if bb[:4] != b'\x7fELF': err.append("busybox 不是 ELF")
        if bb != open(M.BB, 'rb').read(): err.append("busybox 与源文件不一致")
        if (ents['bin/busybox']['mode'] & 0o777) != 0o755: err.append("busybox 权限不是 755")
    if 'init' in ents:
        sc = ents['init']['data']
        if not sc.startswith(b'#!/bin/busybox sh'): err.append("init 不是 busybox 脚本")
        if (ents['init']['mode'] & 0o777) != 0o750: err.append("init 权限不是 750")
    if ss:
        dt = d[o_t:o_t + ss]
        if dt[:4] != b'\xd0\r\xfe\xed':
            err.append("DT 不是 FDT")
        else:
            tot = struct.unpack_from('>I', dt, 4)[0]
            if tot != ss:
                err.append("FDT 声明 %d != second_size %d" % (tot, ss))
            if b'android,fstab' not in dt:
                err.append("DT 里没有 android,fstab 节点")
    sel = "disabled" if b'selinux=disabled' in cmd else ("permissive" if b'permissive' in cmd else "未设")
    hw = "lilac" if b'hardware=lilac' in cmd else ("qcom" if b'hardware=qcom' in cmd else "?")
    return dict(ps=ps, ks=ks, rs=rs, ss=ss, kd=len(raw_k), n=len(ents),
                sel=sel, hw=hw, err=err)

files = sorted(glob.glob(r"D:\hz\boot_build\boot_v*.img"))
print("%-16s %5s %10s %9s %8s %5s %-11s %-6s %s" % ("镜像", "page", "内核", "ramdisk", "DT", "条目", "SELinux", "hw", "结果"))
bad = 0
for p in files:
    r = check(p)
    if isinstance(r, str):
        print("%-16s %s" % (os.path.basename(p), r)); bad += 1; continue
    if r['err']: bad += 1
    print("%-16s %5d %10d %9d %8d %5d %-11s %-6s %s" % (
        os.path.basename(p), r['ps'], r['ks'], r['rs'], r['ss'], r['n'], r['sel'], r['hw'],
        "OK" if not r['err'] else "!! " + "; ".join(r['err'])))
print("\n共 %d 个镜像，问题 %d 个" % (len(files), bad))
