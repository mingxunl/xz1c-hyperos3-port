import re
def scan(name, path, off):
    d=open(path,"rb").read()
    if off: d=d[off:off+40000000]
    hits={}
    for kw in [b"ramoops", b"pstore", b"console-ramoops", b"mem_address"]:
        hits[kw.decode()]=d.count(kw)
    print(name, hits)
# lineage A16 kernel
d=open(r"F:\hyperos3_port\a16\lineage-23.2-20261206-r2-boot-lilac.img","rb").read()
# kernel starts at 4096, but is gzip; test compressed payload directly
open(r"D:\hz\k_a16.bin","wb").write(d[4096:4096+16680589])
scan("A16-kernel(raw gz)", r"F:\hyperos3_port\a16\lineage-23.2-20261206-r2-boot-lilac.img", 4096)
scan("TWRP-kernel(raw gz)", r"D:\hz\twrp_kernel.bin", 0)
