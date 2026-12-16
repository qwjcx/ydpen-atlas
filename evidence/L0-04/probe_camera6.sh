echo ===CAPTUREFRAME_STRINGS_ALL===
strings -a /usr/bin/CaptureFrame | grep -Ei 'share|shm|/dev/video|oid|preview|param|sock|head|frame|push' | head -70
echo ===LIB_SHARE_STRINGS===
strings -a /etc/miniapp/jsapis/libjsapi_export_core.so | grep -Ei 'GetShareMem|ShareMem|shm_|oid_push|CaptureFrame|video-camera|/dev/video|HEAD_CAMERA|head_camera|headCameraPreview|headCamera' | head -50
echo ===LIB_NEAR_HEAD===
strings -a /etc/miniapp/jsapis/libjsapi_export_core.so | grep -n -Ei 'headCamera|HeadCamera' | head -40
echo ===OEM_CAPTURE_CFG===
ls /oem/YoudaoDictPen/output 2>/dev/null | grep -Ei 'cap|cam|isp|rkaiq' | head -20
echo ===DONE===