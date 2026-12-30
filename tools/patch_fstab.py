import sys, os, gzip, struct
sys.path.insert(0, r'D:\hz')
from hybrid import read_header
from packboot import extract_parts, pack

LILAC = r'F:\hyperos3_port\a16\lineage-23.2-20261206-r2-boot-lilac.img'
SAGIT = r'D:\hz\base317\boot.img'


def parse_cpio(raw):
    entries = []
    pos = 0
    while True:
        i = raw.find(b'070701', pos)
        if i < 0:
            break
        hdr = raw[i:i + 110]
        n = lambda a, b: int(hdr[a:b], 16)
        ino, mode, uid, gid, nlink, mtime, filesize, devmaj, devmin, rdevmaj, rdevmin, namesize, chk = \
            n(6, 14), n(14, 22), n(22, 30), n(30, 38), n(38, 46), n(46, 54), n(54, 62), \
            n(62, 70), n(70, 78), n(78, 86), n(86, 94), n(94, 102), n(102, 110)
        name = raw[i + 110:i + 110 + namesize - 1].decode('utf-8', 'replace')
        dstart = i + 110 + namesize
        dstart += (4 - dstart % 4) % 4
        data = raw[dstart:dstart + filesize]
        entries.append(dict(name=name, mode=mode, uid=uid, gid=gid, nlink=nlink,
                            mtime=mtime, data=data, rdevmaj=rdevmaj, rdevmin=rdevmin))
        pos = dstart + filesize
        if name == 'TRAILER!!!':
            break
    return entries


def build_cpio(entries):
    out = bytearray()
    ino = 300000
    for e in entries:
        name = e['name'].encode()
        out += b'070701' + b'%08X' % ino + b'%08X' % e['mode'] + b'%08X' % e['uid'] + \
               b'%08X' % e['gid'] + b'%08X' % e['nlink'] + b'%08X' % e['mtime'] + \
               b'%08X' % len(e['data']) + b'%08X' % 0 + b'%08X' % 0 + \
               b'%08X' % e['rdevmaj'] + b'%08X' % e['rdevmin'] + \
               b'%08X' % (len(name) + 1) + b'%08X' % 0
        out += name + b'\x00'
        while len(out) % 4:
            out += b'\x00'
        out += e['data']
        while len(out) % 4:
            out += b'\x00'
        ino += 1
    return bytes(out)


lh, lkern, lrd = extract_parts(LILAC)
sh, skern, srd = extract_parts(SAGIT)
raw = gzip.decompress(srd)
ents = parse_cpio(raw)
print('entries', len(ents))

changed = False
for e in ents:
    if e['name'] == 'system/etc/fstab.qcom':
        t = e['data'].decode()
        t2 = t.replace('/dev/block/by-name/cust', '/dev/block/by-name/vendor')
        # lilac 无 software 分区，避免不必要挂载失败：保留其它
        e['data'] = t2.encode()
        changed = True
        print('fstab patched:', 'by-name/vendor' in t2)
if not changed:
    raise SystemExit('fstab not found')

newcpio = build_cpio(ents)
gzb = gzip.compress(newcpio, 6, mtime=0)
print('new ramdisk gz', len(gzb), 'unpacked', len(newcpio))
open(r'D:\hz\sagit_rd_patched.cpio.gz', 'wb').write(gzb)

pack(r'D:\hz\boot_build\boot_m6.img', lkern, gzb, sh['cmdline'], sh['extra_cmdline'],
     os_version=sh['os_version'])
