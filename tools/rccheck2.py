import sys
sys.path.insert(0, r"D:\hz")
from bootsim2 import Ext4
S = Ext4(r"F:\hyperos3_port\work\system.img")
V = Ext4(r"F:\hyperos3_port\a16\vendor_a16.img")
def ex(fx, p):
    try: return fx.walk(p) is not None
    except Exception: return False
# 从 system build.prop 取 ro.zygote / ro.hardware
bp = S.walk("/system/build.prop")
props = {}
if bp:
    for ln in S.data(bp).decode("utf-8","replace").splitlines():
        if "=" in ln and not ln.startswith("#"):
            k, v = ln.split("=", 1); props[k.strip()] = v.strip()
for k in ["ro.hardware", "ro.zygote", "ro.build.type", "ro.build.version.sdk", "ro.build.version.security_patch", "ro.product.device"]:
    print("%-40s = %s" % (k, props.get(k, "(无)")))
# 列出 vendor etc/init/hw
hw = V.walk("/etc/init/hw")
print("\nvendor/etc/init/hw:", list(V.ls(hw).keys()) if hw else None)
tests = [
 "/init.lilac.rc", "/vendor/etc/init/hw/init.lilac.rc",
 "/system/etc/init/hw/init.zygote64_32.rc", "/system/etc/init/hw/init.boringssl.zygote64_32.rc",
]
print()
for t in tests:
    o = ex(S, t) or ex(V, t)
    print(("[有] " if o else "[缺] ") + t)
