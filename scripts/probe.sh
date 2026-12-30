#!/system/bin/sh
echo "=== by-name ==="
ls -l /dev/block/bootdevice/by-name/ | sed 's|/dev/block/bootdevice/by-name/||' | head -70
echo "=== blkid ==="
for p in sda64 sda65 sda66 sda53 sda46; do echo -n "$p: "; blkid /dev/block/$p 2>&1 | head -1; done
echo "=== system root ==="
ls /tmp/s 2>&1 | head -25
echo "=== build.prop ==="
ls -l /tmp/s/build.prop /tmp/s/system/build.prop 2>&1 | head -5
echo "=== df ==="
df /tmp/s /tmp/v 2>&1
echo "=== vendor fstab/lilac head ==="
head -20 /tmp/v/etc/fstab.lilac 2>&1
echo "=== genesis: vendor init.rc device ==="
grep -rE "ro.hardware|androidboot.hardware" /tmp/v/etc/init/*.rc 2>/dev/null | head -5
