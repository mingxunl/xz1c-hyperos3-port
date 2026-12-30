#!/system/bin/sh
BB=/tmp/busybox
echo "== mke2fs? =="
ls -l /sbin/mke2fs /system/bin/mke2fs 2>&1 | head -3
echo "== format logfs (8MB) =="
/sbin/mke2fs -F -t ext4 -m 0 /dev/block/sda46 2>&1 | tail -5
echo "== mount logfs =="
$BB mkdir -p /tmp/log
$BB mount -t ext4 -o rw /dev/block/sda46 /tmp/log && echo LOGFS_MOUNT_OK || echo LOGFS_MOUNT_FAIL
echo "== write/read test =="
echo TEST123 > /tmp/log/t.txt
$BB sync
cat /tmp/log/t.txt
df /tmp/log 2>&1
echo "== shim dry-run: cat /proc/kmsg -> file for 6s =="
$BB setsid $BB sh -c 'while :; do /tmp/busybox cat /proc/kmsg >> /tmp/log/kmsg_dry.txt; /tmp/busybox sync; done' &
PID=$!
sleep 6
kill $PID 2>/dev/null
$BB sync
ls -l /tmp/log/kmsg_dry.txt 2>&1
echo "== head =="
head -6 /tmp/log/kmsg_dry.txt 2>&1
echo "== tail =="
tail -4 /tmp/log/kmsg_dry.txt 2>&1
echo "== nul check =="
od -An -c /tmp/log/kmsg_dry.txt 2>/dev/null | head -3
