import re, sys

def unz(path):
    import zlib
    d = open(path, 'rb').read()
    if d[:2] != b'\x1f\x8b':
        return d
    out = bytearray(); buf = d
    while buf:
        o = zlib.decompressobj(16 + zlib.MAX_WBITS)
        try:
            c = o.decompress(buf)
        except Exception:
            break
        used = len(buf) - len(o.unused_data)
        if not c or used <= 0:
            if c: out += c
            break
        out += c; buf = buf[used:]
    return bytes(out)

for p in [r"D:\hz\sagit_kernel.vmlinux", r"D:\hz\lilac_kernel.vmlinux"]:
    d = unz(p)
    print("==", p.split('\\')[-1], "decoded", len(d))
    for kw in [b'erofs', b'EROFS', b'iomap', b'virtio', b'PL011', b'ttyAMA']:
        idx = [m.start() for m in re.finditer(re.escape(kw), d)]
        print("  %-8s hits=%d" % (kw.decode(), len(idx)))
        for i in idx[:4]:
            seg = d[max(0,i-30):i+50]
            print("      ...", seg.replace(b'\x00', b'.').decode('latin1'))
