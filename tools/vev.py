import sys
sys.path.insert(0, r"D:\hz")
from bootsim2 import Ext4
fx = Ext4(r"F:\hyperos3_port\a16\vendor_a16.img")
txt = fx.data(2227).decode("utf-8","replace")
lines = [l for l in txt.splitlines() if l.strip() and not l.strip().startswith("#")]
print("非注释行 %d 条" % len(lines))
hit = [l for l in lines if "bootdevice" in l or "by-name" in l]
print("--- 含 bootdevice/by-name 的规则 ---")
for l in hit: print("  ", l)
if not hit: print("  （没有！说明 /dev/block/bootdevice 不是由 ueventd 建）")
print("--- 头部 20 行 ---")
for l in lines[:20]: print("  ", l)
