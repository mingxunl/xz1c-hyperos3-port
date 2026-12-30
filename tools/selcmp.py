import sys, re
sys.path.insert(0, r"D:\hz")
from bootsim2 import Ext4
S = Ext4(r"F:\hyperos3_port\work\system.img")
V = Ext4(r"F:\hyperos3_port\a16\vendor_a16.img")
sha = S.data(S.walk("/system/etc/selinux/plat_sepolicy_and_mapping.sha256")).decode("utf-8","replace").strip()
print("system 侧 plat_sepolicy_and_mapping.sha256 =", sha)
vend = V.data(V.walk("/etc/selinux/precompiled_sepolicy"))
# AOSP: 在 precompiled 末尾附加 PolicyVersions 结构（含 sha256 十六进制串与版本号）
tail = vend[-4096:]
print("\nvendor precompiled 尾部可打印串：")
print(re.sub(rb"[^\x20-\x7e]", b" ", tail).decode())
print("\n包含 202504 ?", b"202504" in vend, " 包含 202607 ?", b"202607" in vend)
if sha.encode() in vend:
    print(">>> vendor precompiled 内含 system 的 sha256：一致，可以直接加载")
else:
    print(">>> vendor precompiled 内不含 system 的 sha256：不一致")
