import struct
d = open(r"D:\hz\lilac_dtb.bin","rb").read()
magic, totalsize, off_struct, off_strings, off_rsv, ver, lastcomp, bootcpu, size_str, size_struct = struct.unpack_from(">10I", d, 0)
print("FDT magic %s total %d struct@%d strings@%d ver %d" % (hex(magic), totalsize, off_struct, off_strings, ver))
strs = d[off_strings:off_strings+size_str]
def s_at(o):
    e = strs.find(b"\x00", o)
    return strs[o:e].decode("latin1")
pos = off_struct
depth = 0
path = []
cur = None
while pos < off_struct + size_struct:
    tok = struct.unpack_from(">I", d, pos)[0]
    pos += 4
    if tok == 1:
        e = d.find(b"\x00", pos); name = d[pos:e].decode("latin1"); pos = (e + 4) & ~3
        depth += 1; path = path[:depth-1] + [name]
        full = "/".join([p for p in path if p])
        if "fstab" in full or "firmware" in full:
            cur = (full, [])
    elif tok == 2:
        depth -= 1
        path = path[:depth]
    elif tok == 3:
        ln, nameoff = struct.unpack_from(">II", d, pos); pos += 8
        val = d[pos:pos+ln]; pos = (pos + ln + 3) & ~3
        nm = s_at(nameoff)
        if cur and ("fstab" in cur[0]):
            cur[1].append((nm, val.rstrip(b"\x00").decode("latin1", "replace")))
        if depth <= 3 and cur and cur[0].endswith("fstab") and nm.startswith("android,"):
            pass
    elif tok == 4:
        continue
    elif tok == 9:
        break
    else:
        pass
# 打印所有 fstab 相关节点属性
pos = off_struct; depth = 0; path = []; nodes = []
while pos < off_struct + size_struct:
    tok = struct.unpack_from(">I", d, pos)[0]; pos += 4
    if tok == 1:
        e = d.find(b"\x00", pos); name = d[pos:e].decode("latin1"); pos = (e+4) & ~3
        depth += 1; path = path[:depth-1] + [name]; nodes.append(("/".join([p for p in path if p]), []))
    elif tok == 2:
        depth -= 1; path = path[:depth]
    elif tok == 3:
        ln, nameoff = struct.unpack_from(">II", d, pos); pos += 8
        val = d[pos:pos+ln]; pos = (pos+ln+3) & ~3
        if nodes: nodes[-1][1].append((s_at(nameoff), val))
    elif tok == 9:
        break
for p, props in nodes:
    if p.endswith("firmware/android/fstab") or "/fstab/" in p or p.endswith("firmware/android"):
        print("\n[节点]", p)
        for nm, val in props:
            v = val.rstrip(b"\x00")
            try: v = v.decode()
            except: v = v.hex()
            print("   %-22s = %s" % (nm, v))
        print("   子节点:", [q for q, _ in nodes if q.startswith(p + "/") and q != p])
