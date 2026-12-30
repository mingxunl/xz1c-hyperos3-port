import sys, os
sys.path.insert(0, r"D:\hz")
import make_shim as M

# 纯探测版：只验证 内核 -> DT -> UFS -> by-name -> 挂 system/vendor，不跑 system 的 init
INIT_P = r'''#!/bin/busybox sh
BB=/bin/busybox
$BB mkdir -p /dev/block /proc /sys /log
$BB mknod /dev/console c 5 1 2>/dev/null
$BB mknod /dev/null c 1 3 2>/dev/null
$BB mount -t proc proc /proc 2>/dev/null
$BB mount -t sysfs sysfs /sys 2>/dev/null

$BB mknod /dev/block/logfs b 259 30 2>/dev/null
if ! $BB mount -t ext4 -o rw /dev/block/logfs /log 2>/dev/null; then
  $BB mount -t tmpfs none /log 2>/dev/null
fi
OUT=/log/probe.txt
echo "=== PROBE START (不执行 system 的 init) ===" > $OUT

HOST=/dev/block/platform/soc/1da4000.ufshc
BN=$HOST/by-name
$BB mkdir -p $BN /dev/block/by-name /dev/block/bootdevice/by-name
$BB ln -sfn $HOST /dev/block/bootdevice 2>/dev/null
for d in /sys/class/block/sd*; do
  n=$($BB basename $d)
  case $n in *[0-9]) ;; *) continue ;; esac
  dev=$($BB cat $d/dev 2>/dev/null); [ -z "$dev" ] && continue
  maj=${dev%%:*}; min=${dev##*:}
  $BB mknod /dev/block/$n b $maj $min 2>/dev/null
  part=$($BB cat $d/uevent 2>/dev/null | $BB grep '^PARTNAME=' | $BB cut -d= -f2)
  if [ -n "$part" ]; then
    $BB ln -sf /dev/block/$n $BN/$part 2>/dev/null
    $BB ln -sf /dev/block/$n /dev/block/by-name/$part 2>/dev/null
    $BB ln -sf /dev/block/$n /dev/block/bootdevice/by-name/$part 2>/dev/null
    echo "dev $n $maj:$min $part" >> $OUT
  fi
done

echo "--- mount system ---" >> $OUT
$BB mkdir -p /mnt/sys /mnt/ven
if $BB mount -t ext4 -o ro $BN/system /mnt/sys 2>>$OUT; then
  echo "[OK] system 挂载成功" >> $OUT
  echo "  根目录: $($BB ls /mnt/sys | $BB tr '\n' ' ')" >> $OUT
  echo "  system/: $($BB ls /mnt/sys/system 2>/dev/null | $BB tr '\n' ' ' | $BB cut -c1-300)" >> $OUT
  echo "  apex 数: $($BB ls /mnt/sys/system/apex 2>/dev/null | $BB wc -l)" >> $OUT
  echo "  init: $($BB ls -l /mnt/sys/system/bin/init 2>/dev/null)" >> $OUT
else
  echo "[FAIL] system 挂载失败" >> $OUT
fi
echo "--- mount vendor ---" >> $OUT
if $BB mount -t ext4 -o ro $BN/vendor /mnt/ven 2>>$OUT; then
  echo "[OK] vendor 挂载成功，etc 条目: $($BB ls /mnt/ven/etc | $BB wc -l)" >> $OUT
else
  echo "[FAIL] vendor 挂载失败" >> $OUT
fi

echo "--- erofs 支持 ---" >> $OUT
if $BB grep -q erofs /proc/filesystems; then
  echo "[OK] /proc/filesystems 里有 erofs（内核带驱动）" >> $OUT
else
  echo "[NO] /proc/filesystems 里没有 erofs" >> $OUT
fi
$BB ls /sys/fs 2>/dev/null | $BB tr '\n' ' ' >> $OUT
echo "" >> $OUT

echo "--- dmesg ---" >> $OUT
$BB dmesg >> $OUT 2>&1
$BB sync
echo "=== PROBE 结束，保持存活 600 秒 ===" >> $OUT
$BB sync
$BB sleep 600
'''

def build(outdir=r"D:\hz\boot_build"):
    tpl = M.parse(M.T17)
    rd = M.gzip.decompress(tpl['ramdisk'])
    ents = M.walk_cpio(rd)
    bbdata = open(M.BB, 'rb').read()
    ino = 300000; out = b''; seen = False
    for e in ents:
        if e['name'] == 'TRAILER!!!':
            continue
        if e['name'] == 'init':
            seen = True
            out += M.cpio_entry(ino, e['mode'], 0, 0, 1, 0, e['data'], 'init.real'); ino += 1
        else:
            out += M.cpio_entry(ino, e['mode'], 0, 0, 1, 0, e['data'], e['name']); ino += 1
    assert seen
    out += M.cpio_entry(ino, 0o40755, 0, 0, 2, 0, b'', 'bin'); ino += 1
    out += M.cpio_entry(ino, 0o100755, 0, 0, 1, 0, bbdata, 'bin/busybox'); ino += 1
    out += M.cpio_entry(ino, 0o100750, 0, 0, 1, 0, INIT_P.encode(), 'init'); ino += 1
    out += M.cpio_entry(ino, 0, 0, 0, 1, 0, b'', 'TRAILER!!!')
    gz = M.gzip.compress(out, 9, mtime=0)
    p = os.path.join(outdir, "ramdisk_probe.img")
    open(p, 'wb').write(gz)
    print("probe ramdisk: cpio %d gz %d" % (len(out), len(gz)))

    k = M.parse(M.SAGIT)['kernel']
    dtb = open(r"D:\hz\lilac_dtb.bin", 'rb').read()
    bp = os.path.join(outdir, "boot_vP1.img")
    M.build_boot(tpl, k, gz, dtb, tpl['cmd'], bp)
    print("boot_vP1.img %d bytes" % os.path.getsize(bp))
    M.verify(bp)
    return bp

if __name__ == '__main__':
    build()
