import struct
def props(path):
    d = open(path,"rb").read()
    magic, total, off_struct, off_strings, off_rsv, ver, lastcomp, bootcpu, size_str, size_struct = struct.unpack_from(">10I", d, 0)
    strs = d[off_strings:off_strings+size_str]
    def s_at(o):
        e = strs.find(b"\x00", o); return strs[o:e].decode("latin1")
    pos = off_struct; depth = 0; path_ = []; res = {}
    while pos < off_struct + size_struct:
        tok = struct.unpack_from(">I", d, pos)[0]; pos += 4
        if tok == 1:
            e = d.find(b"\x00", pos); nm = d[pos:e].decode("latin1"); pos = (e+4) & ~3
            depth += 1; path_ = path_[:depth-1] + [nm]
        elif tok == 2:
            depth -= 1; path_ = path_[:depth]
        elif tok == 3:
            ln, noff = struct.unpack_from(">II", d, pos); pos += 8
            val = d[pos:pos+ln]; pos = (pos+ln+3) & ~3
            k = s_at(noff)
            if depth == 1 and k in ("compatible","qcom,msm-id","qcom,board-id","model"):
                res[k] = val
        elif tok == 9:
            break
    return res, len(d)

for p in [r"D:\hz\lilac_dtb.bin", r"D:\hz\sagit_dtb.bin"]:
    r, n = props(p)
    print("==", p, n, "字节")
    for k, v in r.items():
        if k == "compatible":
            s = v.rstrip(b"\x00").replace(b"\x00", b" | ").decode("latin1")
            print("   %-14s %s" % (k, s[:160]))
        else:
            ints = struct.unpack_from(">%dI" % (len(v)//4), v) if len(v) % 4 == 0 else None
            print("   %-14s raw=%s ints=%s" % (k, v.hex(), ints))
