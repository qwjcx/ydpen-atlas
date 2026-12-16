#!/bin/sh
echo '### APPOLOG_LS'
ls -la /data/applog 2>&1 | head -60
echo '### SYSLOG_LS'
ls -la /userdata/syslog 2>&1 | head -20; wc -l /userdata/syslog/messages 2>&1
echo '### SYSLOG_GREP'
grep -aE 'guardian|ubus|runDictPen|runWifiMgr|runWpas|wifi-manager|wpa_supplicant|CaptureFrame|sysconfig-manager|rkaiq|miniapp|SoundPlayer|SoundRecord|bluetoothd|bt-manager|bluealsa|ota_mgr|S01systeminit|S50launcher' /userdata/syslog/messages 2>/dev/null | tail -50
echo '### SYSLOG_HEAD'
head -20 /userdata/syslog/messages 2>/dev/null
echo '### DMESG_GREP'
dmesg | grep -iE 'bes2600|wlan|bluetooth|hci|rkaiq|rkisp|gc05|gc08|sc4330|S01systeminit|snd|alsa|watchdog' | head -70
echo '### WPA_LOG'
cat /data/applog/wpa.log 2>&1 | head -30
echo '### APPOLOG_FILES'
ls -la /data/applog/SoundPlayer.log /data/applog/SoundRecord.log /data/applog/wifimgr.log /data/applog/btmgr.log /data/applog/ueventmon.log /data/applog/input_subsytem_monitor.log /data/applog/ota.log 2>&1
echo '### SOUNDPLAYER_HEAD'
head -15 /data/applog/SoundPlayer.log 2>&1
echo '### SOUNDRECORD_HEAD'
head -15 /data/applog/SoundRecord.log 2>&1
echo '### WIFIMGR_TAIL'
tail -15 /data/applog/wifimgr.log 2>&1
echo '### BTMGR_TAIL'
tail -10 /data/applog/btmgr.log 2>&1
echo '### PS_RELATED_CMDLINES'
ps -eo pid,ppid,etime,args | grep -E 'guardian_run|ubusd|rkaiq|dbus-daemon|syslogd|klogd|wpa_supplicant|wifi-manager|miniapp|CaptureFrame|sysconfig-manager' | grep -v grep
echo '### END'