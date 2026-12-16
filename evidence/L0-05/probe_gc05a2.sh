#!/bin/sh
echo '=== date/uptime/uname ==='
date; cat /proc/uptime; uname -a
echo '=== i2c devices ==='
ls -l /sys/bus/i2c/devices/ | grep -E '2-0037|2-000c'
for d in 2-0037 2-000c; do echo "-- $d"; ls /sys/bus/i2c/devices/$d/; echo "name: $(cat /sys/bus/i2c/devices/$d/name)"; echo "modalias: $(cat /sys/bus/i2c/devices/$d/modalias)"; echo "driver: $(basename $(readlink -f /sys/bus/i2c/devices/$d/driver))" 2>/dev/null; echo "runtime: $(cat /sys/bus/i2c/devices/$d/power/runtime_status 2>/dev/null) / $(cat /sys/bus/i2c/devices/$d/power/control 2>/dev/null)"; done
echo '=== DT i2c@ffa10000 ==='
ls /proc/device-tree/i2c@ffa10000/
for f in compatible clock-frequency status; do printf '%s=' "$f"; tr '\0' ' ' < /proc/device-tree/i2c@ffa10000/$f 2>/dev/null; echo; done
echo '=== gc05a2@37 ==='
ls /proc/device-tree/i2c@ffa10000/gc05a2@37/
for f in compatible status rockchip,camera-module-facing rockchip,camera-module-index rockchip,camera-module-name rockchip,camera-module-lens-name clock-names pinctrl-names; do printf '%s=' "$f"; tr '\0' ' ' < /proc/device-tree/i2c@ffa10000/gc05a2@37/$f 2>/dev/null; echo; done
for f in reg clocks pwdn-gpios reset-gpios avdd-supply dovdd-supply dvdd-supply pinctrl-0; do printf '%s=' "$f"; od -An -tx1 /proc/device-tree/i2c@ffa10000/gc05a2@37/$f 2>/dev/null | tr -d '\n'; echo; done
echo '=== dw9714@c ==='
ls /proc/device-tree/i2c@ffa10000/dw9714@c/ 2>/dev/null
for f in compatible status clock-names; do printf '%s=' "$f"; tr '\0' ' ' < /proc/device-tree/i2c@ffa10000/dw9714@c/$f 2>/dev/null; echo; done
echo '=== video nodes B ==='
for n in 11 12 13 14 15 16 17 18 19 20 21 29 30 31 32 33 34 35; do v=/sys/class/video4linux/video$n; echo "video$n dev=$(cat $v/dev) name=$(cat $v/name) platform=$(basename $(readlink -f $v/device)) driver=$(basename $(readlink -f $v/device/driver))"; done
echo '=== counts ==='
ls -d /sys/class/video4linux/video* | wc -l; ls /dev/video* | wc -l
echo '=== media/subdev ==='
ls /dev/media* /dev/v4l-subdev* 2>/dev/null
echo '=== media1 ==='
media-ctl -p -d /dev/media1 2>&1
echo '=== media3 ==='
media-ctl -p -d /dev/media3 2>&1
echo '=== v4l2-ctl list-devices ==='
v4l2-ctl --list-devices 2>&1
echo '=== modules ==='
grep -E 'gc05a2|dw9714|rkcif|rkisp|videobuf2' /proc/modules
echo '=== sys/module ==='
ls -d /sys/module/video_rkcif /sys/module/video_rkisp /sys/module/gc05a2 /sys/module/dw9714 2>/dev/null
echo '=== i2c drivers ==='
ls /sys/bus/i2c/drivers/ | grep -E 'gc05a2|dw9714'
ls /sys/bus/i2c/drivers/gc05a2/ 2>/dev/null
ls /sys/bus/i2c/drivers/dw9714/ 2>/dev/null
echo '=== platform drivers ==='
ls /sys/bus/platform/drivers/rkcif/ 2>/dev/null | tr '\n' ' '; echo
ls /sys/bus/platform/drivers/rkisp/ 2>/dev/null | tr '\n' ' '; echo
echo '=== video fd holders ==='
for p in /proc/[0-9]*; do pid=${p#/proc/}; for f in $p/fd/*; do t=$(readlink $f 2>/dev/null); case "$t" in /dev/video*|/dev/media*|/dev/v4l-subdev*) echo "$pid $(tr '\0' ' ' < $p/comm 2>/dev/null) $t";; esac; done; done | sort -u -k1,1n -k3,3
echo '=== ps camera procs ==='
ps -eo pid,ppid,args | grep -E 'rkaiq|CaptureFrame|camera|hal-cam|Camera|guardian' | grep -v grep
echo '=== video29 attrs ==='
ls /sys/class/video4linux/video29/
echo '=== v4l2-ctl --info video29 (read-only) ==='
v4l2-ctl -d /dev/video29 --info 2>&1 | head -25
echo '=== v4l2-ctl --info video11 (read-only) ==='
v4l2-ctl -d /dev/video11 --info 2>&1 | head -25
echo '=== DONE ==='