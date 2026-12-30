import struct
d = open(r"D:\hz\apex_payload.img","rb").read(4096)
sb = d[1024:1024+128]
magic, csum, feat_compat = struct.unpack_from("<III", sb, 0)
blkszbits = sb[0x0C]
sb_extslots = sb[1] if False else sb[0x0D]
root_nid = struct.unpack_from("<H", sb, 0x0E)[0]
inos, btime = struct.unpack_from("<QQ", sb, 0x10)
blocks, meta_blk, xattr_blk = struct.unpack_from("<III", sb, 0x24)
feat_incompat = struct.unpack_from("<I", sb, 0x50)[0]
print("magic %s  blkszbits %d  root_nid %d  inos %d  blocks %d  meta_blk %d" % (hex(magic), blkszbits, root_nid, inos, blocks, meta_blk))
print("feature_compat   = 0x%08x" % feat_compat)
print("feature_incompat = 0x%08x" % feat_incompat)
flags = [
 (0x1, "ZERO_PADDING"), (0x2, "COMPRESSION_CFG"), (0x4, "BIG_PCLUSTER"),
 (0x8, "COMPR_CFGS"), (0x10, "CHUNKED_FILE"), (0x20, "DEVICE_TABLE"),
 (0x40, "COMPR_HEAD2"), (0x80, "SB_CHKSUM"),
]
for bit, nm in flags:
    if feat_incompat & bit:
        print("  -> 需要内核支持:", nm)
# 压缩配置在 sb 之后
if feat_incompat & 0x2:
    avail = struct.unpack_from("<H", sb, 0x60)[0] if False else None
print("尽量读 compr 算法：", d[1024+128:1024+200].hex())
