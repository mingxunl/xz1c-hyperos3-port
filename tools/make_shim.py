import struct, zlib, gzip, hashlib, os

T17 = r"D:\hz\boot_build\boot_a16rd_perm.img"
SAGIT = r"D:\hz\base317\boot.img"
BB = r"D:\hz\busybox_a64"

def parse(path):
    d = open(path, 'rb').read()
    assert d[:8] == b'ANDROID!'
    f = struct.unpack_from('<10I', d, 8)
    cmd = d[64:64+512].split(b'\x00')[0].decode()
    ps = f[7]
    p = lambda n: (n + ps - 1) // ps * ps
    ok = ps
    orr = ok + p(f[0])
    os_ = orr + p(f[2])
    odt = os_ + p(f[4])
    return dict(raw=d, f=f, cmd=cmd, ps=ps, id=d[48:64],
                kernel=d[ok:ok+f[0]], ramdisk=d[orr:orr+f[2]], dtb=d[odt:odt+f[4]])

def walk_cpio(raw):
    out = []
    i = 0
    while i < len(raw):
        h = raw[i:i+110]
        if h[:6] != b'070701':
            raise ValueError("bad cpio magic at %d" % i)
        f = [int(h[6+j*8:14+j*8], 16) for j in range(13)]
        mode, size, namesize = f[1], f[6], f[11]
        name = raw[i+110:i+110+namesize-1].decode()
        i2 = (i + 110 + namesize + 3) & ~3
        data = raw[i2:i2+size]
        i = (i2 + size + 3) & ~3
        out.append(dict(name=name, mode=mode, size=size, data=data))
        if name == 'TRAILER!!!':
            break
    return out

def cpio_entry(ino, mode, uid, gid, nlink, mtime, data, name, dev=0, rdev=0):
    nm = name.encode() + b'\x00'
    h = b'070701' + b''.join(b'%08X' % x for x in
        (ino, mode, uid, gid, nlink, mtime, len(data), dev >> 8, dev & 0xff,
         rdev >> 8, rdev & 0xff, len(nm), 0))
    out = h + nm
    out += b'\x00' * ((4 - len(out) % 4) % 4)
    out += data
    out += b'\x00' * ((4 - len(data) % 4) % 4)
    return out

INIT = r'''#!/bin/busybox sh
BB=/bin/busybox
$BB mkdir -p /dev/block /proc /sys /log
$BB mknod /dev/console c 5 1 2>/dev/null
$BB mknod /dev/null    c 1 3 2>/dev/null
$BB mount -t proc  proc  /proc 2>/dev/null
$BB mount -t sysfs sysfs /sys  2>/dev/null
$BB mknod /dev/block/logfs b 259 30 2>/dev/null
LOG=/log
if ! $BB mount -t ext4 -o rw /dev/block/logfs /log 2>/dev/null; then
  $BB mknod /dev/block/cache b 259 37 2>/dev/null
  LOGF=/log
  if ! $BB mount -t ext4 -o rw /dev/block/cache /log 2>/dev/null; then
    $BB mount -t tmpfs none /log 2>/dev/null
    LOG=/log
  fi
fi
OUT=$LOG/kmsg.txt
echo "=== SHIM START ===" > $OUT
echo "mount logfs : $($BB cat /proc/mounts | $BB grep -c logfs)" >> $OUT
echo "logdir      : $( $BB ls -ld /log 2>&1 | $BB cat )" >> $OUT
echo "--- kernel dmesg (from buf) ---" >> $OUT
$BB dmesg >> $OUT 2>&1
$BB sync
$BB setsid $BB sh -c 'exec $0 cat /dev/kmsg >> '"$OUT"' 2>&1' $BB &
$BB setsid $BB sh -c '$0 sync' $BB &
echo "=== exec /init.real ===" >> $OUT
$BB sync
exec /init.real
'''

def build_shim_ramdisk(template_rd, out_rd):
    rd = gzip.decompress(template_rd) if template_rd[:2] == b'\x1f\x8b' else template_rd
    ents = walk_cpio(rd)
    bbdata = open(BB, 'rb').read()
    ino = 300000
    out = b''
    seen_init = False
    for e in ents:
        if e['name'] == 'TRAILER!!!':
            continue
        if e['name'] == 'init':
            seen_init = True
            out += cpio_entry(ino, e['mode'], 0, 0, 1, 0, e['data'], 'init.real'); ino += 1
        else:
            out += cpio_entry(ino, e['mode'], 0, 0, 1, 0, e['data'], e['name']); ino += 1
    assert seen_init
    out += cpio_entry(ino, 0o40755, 0, 0, 2, 0, b'', 'bin'); ino += 1
    out += cpio_entry(ino, 0o100755, 0, 0, 1, 0, bbdata, 'bin/busybox'); ino += 1
    out += cpio_entry(ino, 0o100750, 0, 0, 1, 0, INIT.encode(), 'init'); ino += 1
    out += cpio_entry(ino, 0, 0, 0, 1, 0, b'', 'TRAILER!!!')
    gz = gzip.compress(out, 9, mtime=0)
    open(out_rd, 'wb').write(gz)
    return len(out), len(gz), len(ents)

