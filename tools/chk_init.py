import sys, struct, gzip, io
sys.path.insert(0, r"D:\hz")
import make_shim as M
p = r"D:\hz\boot_build\boot_vA.img"
b = M.parse(p)
rd = gzip.decompress(b['ramdisk'])
# 解 cpio 取 init.real 与 busybox 的权限位
def walk(buf):
    off = 0; out = []
    while True:
        if buf[off:off+6] not in (b'070701', b'070702'):
            break
        f = [int(buf[off+6+i*8:off+6+(i+1)*8], 16) for i in range(13)]
        mode, size, namesize = f[1], f[6], f[11]
        name = buf[off+110:off+110+namesize-1].decode('utf-8', 'replace')
        off = (off + 110 + namesize + 3) & ~3
        data = buf[off:off+size]
        off = (off + size + 3) & ~3
        out.append((name, mode, size, data))
        if name == 'TRAILER!!!':
            break
    return out
ents = walk(rd)
for n, m, s, d in ents:
    print("%-24s mode=%04o size=%9d" % (n, m & 0o7777, s))
initreal = [d for (n, m, s, d) in ents if n == 'init.real'][0]
print("init.real magic:", initreal[:4])
# 解析 ELF program headers 看 PT_INTERP
is64 = initreal[4] == 2
phoff = struct.unpack_from('<Q', initreal, 0x20)[0]
phentsize = struct.unpack_from('<H', initreal, 0x36)[0]
phnum = struct.unpack_from('<H', initreal, 0x38)[0]
interp = None
for i in range(phnum):
    base = phoff + i * phentsize
    p_type = struct.unpack_from('<I', initreal, base)[0]
    if p_type == 3:
        p_off = struct.unpack_from('<Q', initreal, base + 8)[0]
        p_fsz = struct.unpack_from('<Q', initreal, base + 32)[0]
        interp = initreal[p_off:p_off+p_fsz].rstrip(b'\0').decode()
print("PT_INTERP:", interp if interp else "无（静态链接，可直接 exec）")
open(r"D:\hz\init_real.bin","wb").write(initreal)
