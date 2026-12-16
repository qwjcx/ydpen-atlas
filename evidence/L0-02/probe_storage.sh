#!/bin/sh
# L0-02 read-only storage probe. No writes to block devices.
echo '=== uname ==='
uname -a
echo '=== /proc/cmdline ==='
cat /proc/cmdline
echo '=== /sys/block/mmcblk0/size (512B sectors) ==='
cat /sys/block/mmcblk0/size
echo '=== /sys/block/mmcblk0 entries ==='
ls /sys/block/mmcblk0/ 2>/dev/null | tr '\n' ' '; echo
for x in boot0 boot1 rpmb; do echo -n "$x size: "; cat /sys/block/mmcblk0/$x/size 2>/dev/null; echo -n "$x force_ro: "; cat /sys/block/mmcblk0/$x/force_ro 2>/dev/null; echo -n "$x ro: "; cat /sys/block/mmcblk0/$x/ro 2>/dev/null; done
echo '=== mmc device attrs (no serial/cid) ==='
for f in type name manfid oemid fwrev hwrev date; do echo -n "$f: "; cat /sys/block/mmcblk0/device/$f 2>/dev/null; echo; done
echo '=== queue limits ==='
for f in logical_block_size physical_block_size max_hw_sectors_kb max_sectors_kb read_ahead_kb scheduler nr_requests; do echo -n "$f: "; cat /sys/block/mmcblk0/queue/$f 2>/dev/null; echo; done
echo '=== /proc/partitions ==='
cat /proc/partitions
echo '=== /dev/block/by-name ==='
ls -l /dev/block/by-name 2>/dev/null
echo '=== /proc/mounts (mmc only) ==='
grep mmcblk /proc/mounts
echo '=== df ==='
df -h
echo '=== tools ==='
for t in fdisk sgdisk parted gdisk blkid dumpe2fs tune2fs debugfs dump.erofs erofsfuse fsck.ext4 resize2fs mountpoint; do command -v $t 2>/dev/null; done
echo '=== blkid ==='
blkid /dev/mmcblk0p1 /dev/mmcblk0p2 /dev/mmcblk0p3 /dev/mmcblk0p4 /dev/mmcblk0p5 /dev/mmcblk0p6 /dev/mmcblk0p7 /dev/mmcblk0p8 /dev/mmcblk0p9 /dev/mmcblk0p10 /dev/mmcblk0p11 /dev/mmcblk0p12 2>&1 | sed 's/UUID="[^"]*"/UUID="<redacted>"/g'
echo '=== dumpe2fs p11 ==='
dumpe2fs -h /dev/mmcblk0p11 2>/dev/null | grep -E 'Filesystem volume name|Filesystem features|Filesystem state|Filesystem OS type|Inode count|Block count|Reserved block count|Free blocks|Free inodes|Block size|Fragment size|Journal inode|Default mount options|Filesystem created|Last mount time|Last write time|Mount count|Maximum mount count|Last checked|Check interval'
echo '=== dumpe2fs p12 ==='
dumpe2fs -h /dev/mmcblk0p12 2>/dev/null | grep -E 'Filesystem volume name|Filesystem features|Filesystem state|Filesystem OS type|Inode count|Block count|Reserved block count|Free blocks|Free inodes|Block size|Fragment size|Journal inode|Default mount options|Filesystem created|Last mount time|Last write time|Mount count|Maximum mount count|Last checked|Check interval'
echo '=== partition table (read-only) ==='
if command -v sgdisk >/dev/null 2>&1; then sgdisk -p /dev/mmcblk0 2>&1 | head -40; fi
if command -v fdisk >/dev/null 2>&1; then fdisk -l /dev/mmcblk0 2>&1 | head -60; fi
if command -v parted >/dev/null 2>&1; then parted -s /dev/mmcblk0 unit s print 2>&1 | head -40; fi
echo '=== /sys/block/mmcblk0p* ==='
for p in /sys/block/mmcblk0p*; do [ -d "$p" ] || continue; echo -n "${p##*/} size="; cat $p/size; echo -n "  start="; cat $p/start; echo -n "  ro="; cat $p/ro; done
echo '=== done ==='