def build_boot(header_src, kernel, ramdisk, dtb, cmd, out):
    f = list(header_src['f'])
    ps = f[7]
    f[0] = len(kernel); f[2] = len(ramdisk); f[4] = len(dtb)
    p = lambda n: (n + ps - 1) // ps * ps
    cmdline = cmd.encode() + b'\x00'
    assert len(cmdline) <= 512
    hdr = b'ANDROID!' + struct.pack('<10I', *f) + header_src['id'] + \
          cmdline.ljust(512, b'\x00') + b'\x00' * 1024
    assert len(hdr) == 1600
    body = hdr.ljust(ps, b'\x00')
    body += kernel + b'\x00' * (p(len(kernel)) - len(kernel))
    body += ramdisk + b'\x00' * (p(len(ramdisk)) - len(ramdisk))
    if dtb:
        body += dtb + b'\x00' * (p(len(dtb)) - len(dtb))
    open(out, 'wb').write(body)
    return len(body)

def verify(path, expect_bb=True):
    b = parse(path)
    print("  verify", os.path.basename(path))
    print("   page %d ksize %d rdsize %d dtbsize %d" % (b['ps'], b['f'][0], b['f'][2], b['f'][4]))
    print("   cmdline:", b['cmd'])
    rd = b['ramdisk']
    raw = gzip.decompress(rd)
    ents = walk_cpio(raw)
    names = [e['name'] for e in ents]
    print("   cpio entries %d, init=%s init.real=%s busybox=%s" % (
        len(ents), 'init' in names, 'init.real' in names, 'bin/busybox' in names))
    d = {e['name']: e for e in ents}
    assert names[-1] == 'TRAILER!!!'
    assert d['init']['mode'] == 0o100750
    assert d['init.real']['mode'] == 0o100750
    assert d['bin']['mode'] == 0o40755
    bb = d['bin/busybox']['data']
    src = open(BB, 'rb').read()
    print("   busybox bytes %d sha %s match=%s" % (len(bb), hashlib.sha256(bb).hexdigest()[:16], bb == src))
    assert bb == src
    script = d['init']['data'].decode()
    assert script.startswith('#!/bin/busybox sh')
    assert ('exec /init.real' in script) or ('PROBE START' in script)
    assert len(script.encode()) == d['init']['size']
    # 内核段完整性
    k = b['kernel']
    print("   kernel bytes %d magic %s" % (len(k), k[:2].hex()))
    if k[:2] == b'\x1f\x8b':
        try:
            u = zlib.decompressobj(16 + zlib.MAX_WBITS)
            out = u.decompress(k)
            print("   kernel gunzip ok -> %d bytes" % len(out))
        except Exception as ex:
            print("   !! kernel gunzip FAIL", ex)
            raise
    return b

if __name__ == '__main__':
    tpl = parse(T17)
    tg = parse(SAGIT)
    print("template A16: ks=%d ka=%d rs=%d ra=%d ta=%d ps=%d" % (
        tpl['f'][0], tpl['f'][1], tpl['f'][2], tpl['f'][3], tpl['f'][6], tpl['ps']))
    cmd = tpl['cmd'] + " androidboot.force_normal_boot=1" if False else tpl['cmd']
    out_rd = r"D:\hz\boot_build\ramdisk_shim.img"
    n, g, e = build_shim_ramdisk(tpl['ramdisk'], out_rd)
    print("shim ramdisk: cpio %d gz %d from %d entries" % (n, g, e))
    shim = open(out_rd, 'rb').read()

    # S2 对照组：lineage A16 内核 + shim
    s2 = r"D:\hz\boot_build\boot_s2_a16_shim.img"
    print("built S2", build_boot(tpl, tpl['kernel'], shim, b'', cmd, s2))
    verify(s2)

    # S1：sagit 内核(有erofs) + shim
    s1 = r"D:\hz\boot_build\boot_s1_sagit_shim.img"
    print("built S1", build_boot(tpl, tg['kernel'], shim, b'', cmd, s1))
    verify(s1)
