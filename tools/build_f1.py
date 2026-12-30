import sys, os
sys.path.insert(0, r"D:\hz")
import make_shim as M
tpl = M.parse(M.T17)
shim = open(r"D:\hz\boot_build\ramdisk_shim2.img","rb").read()
cmd = tpl['cmd'].replace("androidboot.selinux=permissive","androidboot.selinux=disabled")
k = M.parse(M.SAGIT)['kernel']
dtb = open(r"D:\hz\lilac_dtb.bin","rb").read()
p = r"D:\hz\boot_build\boot_vF1.img"
M.build_boot(tpl, k, shim, dtb, cmd, p)
print("boot_vF1.img", os.path.getsize(p), "selinux=disabled + lilac DT + shim2")
M.verify(p)
