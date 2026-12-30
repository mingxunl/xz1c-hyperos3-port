import sys, os
sys.path.insert(0, r"D:\hz")
import make_shim as M

INIT2 = r'''#!/bin/busybox sh
BB=/bin/busybox
$BB mkdir -p /dev/block /proc /sys /log
$BB mknod /dev/console c 5 1 2>/dev/null
$BB mknod /dev/null    c 1 3 2>/dev/null
$BB mknod /dev/zero    c 1 5 2>/dev/null
$BB mount -t proc  proc  /proc 2>/dev/null
$BB mount -t sysfs sysfs /sys  2>/dev/null

# --- 1. 选日志落点 ---
$BB mknod /dev/block/logfs b 259 30 2>/dev/null
LOG=/log
if ! $BB mount -t ext4 -o rw /dev/block/logfs /log 2>/dev/null; then
  $BB mknod /dev/block/cache b 259 37 2>/dev/null
  if ! $BB mount -t ext4 -o rw /dev/block/cache /log 2>/dev/null; then
    $BB mount -t tmpfs none /log 2>/dev/null
  fi
fi
OUT=$LOG/kmsg.txt
echo "=== SHIM2 START ===" > $OUT
echo "--- cmdline ---"      >> $OUT
$BB cat /proc/cmdline       >> $OUT 2>&1
echo ""                     >> $OUT
echo "--- kernel ---"       >> $OUT
$BB cat /proc/version       >> $OUT 2>&1

# --- 2. 从 sysfs 建块设备节点 + by-name 软链（内核无 devtmpfs，必须自己建）---
echo "--- block devices (sysfs) ---" >> $OUT
HOST=/dev/block/platform/soc/1da4000.ufshc
BN=$HOST/by-name
$BB mkdir -p $BN /dev/block/by-name /dev/block/bootdevice/by-name
$BB ln -sfn $HOST /dev/block/bootdevice 2>/dev/null
for d in /sys/class/block/sd*; do
  n=$($BB basename $d)
  case $n in *[0-9]) ;; *) continue ;; esac
  dev=$($BB cat $d/dev 2>/dev/null)
  [ -z "$dev" ] && continue
  maj=${dev%%:*}; min=${dev##*:}
  $BB mknod /dev/block/$n b $maj $min 2>/dev/null
  part=$($BB cat $d/uevent 2>/dev/null | $BB grep '^PARTNAME=' | $BB cut -d= -f2)
  if [ -n "$part" ]; then
    $BB ln -sf /dev/block/$n $BN/$part 2>/dev/null
    $BB ln -sf /dev/block/$n /dev/block/by-name/$part 2>/dev/null
    $BB ln -sf /dev/block/$n /dev/block/bootdevice/by-name/$part 2>/dev/null
    echo "$n $maj:$min -> $part" >> $OUT
  else
    echo "$n $maj:$min -> (无PARTNAME)" >> $OUT
  fi
done

# --- 3. 关键节点核查 ---
echo "--- key nodes ---" >> $OUT
for k in system vendor logfs cache userdata; do
  if [ -e $BN/$k ]; then
    echo "by-name/$k -> $($BB readlink $BN/$k)" >> $OUT
  else
    echo "by-name/$k 缺失！" >> $OUT
  fi
done

# --- 4. DT 里的 fstab 节点（决定首阶段挂什么）---
echo "--- dt fstab ---" >> $OUT
if [ -d /proc/device-tree/firmware/android/fstab ]; then
  echo "存在 /proc/device-tree/firmware/android/fstab" >> $OUT
  for e in /proc/device-tree/firmware/android/fstab/*; do
    echo " entry: $($BB basename $e)" >> $OUT
  done
else
  echo "!!! 没有 DT fstab 节点 —— 首阶段将无 fstab 可读，必重启" >> $OUT
fi
echo "--- dt compatible ---" >> $OUT
$BB tr '\0' ' ' < /proc/device-tree/compatible >> $OUT 2>&1
echo "" >> $OUT

# --- 5. 文件系统探测（能不能认出 ext4）---
echo "--- fs probe ---" >> $OUT
for k in system vendor; do
  if [ -e $BN/$k ]; then
    $BB dd if=$BN/$k bs=1024 skip=1 count=1 2>/dev/null | $BB strings | $BB grep -m1 -i 'ext4\|erofs\|f2fs' >> $OUT 2>&1
  fi
done

# --- 6. 全量 dmesg + 持续 /dev/kmsg ---
echo "--- kernel dmesg (buffer) ---" >> $OUT
$BB dmesg >> $OUT 2>&1
$BB sync
$BB setsid $BB sh -c 'exec $0 cat /dev/kmsg >> '"$OUT"' 2>&1' $BB &
echo "=== exec /init.real ===" >> $OUT
$BB sync
exec /init.real
'''

def build(outdir=r"D:\hz\boot_build"):
    tpl = M.parse(M.T17)
    rd_gz = tpl['ramdisk']
    rd = M.gzip.decompress(rd_gz)
    ents = M.walk_cpio(rd)
    bbdata = open(M.BB, 'rb').read()
    ino = 300000
    out = b''
    seen = False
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
    out += M.cpio_entry(ino, 0o100750, 0, 0, 1, 0, INIT2.encode(), 'init'); ino += 1
    out += M.cpio_entry(ino, 0, 0, 0, 1, 0, b'', 'TRAILER!!!')
    gz = M.gzip.compress(out, 9, mtime=0)
    p = os.path.join(outdir, "ramdisk_shim2.img")
    open(p, 'wb').write(gz)
    print("shim2 ramdisk: cpio %d gz %d (%s)" % (len(out), len(gz), p))
    return gz

if __name__ == '__main__':
    build()
