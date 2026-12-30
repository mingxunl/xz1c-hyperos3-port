import sys, os
sys.path.insert(0, r"D:\hz")
import make_shim as M

T17 = M.T17
SAGIT = M.SAGIT
LILAC_DT = r"D:\hz\lilac_dtb.bin"

A16CMD = M.parse(T17)['cmd']

VARIANTS = [
    # name, kernel_src, dt_bytes, cmdline_override, 说明
    ("A", "sagit", None, A16CMD,
     "sagit 内核(带erofs) + 真A16 ramdisk + selinux=permissive"),
    ("B", "sagit", None, A16CMD.replace("androidboot.selinux=permissive", "androidboot.selinux=disabled"),
     "同 A，但 SELinux disabled"),
    ("C", "sagit", None,
     A16CMD.replace("androidboot.hardware=lilac", "androidboot.hardware=qcom").replace(
         "androidboot.selinux=permissive", "androidboot.selinux=disabled"),
     "同 B，hardware 改成 qcom（sagit 底包口径）"),
    ("D", "sagit", LILAC_DT, A16CMD,
     "同 A，额外带 lilac 单 DT"),
    ("E", "a16", None, A16CMD,
     "对照组：lineage A16 内核（无 erofs）"),
]

def main():
    tpl = M.parse(T17)
    shim = open(r"D:\hz\boot_build\ramdisk_shim.img", "rb").read()
    if not shim:
        raise SystemExit("先跑 make_shim.py 生成 ramdisk_shim.img")
    outdir = r"D:\hz\boot_build"
    for name, ksrc, dt, cmd, desc in VARIANTS:
        if ksrc == "sagit":
            k = M.parse(SAGIT)['kernel']
        else:
            k = tpl['kernel']
        dtb = open(dt, 'rb').read() if dt else b''
        p = os.path.join(outdir, "boot_v%s.img" % name)
        M.build_boot(tpl, k, shim, dtb, cmd, p)
        print("[%s] %s" % (name, desc))
        print("     -> %s (%d bytes, kernel %d, dt %d)" % (p, os.path.getsize(p), len(k), len(dtb)))
        b = M.verify(p)
        print("     cmdline: selinux=%s hardware=%s" % (
            "disabled" if "selinux=disabled" in b['cmd'] else "permissive",
            "qcom" if "hardware=qcom" in b['cmd'] else "lilac"))
        print()

if __name__ == '__main__':
    main()
