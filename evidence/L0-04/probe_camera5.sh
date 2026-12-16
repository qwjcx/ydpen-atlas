echo ===RUNCAPPFRAME===
cat /usr/bin/runCapFrame 2>/dev/null | head -120
echo ===CAPTUREFRAME_META===
ls -l /usr/bin/CaptureFrame; sha256sum /usr/bin/CaptureFrame /etc/miniapp/jsapis/libjsapi_export_core.so 2>/dev/null
echo ===CAPTUREFRAME_LDD===
ldd /usr/bin/CaptureFrame 2>&1 | head -20
echo ===CAPTUREFRAME_STRINGS===
strings -a /usr/bin/CaptureFrame | grep -Ei 'headcamera|head_camera|video22|video23|/dev/video|rkaiq|share|socket|ipc|oid|preview' | head -50
echo ===GC05A2_DT===
for p in $(grep -rl gc05a2 /proc/device-tree 2>/dev/null | grep compatible); do d=${p%/compatible}; echo node=$d; for f in rockchip,camera-module-facing rockchip,camera-module-index rockchip,camera-module-name rockchip,camera-module-lens-name; do printf '%s=' "$f"; tr '\0' ' ' < "$d/$f" 2>/dev/null; echo; done; done
echo ===DW9714_NODE===
for p in /proc/device-tree/i2c@ffa10000/*; do echo "${p##*/}"; done
echo ===DONE===