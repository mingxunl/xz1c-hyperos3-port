import sys
sys.path.insert(0, r"D:\hz")
from bootsim2 import Ext4
fx = Ext4(r"F:\hyperos3_port\a16\vendor_a16.img")
ino = fx.walk("/etc/fstab.lilac")
txt = fx.data(ino).decode("utf-8", "replace")
print("=== vendor/etc/fstab.lilac (%d 字节) ===" % len(txt))
for ln in txt.splitlines():
    if ln.strip() and not ln.strip().startswith("#"):
        print(ln)
