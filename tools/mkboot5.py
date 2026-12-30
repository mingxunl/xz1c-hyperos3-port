import struct, zlib, gzip, os

OUT = r"D:\hz\boot_build"
os.makedirs(OUT, exist_ok=True)
H35 = r"D:\hz\boot_build\boot_h35.img"
SAGIT_K = r"D:\hz\sagit_kernel.vmlinux"
LILAC_DTB = r"D:\hz\lilac_dtb.bin"
SAGIT_BOOT = r"D:\hz\base317\boot.img"

def load(p):
    d = open(p, "rb").read()
    m, ks, kaddr, rs, raddr, ss, saddr, tags, ps, hv, osv = struct.unpack_from("<8s10I", d, 0)
    off = ps + ((ks + ps - 1) // ps) * ps
    return dict(d=d, ks=ks, rs=rs, ps=ps, hv=hv, osv=osv, kaddr=kaddr, raddr=raddr,
                saddr=saddr, tags=tags, ss=ss, kernel=d[ps:ps + ks], ramdisk=d[off:off + rs])

def gz(v):
    return gzip.compress(v, 9)

def build(base, kernel, ramdisk, name, out_path, cmdline_extra=b""):
    ps = base["ps"]
    pad = lambda x: x + (b"\0" * ((ps - len(x) % ps) % ps))
    h = bytearray(base["d"][:ps])
    struct.pack_into("<8s", h, 0, b"ANDROID!")
    for off, val in [(8, len(kernel)), (12, base["kaddr"]), (16, len(ramdisk)), (20, base["raddr"]),
                     (24, base["ss"]), (28, base["saddr"]), (32, base["tags"]), (36, ps),
                     (40, base["hv"]), (44, base["osv"])]:
        struct.pack_into("<I", h, off, val)
    struct.pack_into("<16s", h, 48, name.encode()[:15])
    if cmdline_extra:
        old = bytes(h[64:64 + 512]).split(b"\x00")[0]
        new = old + b" " + cmdline_extra
        new = new[:511] + b"\x00"
        struct.pack_into("<512s", h, 64, new)
    data = bytes(h) + pad(kernel) + pad(ramdisk)
    open(out_path, "wb").write(data)
    print(os.path.basename(out_path), len(data))

a = load(H35)
sagit = open(SAGIT_K, "rb").read()
lilac = open(LILAC_DTB, "rb").read()
sgz = gz(sagit)
a16ram = a["ramdisk"]
k35 = a["kernel"]

# h47 = sagit 内核 + lilac DT + A16 ramdisk + ramoops cmdline
build(a, sgz + lilac, a16ram, "lilac", os.path.join(OUT, "boot_h47.img"),
      b"ramoops.mem_address=0xffc00000 ramoops.mem_size=0x200000 ramoops.record_size=0x20000 ramoops.console_size=0x80000 ramoops.pmsg_size=0x80000")

# h48 = sagit 内核 + lilac 4-DT 打包 + A16 ramdisk
z = zlib.decompressobj(16 + zlib.MAX_WBITS); z.decompress(k35)
dtb4 = z.unused_data
print("h35 dtb region", len(dtb4))
build(a, sgz + dtb4, a16ram, "lilac", os.path.join(OUT, "boot_h48.img"))

# h49 = A16 内核 + lilac DT(单) + A16 ramdisk + selinux=disabled
zz = zlib.decompressobj(16 + zlib.MAX_WBITS); zz.decompress(k35)
a16gz = k35[:len(k35) - len(zz.unused_data)]
build(a, a16gz + lilac, a16ram, "lilac", os.path.join(OUT, "boot_h49.img"), b"androidboot.selinux=disabled")

# h50 = A16 内核(原多DT) + TWRP ramdisk
build(a, k35, a["ramdisk"], "lilac", os.path.join(OUT, "boot_h50.img"))

# h51 = sagit 内核 + lilac DT + sagit(A16) ramdisk
if os.path.exists(SAGIT_BOOT):
    sg = load(SAGIT_BOOT)
    build(sg, sgz + lilac, sg["ramdisk"], "sagit", os.path.join(OUT, "boot_h51.img"))
else:
    print("sagit boot missing")
