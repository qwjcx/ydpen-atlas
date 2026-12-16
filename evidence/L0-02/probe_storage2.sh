#!/bin/sh
echo '=== boot0/boot1/rpmb sysfs ==='
for d in /sys/block/mmcblk0/mmcblk0boot0 /sys/block/mmcblk0/mmcblk0boot1; do echo "[$d]"; for f in size force_ro ro; do echo -n "$f: "; cat $d/$f 2>/dev/null; echo; done; done
echo '=== rpmb ==='
ls -d /sys/class/rpmb/* 2>/dev/null; ls -l /dev/mmcblk0rpmb 2>/dev/null
echo '=== device misc attrs ==='
for f in preferred_erase_size erase_size boot_info partitions; do echo -n "$f: "; cat /sys/block/mmcblk0/device/$f 2>/dev/null; echo; done
echo '=== ro/rw flags ==='
for d in /sys/block/mmcblk0 /sys/block/mmcblk0/mmcblk0boot0 /sys/block/mmcblk0/mmcblk0boot1; do echo -n "$d: ro="; cat $d/ro 2>/dev/null; done
echo '=== partitions under sys/block/mmcblk0 ==='
for p in /sys/block/mmcblk0/mmcblk0p*; do [ -e "$p/size" ] || continue; echo -n "${p##*/} size="; cat $p/size; echo -n " start="; cat $p/start; echo -n " ro="; cat $p/ro; done
echo '=== /proc/mounts all ==='
cat /proc/mounts
echo '=== /proc/swaps ==='
cat /proc/swaps 2>/dev/null
echo '=== /sys/fs/erofs ==='
ls /sys/fs/erofs 2>/dev/null || echo 'no /sys/fs/erofs'
echo '=== fstab of running rootfs ==='
cat /etc/fstab 2>/dev/null; echo '--- fstab_userdisk ---'; cat /etc/fstab_userdisk 2>/dev/null
echo '=== done ==='