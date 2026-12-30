import sys, os
sys.path.insert(0, r"D:\hz")
import make_shim as M
tpl = M.parse(M.T17)
shim = open(r"D:\hz\boot_build\ramdisk_shim2.img","rb").read()
A16CMD = tpl['cmd']
cases = [
  ("D2", "sagit", r"D:\hz\lilac_dtb.bin", A16CMD, "sagit内核 + lilac DT + shim2"),
  ("A2", "sagit", None, A16CMD, "sagit内核 无DT + shim2"),
  ("B2", "sagit", None, A16CMD.replace("selinux=permissive","selinux=disabled"), "sagit内核 无DT + disabled + shim2"),
]
for nm, ksrc, dtp, cmd, desc in cases:
    k = M.parse(M.SAGIT)['kernel'] if ksrc=="sagit" else tpl['kernel']
    dtb = open(dtp,'rb').read() if dtp else b''
    p = os.path.join(r"D:\hz\boot_build", "boot_v%s.img" % nm)
    M.build_boot(tpl, k, shim, dtb, cmd, p)
    print("[%s] %s -> %d bytes (dt %d)" % (nm, desc, os.path.getsize(p), len(dtb)))
    b = M.verify(p)
