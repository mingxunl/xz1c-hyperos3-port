import struct, zlib, io, sys, os, hashlib

SRC = r"D:\hz\boot_build\boot_h47.img"

def parse_boot(path):
    d = open(path, 'rb').read()
    assert d[:8] == b'ANDROID!', d[:8]
    f = struct.unpack_from('<10I', d, 8)
    kernel_size, kernel_addr, ramdisk_size, ramdisk_addr, second_size, second_addr, tags_addr, page_size, os_ver, name = f
    cmdline = d[64:64+512].split(b'\x00')[0].decode('utf-8', 'replace')
    hdr_size = 1632
    p = lambda n: (n + page_size - 1) // page_size * page_size
    off_k = page_size
    off_r = off_k + p(kernel_size)
    off_s = off_r + p(ramdisk_size)
    off_dt = off_s + p(second_size)
    kernel = d[off_k:off_k+kernel_size]
    ramdisk = d[off_r:off_r+ramdisk_size]
    dtb = d[off_dt:off_dt+16777216]
    return dict(d=d, page=page_size, os_ver=os_ver, name=name, cmdline=cmdline,
                kernel=kernel, ramdisk=ramdisk, dtb=dtb,
                kernel_size=kernel_size, ramdisk_size=ramdisk_size,
                tags=tags_addr, kernel_addr=kernel_addr, ramdisk_addr=ramdisk_addr,
                hdr=d[:hdr_size])

b = parse_boot(SRC)
print("page_size", b['page'], "os_ver", hex(b['os_ver']), "name", b['name'])
print("kernel", len(b['kernel']), "ramdisk", len(b['ramdisk']))
print("cmdline_len", len(b['cmdline']))
print("cmdline:", b['cmdline'])

# 解 ramdisk
rd = zlib.decompressobj(16 + zlib.MAX_WBITS)
raw = rd.decompress(b['ramdisk'])
print("ramdisk gz -> cpio bytes", len(raw), "trailing", len(rd.unused_data))

def cpio_entries(buf):
    out = []
    i = 0
    while True:
        if buf[i:i+6] != b'070701':
            raise SystemExit(f"bad magic at {i}: {buf[i:i+6]!r}")
        h = buf[i:i+110]
        flds = [int(h[6+j*8:14+j*8], 16) for j in range(13)]
        (ino, mode, uid, gid, nlink, mtime, size, dmaj, dmin, rmaj, rmin, namesize, chk) = flds
        name = buf[i+110:i+110+namesize-1].decode('utf-8', 'replace')
        p2 = i + 110 + namesize
        p2 = (p2 + 3) & ~3
        data = buf[p2:p2+size]
        p3 = (p2 + size + 3) & ~3
        out.append(dict(ino=ino, mode=mode, uid=uid, gid=gid, nlink=nlink, mtime=mtime,
                        size=size, rmaj=rmaj, rmin=rmin, name=name, data=data))
        i = p3
        if name == 'TRAILER!!!':
            break
    return out, i

ents, consumed = cpio_entries(raw)
print("entries", len(ents), "consumed", consumed)
for e in ents:
    t = e['mode'] & 0o170000
    kind = {0o100000:'f', 0o040000:'d', 0o120000:'l', 0o020000:'c', 0o060000:'b'}.get(t, hex(t))
    print(f"  {kind:2s} {oct(e['mode']&0o7777):>8s} {e['size']:>9d} {e['name']}")
print("has_bin_dir", any(e['name'].rstrip('/') == 'bin' for e in ents))
print("has_init", any(e['name'] == 'init' for e in ents))
