import sys
sys.path.insert(0, r"D:\hz")
from bootsim2 import Ext4
S = Ext4(r"F:\hyperos3_port\work\system.img")
m = S.walk("/system/etc/selinux/mapping")
print("mapping 目录:", list(S.ls(m).keys()) if m else None)
for t in ["/system/bin/secilc"]:
    i = S.walk(t)
    print(t, "-> inode", i, "大小", len(S.data(i)) if i else None)
# genfs 202504 内容头部
g = S.walk("/system/etc/selinux/plat_sepolicy_genfs_202504.cil")
if g:
    t = S.data(g).decode("utf-8","replace")
    print("\ngenfs_202504.cil %d 字节，前 6 行：" % len(t))
    for ln in t.splitlines()[:6]: print("   ", ln[:120])
