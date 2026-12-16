#!/bin/sh
# dump_rootfs.sh — 在设备上打包原版系统（只读采集，不改系统）
# 产物：/userdisk/rootfs.tar（文件树）+ /userdisk/system_a.img（分区镜像）
set -e
OUT=/userdisk/fw_dump
mkdir -p $OUT
echo '[1/3] 文件树 tar ...'
tar -cf $OUT/rootfs.tar \
    --exclude=/proc --exclude=/sys --exclude=/dev --exclude=/tmp \
    --exclude=/run --exclude=/mnt --exclude=/media \
    --exclude=/userdisk --exclude=/userdata --exclude=/sdcard \
    --exclude=/udisk --exclude=/misc --exclude=/dev/shm \
    -C / . 2>/dev/null || true
ls -l $OUT/rootfs.tar
echo '[2/3] system_a 分区镜像 (2.5G) ...'
dd if=/dev/mmcblk0p9 of=$OUT/system_a.img bs=4M 2>&1 | tail -2
ls -l $OUT/system_a.img
echo '[3/3] 小文件：cmdline / mounts / 分区表 ...'
cat /proc/cmdline > $OUT/cmdline.txt
cat /proc/partitions > $OUT/partitions.txt
mount > $OUT/mounts.txt
df -h > $OUT/df.txt
ls -l $OUT