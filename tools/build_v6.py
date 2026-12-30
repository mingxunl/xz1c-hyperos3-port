import sys, os, zlib
sys.path.insert(0, r"D:\hz")
import make_shim as M

tpl = M.parse(M.T17)
probe_rd = open(r"D:\hz\boot_build\ramdisk_probe.img", "rb").read()

k_all = M.parse(M.SAGIT)['kernel']
o = zlib.decompressobj(16 + zlib.MAX_WBITS); raw_k = o.decompress(k_all)
kgz = k_all[:len(k_all) - len(o.unused_data)]
sagit_dt = o.unused_data
lilac = open(r"D:\hz\lilac_dtb.bin", "rb").read()
k_dual = kgz + sagit_dt + lilac
k_lilac = kgz + lilac

print("gz %d + sagit DT %d + lilac DT %d = %d" % (len(kgz), len(sagit_dt), len(lilac), len(k_dual)))

cases = [
    ("P2", k_dual, probe_rd, tpl['cmd'], "探测版·双DT·permissive"),
    ("P3", k_dual, probe_rd, tpl['cmd'].replace("selinux=permissive", "selinux=disabled"), "探测版·双DT·disabled"),
    ("P4", k_lilac, probe_rd, tpl['cmd'], "探测版·仅lilac DT·permissive"),
]
for nm, k, rd, cmd, desc in cases:
    p = r"D:\hz\boot_build\boot_v%s.img" % nm
    M.build_boot(tpl, k, rd, b'', cmd, p)
    b = M.parse(p)
    c = zlib.decompressobj(16 + zlib.MAX_WBITS)
    r = c.decompress(b['kernel'])
    print("[%s] %s -> %d 字节；解压 %d，附加 %d（%s）" % (
        nm, desc, os.path.getsize(p), len(r), len(c.unused_data), c.unused_data[:4].hex()))
    assert len(r) == len(raw_k)
    assert c.unused_data[:4] == b'\xd0\r\xfe\xed'
