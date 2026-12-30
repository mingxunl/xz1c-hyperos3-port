#!/system/bin/sh
BB=/tmp/busybox
echo "== dmesg_restrict =="
cat /proc/sys/kernel/dmesg_restrict 2>&1
echo "== dmesg lines =="
$BB dmesg 2>&1 | wc -l
echo "== cat /proc/kmsg (2s timeout) =="
$BB timeout 2 $BB cat /proc/kmsg 2>&1 | head -3
echo "rc=$?"
echo "== cat /dev/kmsg (2s timeout) =="
$BB timeout 2 $BB cat /dev/kmsg 2>&1 | head -3
echo "rc=$?"
echo "== read 1 record from /dev/kmsg via dd =="
$BB dd if=/dev/kmsg bs=512 count=1 2>&1 | head -3
echo "== who holds kmsg =="
ls -l /proc/kmsg /dev/kmsg 2>&1
