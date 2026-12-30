import gzip, io, os, re, sys

def load_vmlinux(path):
    d = open(path, 'rb').read()
    if d[:2] == b'\x1f\x8b':
        # 分段解压，4.4 内核 gzip 流可能带 trailing
        out = bytearray()
        buf = d
        while buf:
            z = zlib_decompress(buf)
            if not z:
                break
            chunk, used = z
            out += chunk
            buf = buf[used:]
        return bytes(out)
    return d

def zlib_decompress(buf):
    import zlib
    o = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        chunk = o.decompress(buf)
    except Exception:
        return None
    used = len(buf) - len(o.unused_data)
    if not chunk:
        return None
    return chunk, used

def extract_ikcfg(d):
    i = d.find(b'IKCFG_ST')
    if i < 0:
        return None
    j = d.find(b'IKCFG_ED', i)
    if j < 0:
        return None
    raw = d[i+8:j]
    try:
        return gzip.decompress(raw)
    except Exception:
        import zlib
        o = zlib.decompressobj(16 + zlib.MAX_WBITS)
        return o.decompress(raw)

for p in [r"D:\hz\sagit_kernel.vmlinux", r"D:\hz\lilac_kernel.vmlinux"]:
    if not os.path.exists(p):
        print("MISSING", p); continue
    d = load_vmlinux(p)
    print("==", os.path.basename(p), "raw", len(d))
    cfg = extract_ikcfg(d)
    if not cfg:
        print("   IKCFG 未找到（内核未内置 config）")
        continue
    txt = cfg.decode('utf-8', 'replace')
    keys = ['CONFIG_VIRTIO', 'CONFIG_PL011', 'CONFIG_SERIAL_AMBA', 'CONFIG_EROFS',
            'CONFIG_EXT4_FS', 'CONFIG_TTY', 'CONFIG_SERIAL_8250', 'CONFIG_PCI',
            'CONFIG_BLK_DEV', 'CONFIG_ANDROID_BINDER', 'CONFIG_ASHMEM', 'CONFIG_DMABUF',
            'CONFIG_FB', 'CONFIG_GOLDFISH', 'CONFIG_ARM64_VA_BITS', 'CONFIG_SMP',
            'CONFIG_ARM_GIC', 'CONFIG_ARCH_VIRT', 'CONFIG_MODULES']
    out = {}
    for line in txt.splitlines():
        for k in keys:
            if line.startswith(k + '=') or line.startswith('# ' + k + ' '):
                out.setdefault(k, []).append(line.strip())
    for k in keys:
        v = out.get(k)
        if v:
            print("  ", " | ".join(v[:6]))
    open(os.path.join(r"D:\hz", "cfg_" + os.path.basename(p) + ".txt"), "w", encoding="utf-8").write(txt)
    print("   config 长度", len(txt))
