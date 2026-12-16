echo ===DT_SC2356_STRINGS===
for f in rockchip,camera-module-name rockchip,camera-module-lens-name rockchip,camera-module-index rockchip,camera-module-facing clock-names status; do printf '%s=' "$f"; tr '\0' ' ' < "/proc/device-tree/i2c@ffa40000/sc2356@30/$f" 2>/dev/null; echo; done
echo ===SC2356_WINDOW_STAT===
cat /sys/bus/i2c/devices/5-0030/sc2356_window_stat 2>&1 | head -5
echo ===MODULES_VERSION===
for m in video_rkcif video_rkisp videobuf2_v4l2; do echo "$m initstate=$(cat /sys/module/$m/initstate 2>/dev/null)"; done
echo ===PLAT_DRV===
ls /sys/bus/platform/drivers/rkcif /sys/bus/platform/drivers/rkisp 2>/dev/null
echo ===V4L_SUBDEV===
ls /dev/v4l-subdev* 2>/dev/null | tr '\n' ' '; echo
echo ===MEDIA0_ENTITIES===
media-ctl -d /dev/media0 -p 2>&1 | grep -E '^\s*(entity|device node)' | head -80
echo ===MEDIA2_ENTITIES===
media-ctl -d /dev/media2 -p 2>&1 | grep -E '^\s*(entity|device node)' | head -60
echo ===MEDIA2_SC2356_LINKS===
media-ctl -d /dev/media2 -p 2>&1 | grep -E 'sc2356|dphy0|mipi0-csi2' | head -20
echo ===MEDIA0_SC2356_LINKS===
media-ctl -d /dev/media0 -p 2>&1 | grep -E 'sc2356|dphy0|mipi0-csi2' | head -20
echo ===LIB_SEARCH===
for d in /oem/YoudaoDictPen/output/libs /etc/miniapp/jsapis /usr/lib; do echo "-- $d"; ls $d 2>/dev/null | grep -Ei 'jsapi|yddal|cam|vision|core' | head -20; done
echo ===GREP_JSAPI_LIB===
grep -l -a 'JSHeadCameraProxy' /oem/YoudaoDictPen/output/libs/*.so /etc/miniapp/jsapis/*.so /usr/lib/*.so 2>/dev/null | head -10
echo ===DONE===