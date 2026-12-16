#!/bin/sh
# Read-only scan of app *.js.bin atoms on the device (NUL-stripped).
PAT='getCameraList|setTakepictureRusult|getTakepictureRusult|onCameraChange|onTakepictureFinish|getCameraManager|startService|stopService|playMedia|onDeviceAdd|onDeviceRemove|onCurDeviceRemove|onStopResult|onisFinish|ScreenCast|checkHasOtaResourceUpdate|getDataMigrateFlag|getDataMigrateCounts|setDataMigrateCounts|getDataOSUpdateCounts|setDataOSUpdateCounts|getDataMigrateIsFinished|getVersionDescribe|getVersionMsg|getUpdateStep|getProcessType|getUpdateProgressValue|getIsPause|getOtaFileSize|otaUpdateFinished|setUpdateSwitch|setDownloadPause|onUpdateProgressBar|onUpdateVersionStep|onCheckUpdate|onStartDownload|onReStart|getPinStatus|onPinChanged|setListeningList|onResourceAdded|onResourceRemoved|onResourceUpdated|onResourceChanging|onErrorOccured|resourceUpdating|resourceAdded|resourceRemoved|resourceUpdated|uploadApplog|detectingCrashLogs|gzipApplogDir|getUploadStatus|checkRecoveryLogDirExist|clearRecoveryLogDir|onUploadProgress|onUploadSuccess|onDetectingCrashLogs|onGzipApplogDir|onGetUploadStatus|setDataSource|setVideoSurface|videoCrop|setAudioDeviceType|CVPlayer|requestVideoPlayer|onVideoPlayerRequestInfo|onVideoPlayerAudioTypeChanged|VideoPlayer|playTts|requestTts|onPlayStatusChanged|onRequestTtsResult|StreamTTS|startVideoEngine|stopVideoEngine|interruptVideo|sendPCMFile|sendMP3File|setImageDataBuffer|setBackgroundMode|VHuman|onDrawFrame|onReady|getBatteryCapacity|getBatteryStatus|isCharging|batteryInfoChange|onNotifyBatteryInfo|BatteryInfo'
BASE=/userdisk/secondary/miniapp/data/mini_app/pkg
echo 'META|apps|'$(ls -d $BASE/*/ 2>/dev/null | wc -l)'|jsbin|'$(find $BASE -name '*.js.bin' 2>/dev/null | wc -l)
for d in $BASE/*/; do
  id=$(basename "$d")
  name=""
  for s in a b; do f="$d/$s/manifest.json"; if [ -f "$f" ]; then name=$(grep -a -o '"appName"[^,}]*' "$f" 2>/dev/null | head -1 | sed 's/.*"appName"[^:]*:[[:space:]]*"//; s/"$//'); [ -n "$name" ] && break; fi; done
  hits=$(find "$d" -name '*.js.bin' -exec sh -c 'for f; do tr -d "\000" < "$f" 2>/dev/null | grep -a -o -E "$1" 2>/dev/null; done' _ "$PAT" {} + 2>/dev/null | sort -u | tr '\n' ',')
  echo "APP|$id|$name|$hits"
done
echo '=== native libs referencing libjsapi_export.so / core ==='
find $BASE -name 'libjsapi_*.so' -exec sh -c 'for f; do if grep -aq "libjsapi_export\.so" "$f"; then echo "NEEDED_SECONDARY|$f"; fi; if grep -aq "libjsapi_export_core\.so" "$f"; then echo "NEEDED_CORE|$f"; fi; done' _ {} + 2>/dev/null
