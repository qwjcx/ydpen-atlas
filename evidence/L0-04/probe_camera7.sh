echo ===CAPTUREFRAME_MAPS_LIBS===
grep -E '\.so' /proc/483/maps 2>/dev/null | awk '{print $6}' | sort -u | head -40
echo ===CAPTUREFRAME_SO_STRINGS===
strings -a /usr/bin/CaptureFrame | grep -E 'lib[^ ]*\.so|\.so' | head -20
echo ===CAPTUREFRAME_IPC===
strings -a /usr/bin/CaptureFrame | grep -Ei 'socket|bind|listen|connect|shm_open|/tmp/|/dev/shm|memfd|ipc|resource' | head -25
echo ===LIB_RKAIQ===
strings -a /etc/miniapp/jsapis/libjsapi_export_core.so | grep -Ei 'sscanf|camera0|camera1|video4|rkcam|isp|shm|share' | head -25
echo ===DONE===