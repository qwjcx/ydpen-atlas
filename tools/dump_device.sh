#!/bin/sh
# dump_device.sh — 只读采集设备信息（在设备上执行）
# 用法: sh dump_device.sh > device_report.txt
set -e

echo "===== UNAME ====="
uname -a
echo
echo "===== CMDLINE ====="
cat /proc/cmdline 2>/dev/null
echo
echo "===== CPUINFO ====="
grep -E "^(processor|model name|Hardware|CPU implementer)" /proc/cpuinfo 2>/dev/null | head -20
echo
echo "===== MEMINFO ====="
head -5 /proc/meminfo 2>/dev/null
echo
echo "===== PARTITIONS ====="
cat /proc/partitions 2>/dev/null
echo
echo "===== PARTITION LABELS ====="
for p in /dev/mmcblk0p* ; do
  [ -b "$p" ] || continue
  echo "$(basename $p): $(blkid $p 2>/dev/null)"
done
echo
echo "===== MOUNTS ====="
mount 2>/dev/null | head -30
echo
echo "===== DISK USAGE ====="
df -h 2>/dev/null
echo
echo "===== PROCESSES ====="
ps -ef 2>/dev/null | grep -v "\[" | head -60
echo
echo "===== INIT SCRIPTS ====="
ls /etc/init.d 2>/dev/null
echo
echo "===== DEVICES: INPUT ====="
ls /dev/input 2>/dev/null
echo
echo "===== DEVICES: AUDIO ====="
cat /proc/asound/cards 2>/dev/null
echo
echo "===== DEVICES: CAMERA ====="
ls /dev/video* 2>/dev/null | head -5
cat /sys/class/video4linux/*/name 2>/dev/null | sort -u | head -10
echo
echo "===== DEVICES: NET ====="
ls /sys/class/net 2>/dev/null
echo
echo "===== DEVICES: POWER ====="
ls /sys/class/power_supply 2>/dev/null
echo
echo "===== MINIAPP PACKAGES ====="
for d in /userdisk/secondary/miniapp/data/mini_app/pkg/*/ ; do
  [ -d "$d" ] || continue
  id=$(basename "$d")
  m=$(ls "$d"*/manifest.json 2>/dev/null | head -1)
  name=""
  [ -n "$m" ] && name=$(grep -o '"appName"[^,]*' "$m" | head -1 | cut -d: -f2 | tr -d '" ')
  so=$(ls "$d"*/libs/libjsapi_*.so 2>/dev/null | head -1)
  echo "$id|$name|$(basename "$so" 2>/dev/null)"
done
echo
echo "===== ENGINE DIRS ====="
ls -la /oem/YoudaoDictPen/output 2>/dev/null
