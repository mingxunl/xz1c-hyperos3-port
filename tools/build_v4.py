import sys, os, zlib
sys.path.insert(0, r"D:\hz")
import make_shim as M

tpl = M.parse(M.T17)
shim = open(r"D:\hz\boot_build\ramdisk_shim2.img", "rb").read()
sg = M.parse(M.SAGIT)
k_all = sg['kernel']

# 1. 找出 gz 流真正结束的位置（后面跟的是附加 DT）
o = zlib.decompressobj(16 + zlib.MAX_WBITS)
raw = o.decompress(k_all)
kgz_len = len(k_all) - len(o.unused_data)
appended = o.unused_data
print("sagit 内核段 %d 字节；gzip 部分 %d；附加 DT %d（magic %s）" % (
    len(k_all), kgz_len, len(appended), appended[:4].hex()))
print("解压后内核 %d 字节" % len(raw))

kgz = k_all[:kgz_len]
lilac = open(r"D:\hz\lilac_dtb.bin", "rb").read()
print("lilac DT %d 字节" % len(lilac))

# 2. 剥掉 sagit DT，换成 lilac DT，重新拼内核段
k_new = kgz + lilac
print("新内核段 %d 字节（gz %d + lilac DT %d）" % (len(k_new), len(kgz), len(lilac)))

cases = [
    ("G1", tpl['cmd'], "sagit gz + lilac DT（替换附加DT） + permissive"),
    ("G2", tpl['cmd'].replace("selinux=permissive", "selinux=disabled"),
     "同上 + disabled"),
]
for nm, cmd, desc in cases:
    p = r"D:\hz\boot_build\boot_v%s.img" % nm
    M.build_boot(tpl, k_new, shim, b'', cmd, p)
    print("[%s] %s -> %d 字节" % (nm, desc, os.path.getsize(p)))
    b = M.parse(p)
    chk = zlib.decompressobj(16 + zlib.MAX_WBITS)
    r2 = chk.decompress(b['kernel'])
    print("   校验：解压 %d 字节，剩余 %d 字节，剩余 magic %s" % (
        len(r2), len(chk.unused_data), chk.unused_data[:4].hex()))
    assert len(r2) == len(raw)
    assert chk.unused_data[:4] == b'\xd0\r\xfe\xed'
    assert len(chk.unused_data) == len(lilac)
