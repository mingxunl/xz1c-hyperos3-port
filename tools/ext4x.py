import struct, sys, os

IMG = r"D:\hz\lin\system_raw.img"
OUTDIR = r"D:\hz\lin\extract"

f = open(IMG, "rb")

def rd(off, n):
    f.seek(off); return f.read(n)

sb = rd(1024, 1024)
magic = struct.unpack_from("<H", sb, 0x38)[0]
assert magic == 0xEF53, hex(magic)
log_bs = struct.unpack_from("<I", sb, 0x18)[0]
block_size = 1024 << log_bs
blocks_per_group = struct.unpack_from("<I", sb, 0x20)[0]
inodes_per_group = struct.unpack_from("<I", sb, 0x28)[0]
inode_size = struct.unpack_from("<H", sb, 0x58)[0]
feat_incompat = struct.unpack_from("<I", sb, 0x60)[0]
is64 = bool(feat_incompat & 0x80)
desc_size = 64 if is64 else 32
print("block_size", block_size, "inodes_per_group", inodes_per_group, "inode_size", inode_size, "64bit", is64)

# group descriptor table at block 1
gd_off = block_size
group0 = rd(gd_off, desc_size)
inode_table_block = struct.unpack_from("<I", group0, 8)[0]
print("inode_table at block", inode_table_block, "offset", inode_table_block * block_size)

def get_inode(ino):
    group = (ino - 1) // inodes_per_group
    idx = (ino - 1) % inodes_per_group
    gd = rd(gd_off + group * desc_size, desc_size)
    itb = struct.unpack_from("<I", gd, 8)[0]
    off = itb * block_size + idx * inode_size
    return rd(off, inode_size)

def inode_info(raw):
    mode = struct.unpack_from("<H", raw, 0)[0]
    size = struct.unpack_from("<I", raw, 4)[0]
    flags = struct.unpack_from("<I", raw, 0x20)[0]
    blocks = struct.unpack_from("<I", raw, 0x1c)[0]
    return dict(mode=mode, size=size, flags=flags, blocks=blocks)

def read_extents(raw, ino_raw):
    """返回 [(logical_block, phys_block, count)]"""
    out = []
    flags = struct.unpack_from("<I", ino_raw, 0x20)[0]
    if not (flags & 0x80000):
        # 老式 block 指针
        ptrs = []
        for i in range(12):
            b = struct.unpack_from("<I", ino_raw, 40 + i * 4)[0]
            if b: out.append((i, b, 1))
        return out, "legacy", 12
    hdr = ino_raw[40:40 + 12 + 4 * 12]
    magic, entries, maxe, depth = struct.unpack_from("<HHHH", hdr, 0)
    assert magic == 0xF30A, hex(magic)
    def walk(node, depth):
        m, e, mx, d = struct.unpack_from("<HHHH", node, 0)
        res = []
        base = 12
        if d == 0:
            for i in range(e):
                ee = node[base + i * 12: base + (i + 1) * 12]
                lb, ln, hi, lo = struct.unpack_from("<IHHI", ee, 0)
                phy = (hi << 32) | lo
                cnt = ln & 0x7FFF
                if ln & 0x8000: cnt = 0  # unwritten
                res.append((lb, phy, cnt))
        else:
            for i in range(e):
                ee = node[base + i * 12: base + (i + 1) * 12]
                lb, lo, hi = struct.unpack_from("<IIH", ee, 0)
                blk = (hi << 32) | lo
                child = rd(blk * block_size, block_size)
                res.extend(walk(child, d - 1))
        return res
    return walk(hdr, depth), depth, entries

def read_file(ino, name=""):
    raw = get_inode(ino)
    info = inode_info(raw)
    if info["mode"] & 0xF000 != 0x8000:
        return None, info
    ext, depth, ne = read_extents(raw, raw)
    data = bytearray(info["size"])
    for lb, phy, cnt in ext:
        if cnt == 0: continue
        start = lb * block_size
        ln = min(cnt * block_size, info["size"] - start)
        if ln <= 0: break
        f.seek(phy * block_size)
        d = f.read(ln)
        data[start:start + len(d)] = d
    return bytes(data), info

def list_dir(ino):
    raw = get_inode(ino)
    ext, depth, ne = read_extents(raw, raw)
    data = bytearray()
    for lb, phy, cnt in ext:
        if cnt == 0: continue
        f.seek(phy * block_size)
        data += f.read(cnt * block_size)
    ents = {}
    pos = 0
    while pos + 8 <= len(data):
        ino2, rec, nl, ft = struct.unpack_from("<IHBB", data, pos)
        if rec == 0: break
        nm = data[pos + 8:pos + 8 + nl].decode("latin1", "replace")
        if ino2 and nm not in (".", ".."):
            ents[nm] = (ino2, ft)
        pos += rec
    return ents

os.makedirs(OUTDIR, exist_ok=True)
root = list_dir(2)
print("root entries:", list(root.keys())[:20])
for want in ["bin", "lib64", "system"]:
    if want in root:
        print("root has", want, root[want])

# system 的布局：system_raw.img 的根就有 bin/lib64（SAR）
def walk_path(path):
    cur = 2
    for part in path.strip("/").split("/"):
        if not part: continue
        ents = list_dir(cur)
        if part not in ents:
            return None
        cur = ents[part][0]
    return cur

targets = [
    "bin/init",
    "lib64/libfs_mgr.so",
    "lib64/libfs_mgr.binder.so",
    "lib64/libutils.so",
    "bin/bootstrap/linker64",
]
for t in targets:
    ino = walk_path(t)
    if ino is None:
        print("MISS", t); continue
    data, info = read_file(ino)
    name = t.replace("/", "_")
    p = os.path.join(OUTDIR, name)
    open(p, "wb").write(data)
    print("OK", t, "size", len(data), "mode", oct(info["mode"]))
