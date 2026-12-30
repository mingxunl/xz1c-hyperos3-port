import sys, struct
sys.path.insert(0, r"D:\hz")
from bootsim2 import Ext4
fx = Ext4(r"F:\hyperos3_port\work\system.img")
apex = fx.walk("/system/apex")
for nm, (ino, ft) in fx.ls(apex).items():
    if not nm.endswith(".capex"): continue
    data = fx.data(ino)[:2048]
    erofs = struct.unpack_from("<I", data, 1024)[0] == 0xE0F5E1E2
    ext4  = struct.unpack_from("<H", data, 1080)[0] == 0xEF53
    print("%-42s %8d  erofs=%s  ext4=%s  head=%s" % (nm, len(fx.data(ino)), erofs, ext4, data[:4].hex()))
