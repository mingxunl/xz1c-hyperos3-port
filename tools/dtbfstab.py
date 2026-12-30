import re
d = open(r"D:\hz\lilac_dtb.bin","rb").read()
print("size", len(d), "magic", d[:4])
for kw in [b"fstab", b"android,fstab", b"firmware", b"slotselect", b"system", b"qcom,board-id", b"qcom,msm-id"]:
    idx = [m.start() for m in re.finditer(re.escape(kw), d)][:6]
    print("%-16s hits=%d %s" % (kw.decode(), len(idx), idx))
