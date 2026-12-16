#!/bin/sh
echo '=== dmesg gc05a2/dw9714/dphy3/lvds2/vir1/mipi2 (live ring) ==='
dmesg | grep -E 'gc05a2|dw9714|csi2-dphy3|rkcif-mipi-lvds2|rkisp-vir1|mipi2-csi2' | head -120
echo '=== DT gc05a2 extra ==='
D=/proc/device-tree/i2c@ffa10000/gc05a2@37
for f in rockchip,camera-module-index lens-focus port name; do printf '%s: ' "$f"; od -An -tx1 "$D/$f" 2>/dev/null | tr -d '\n'; echo; done
ls -R "$D/port" 2>/dev/null
for f in "$D"/port/endpoint/*; do echo "-- $f"; od -An -tx1 "$f" 2>/dev/null | head -3; done
echo '=== DT dw9714 extra ==='
for f in reg rockchip,camera-module-index rockchip,camera-module-facing rockchip,vcm-max-current rockchip,vcm-rated-current rockchip,vcm-start-current rockchip,vcm-step-mode avdd-supply; do printf '%s: ' "$f"; od -An -tx1 "/proc/device-tree/i2c@ffa10000/dw9714@c/$f" 2>/dev/null | tr -d '\n'; echo; done
echo '=== formats video29 ==='
v4l2-ctl -d /dev/video29 --list-formats-ext 2>&1 | head -60
echo '=== get-fmt video29 ==='
v4l2-ctl -d /dev/video29 --get-fmt-video 2>&1 | head -20
echo '=== formats video11 ==='
v4l2-ctl -d /dev/video11 --list-formats-ext 2>&1 | head -40
echo '=== formats video30 ==='
v4l2-ctl -d /dev/video30 --list-formats-ext 2>&1 | head -40
echo '=== subdev7 (gc05a2) controls ==='
v4l2-ctl -d /dev/v4l-subdev7 --all 2>&1 | head -40
echo '=== apps dir ==='
ls /userdisk/secondary/miniapp/data/mini_app/pkg 2>/dev/null | head -60
ls /userdisk/secondary/miniapp/data/mini_app 2>/dev/null | head -30