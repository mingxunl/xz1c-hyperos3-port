import struct, sys

def parse(d):
    magic, total, off_struct, off_strings, off_rsv, ver, lastc, bootcpu, size_str, size_struct = struct.unpack_from(">10I", d, 0)
    assert magic == 0xd00dfeed
    return dict(total=total, off_struct=off_struct, off_strings=off_strings, size_str=size_str, size_struct=size_struct)

def walk(d, off_struct, off_strings):
    """返回结构块 token 列表，每项 (type, raw_start, raw_end, depth, name)"""
    pos = off_struct
    depth = 0
    stack = []
    items = []
    while True:
        tok = struct.unpack_from(">I", d, pos)[0]
        start = pos
        pos += 4
        if tok == 1:  # BEGIN_NODE
            e = d.index(b"\x00", pos)
            name = d[pos:e].decode("latin1")
            pos = e + 1
            pos += (4 - pos % 4) % 4
            stack.append(name)
            depth += 1
            items.append(dict(t="NODE", start=start, end=pos, depth=depth, name="/".join([x for x in stack if x])))
        elif tok == 2:  # END_NODE
            nm = stack.pop() if stack else ""
            depth -= 1
            items.append(dict(t="END", start=start, end=pos, depth=depth, name="/".join([x for x in stack if x])))
        elif tok == 3:  # PROP
            ln, noff = struct.unpack_from(">II", d, pos)
            pos += 8
            name = d[off_strings + noff: d.index(b"\x00", off_strings + noff)].decode("latin1")
            val = d[pos:pos + ln]
            pos += ln
            pos += (4 - pos % 4) % 4
            items.append(dict(t="PROP", start=start, end=pos, depth=depth, name=name, value=val))
        elif tok == 4:
            items.append(dict(t="NOP", start=start, end=pos, depth=depth))
        elif tok == 9:
            items.append(dict(t="FINISH", start=start, end=pos, depth=depth))
            break
        else:
            raise ValueError("bad token %x at %d" % (tok, start))
    return items

def prop(name, val):
    return name.encode() + b"\x00", val

def node_bytes(name, props):
    out = bytearray()
    out += struct.pack(">I", 1)
    out += name.encode() + b"\x00"
    while len(out) % 4: out += b"\x00"
    for pn, pv in props:
        out += struct.pack(">III", 3, len(pv), 0)  # nameoff 占位，后面替换
        out += pv
        while len(out) % 4: out += b"\x00"
    out += struct.pack(">I", 2)
    return bytes(out)

def main():
    src = sys.argv[1]
    out = sys.argv[2]
    d = bytearray(open(src, "rb").read())
    p = parse(d)
    items = walk(d, p["off_struct"], p["off_strings"])

    # 收集已有属性名
    strings = bytearray(d[p["off_strings"]:p["off_strings"] + p["size_str"]])
    def str_off(name):
        b = name.encode() + b"\x00"
        i = strings.find(b)
        if i >= 0:
            return i
        i = len(strings)
        strings.extend(b)
        while len(strings) % 4: strings.extend(b"\x00")
        return i

    # 找 /reserved-memory 与 /soc 的 END 位置（在其 END_NODE 前插入）
    targets = {}
    for it in items:
        if it["t"] == "END" and it["name"] in ("soc", "reserved-memory"):
            targets[it["name"]] = it["start"]

    print("END positions:", {k: hex(v) for k, v in targets.items()})
    if "soc" not in targets or "reserved-memory" not in targets:
        print("MISSING nodes; soc/reserved-memory not found")
        print("names sample:", [i["name"] for i in items if i["t"] == "END"][:20])
        return

    PH = 0x300  # 选一个不冲突的 phandle
    reg_rm = struct.pack(">QQ", 0xb0000000, 0x200000)
    # /reserved-memory/ramoops_region@b0000000
    rm = node_bytes("ramoops_region@b0000000", [
        (b"compatible\0", b"removed-dma-pool\0"),
        (b"no-map\0", b""),
        (b"reg\0", reg_rm),
    ])
    # /soc/ramoops
    so = node_bytes("ramoops", [
        (b"compatible\0", b"ramoops\0"),
        (b"status\0", b"ok\0"),
        (b"memory-region\0", struct.pack(">I", PH)),
        (b"console-size\0", struct.pack(">Q", 0x100000)),
        (b"pmsg-size\0", struct.pack(">Q", 0x80000)),
        (b"record-size\0", struct.pack(">Q", 0x20000)),
    ])

    # 修复 nameoff：重扫描每个 prop 的 nameoff 需替换为 strings 中的偏移
    def fix_nameoffs(nb):
        nb = bytearray(nb)
        pos = 4
        e = nb.index(b"\x00", pos); pos = e + 1
        pos = (pos + 3) & ~3
        while True:
            tok = struct.unpack_from(">I", nb, pos)[0]
            if tok == 2:
                break
            assert tok == 3
            ln = struct.unpack_from(">I", nb, pos + 4)[0]
            nameoff = struct.unpack_from(">I", nb, pos + 8)[0]
            ppos = pos + 12
            nm = nb[ppos:nb.index(b"\x00", ppos)].decode()
            new_off = str_off(nm)
            struct.pack_into(">I", nb, pos + 8, new_off)
            pos = ppos + ln
            pos = (pos + 3) & ~3
        return bytes(nb)

    rm = fix_nameoffs(rm)
    so = fix_nameoffs(so)

    # 插入到 struct 块（从后往前插，避免偏移变化）
    insertions = [(targets["soc"], so), (targets["reserved-memory"], rm)]
    insertions.sort(key=lambda x: -x[0])
    new_struct = bytearray(d[p["off_struct"]:p["off_struct"] + p["size_struct"]])
    base = p["off_struct"]
    for pos, blob in insertions:
        rel = pos - base
        new_struct[rel:rel] = blob

    # 新 strings
    new_strings = bytes(strings)

    # 组装新 dtb：header(40) + rsvmap + struct + strings
    rsv = d[40:p["off_struct"]]  # 原 struct 前的 rsvmap 区
    out_d = bytearray()
    out_d += b"\xd0\x0d\xfe\xed"
    off_struct_new = 40 + len(rsv)
    off_strings_new = off_struct_new + len(new_struct)
    total_new = off_strings_new + len(new_strings)
    out_d += struct.pack(">I", total_new)
    out_d += struct.pack(">I", off_struct_new)
    out_d += struct.pack(">I", off_strings_new)
    out_d += struct.pack(">I", 40)  # off_mem_rsvmap
    out_d += struct.pack(">I", 17)  # version
    out_d += struct.pack(">I", 16)  # last_comp_version
    out_d += struct.pack(">I", 0)   # boot_cpuid
    out_d += struct.pack(">I", len(new_strings))
    out_d += struct.pack(">I", len(new_struct))
    out_d += rsv
    out_d += new_struct
    out_d += new_strings

    assert len(out_d) == total_new, (len(out_d), total_new)
    open(out, "wb").write(out_d)
    print("written", out, len(out_d), "struct", len(new_struct), "strings", len(new_strings))

main()
