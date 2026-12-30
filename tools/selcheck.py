import sys
sys.path.insert(0, r"D:\hz")
from bootsim2 import Ext4
S = Ext4(r"F:\hyperos3_port\work\system.img")
V = Ext4(r"F:\hyperos3_port\a16\vendor_a16.img")
for fx, p, tag in [(S, "/system/etc/selinux/plat_sepolicy_vers.txt", "system"),
                   (V, "/etc/selinux/plat_sepolicy_vers.txt", "vendor"),
                   (V, "/etc/selinux/vendor_sepolicy_vers.txt", "vendor(vendor_ver)"),
                   (S, "/system/etc/selinux/precompiled_sepolicy", "system precompiled"),
                   (V, "/etc/selinux/precompiled_sepolicy", "vendor precompiled")]:
    ino = None
    try: ino = fx.walk(p)
    except Exception: pass
    if not ino:
        print("%-24s %-40s 不存在" % (tag, p)); continue
    data = fx.data(ino)
    if p.endswith(".txt"):
        print("%-24s %-40s = %s" % (tag, p, data.decode("utf-8","replace").strip()))
    else:
        print("%-24s %-40s %d 字节" % (tag, p, len(data)))
