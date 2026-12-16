echo ===MEDIA0_ENTITIES===
media-ctl -d /dev/media0 -p 2>&1 | grep -E '^- entity|device node' | head -60
echo ===MEDIA2_ENTITIES===
media-ctl -d /dev/media2 -p 2>&1 | grep -E '^- entity|device node' | head -40
echo ===MEDIA0_PIPELINE===
media-ctl -d /dev/media0 -p 2>&1 | sed -n '/rockchip-csi2-dphy0/,/subdev3/p' | head -40
echo ===LIB_META===
ls -l /etc/miniapp/jsapis/libjsapi_export_core.so; sha256sum /etc/miniapp/jsapis/libjsapi_export_core.so 2>/dev/null | cut -c1-16
echo ===LIB_SYMS===
nm -D /etc/miniapp/jsapis/libjsapi_export_core.so 2>/dev/null | grep -i -E 'HeadCamera|OnGCCollect' | head -20
echo ===LIB_STRINGS_CAM===
strings -a /etc/miniapp/jsapis/libjsapi_export_core.so | grep -n -E 'HeadCamera|headCamera|head_camera|controlCameraPreview|getOID|/dev/video|rkaiq|CaptureFrame|onDrawHeadCameraFrame' | head -60
echo ===LIB_STRINGS_CAM2===
strings -a /etc/miniapp/jsapis/libjsapi_export_core.so | grep -n -E 'startCapture|stopCapture|ImageDataBuffer|video_node|V4L2|v4l2' | head -60
echo ===PM_STATUS===
cat /sys/bus/i2c/devices/5-0030/power/runtime_status 2>/dev/null; cat /sys/bus/i2c/devices/5-0030/power/control 2>/dev/null
echo ===DEBUGFS===
ls /sys/kernel/debug 2>/dev/null | grep -Ei 'cif|isp|media|v4l|cam|dphy'
echo ===DONE===