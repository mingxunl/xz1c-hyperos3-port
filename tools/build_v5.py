import sys, os, zlib
sys.path.insert(0, r"D:\hz")
import make_shim as M
tpl = M.parse(M.T17)
shim = open(r"D:\hz\boot_build\ramdisk_shim2.img","rb").read()
k_all = M.parse(M.SAGIT)['kernel']
o = zlib.decompressobj(16 + zlib.MAX_WBITS); o.decompress(k_all)
kgz = k_all[:len(k_all)-len(o.unused_data)]
sagit_dt = o.unused_data
lilac = open(r"D:\hz\lilac_dtb.bin","rb").read()
k_both = kgz + sagit_dt + lilac          # 两个 DT 都附加，交给 bootloader 按 board-id 选
print("双DT 内核段 %d = gz %d + sagit %d + lilac %d" % (len(k_both), len(kgz), len(sagit_dt), len(lilac)))
for nm, cmd in [("G3", tpl['cmd']), ("G4", tpl['cmd'].replace("selinux=permissive","selinux=disabled"))]:
    p = r"D:\hz\boot_build\boot_v%s.img" % nm
    M.build_boot(tpl, k_both, shim, b'', cmd, p)
    b = M.parse(p)
    c = zlib.decompressobj(16 + zlib.MAX_WBITS); r = c.decompress(b['kernel'])
    print("[%s] %d 字节，解压 %d，剩余 %d（两个DT：%d + %d）" % (nm, os.path.getsize(p), len(r), len(c.unused_data), len(sagit_dt), len(lilac)))
    # 附加区里第二个 DT 的偏移
    u = c.unused_data
    print("    第一个 DT magic %s 长度 %d；第二个 DT magic %s" % (u[:4].hex(), len(sagit_dt), u[len(sagit_dt):len(sagit_dt)+4].hex()))
