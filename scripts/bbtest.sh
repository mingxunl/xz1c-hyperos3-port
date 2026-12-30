#!/system/bin/sh
BB=/tmp/busybox
chmod 755 $BB
echo "== run =="
$BB | head -2
echo "== sh =="
$BB sh -c 'echo SH_OK'
echo "== applets =="
$BB --list | wc -l
for a in mount umount cat sync setsid mkdir sleep mkfs.ext2 mkfs.ext4 tail grep; do
  if $BB --list | grep -qx "$a"; then echo "$a yes"; else echo "$a NO"; fi
done
echo "== test mount tmpfs =="
mkdir -p /tmp/bbmnt
$BB mount -t tmpfs none /tmp/bbmnt && echo MOUNT_OK || echo MOUNT_FAIL
echo hello > /tmp/bbmnt/t.txt
cat /tmp/bbmnt/t.txt
$BB umount /tmp/bbmnt && echo UMOUNT_OK
