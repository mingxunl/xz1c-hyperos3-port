import struct, zlib

def parse_boot(path):
    d = open(path, 'rb').read()
    assert d[:8] == b'ANDROID!'
    (ks, ka, rs, ra, ss, sa, ta, ps, osv, name) = struct.unpack_from('<10I', d, 8)
    cmd = d[64:64+512].split(b'\x00')[0].decode('utf-8', 'replace')
    p = lambda n: (n + ps - 1) // ps * ps
    ok = ps
    orr = ok + p(ks)
    os_ = orr + p(rs)
    odt = os_ + p(ss)
    return dict(d=d, ps=ps, osv=osv, cmdline=cmd, ks=ks, rs=rs,
                kernel=d[ok:ok+ks], ramdisk=d[orr:orr+rs], dtb=d[odt:])

for img in [r"D:\hz\boot_build\boot_a16rd_perm.img"]:
    b = parse_boot(img)
    print("==", img)
    print("page", b['ps'], "osv", hex(b['osv']), "kernel", b['ks'], "ramdisk", b['rs'], "dtb", len(b['dtb']))
    print("cmdline:", b['cmdline'])
    rd = zlib.decompressobj(16 + zlib.MAX_WBITS)
    raw = rd.decompress(b['ramdisk'])
    print("cpio bytes", len(raw), "unused", len(rd.unused_data))
    # 只列根级条目
    i = 0
    n = 0
    while True:
        h = raw[i:i+110]
        if h[:6] != b'070701':
            print("bad magic", i, h[:6]); break
        f = [int(h[6+j*8:14+j*8], 16) for j in range(13)]
        size = f[6]; namesize = f[11]; mode = f[1]
        name = raw[i+110:i+110+namesize-1].decode('utf-8', 'replace')
        p2 = (i + 110 + namesize + 3) & ~3
        i = (p2 + size + 3) & ~3
        if name.count('/') == 0 or name.startswith('system/bin/init'):
            print(f"   {oct(mode & 0o170000)} {oct(mode & 0o7777)} {size:>8d} {name}")
        n += 1
        if name == 'TRAILER!!!':
            break
    print("total entries", n)
