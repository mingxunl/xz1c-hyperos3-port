import sys, os
sys.path.insert(0, r"D:\hz")
import make_shim as M
tpl = M.parse(M.T17)
shim = open(r"D:\hz\boot_build\ramdisk_shim2.img","rb").read()
print("shim2 ramdisk", len(shim))
for nm, dtp in [("D3", r"D:\hz\lilac_dtb.bin"), ("A3", None)]:
    k = M.parse(M.SAGIT)['kernel']
    dtb = open(dtp,'rb').read() if dtp else b''
    p = os.path.join(r"D:\hz\boot_build", "boot_v%s.img" % nm)
    M.build_boot(tpl, k, shim, dtb, tpl['cmd'], p)
    print("[%s] -> %d bytes (dt %d)" % (nm, os.path.getsize(p), len(dtb)))
    M.verify(p)
