#!/bin/sh
# L2-03：受管业务子进程 status / starttime（只读；不取 environ，避免 SN 等敏感值）
for p in $(ps -eo pid,args | grep -E 'miniapp|sysconfig-manager|SoundPlayer|SoundRecord|CaptureFrame|wpa_supplicant|wifi-manager|ueventmon|input_subsytem_monitor|bluetoothd|hciattach|bluealsa|bt-manager|ota_mgr' | grep -v grep | awk '{print $1}'); do
  echo "===== pid=$p"
  echo '-- cmdline'; tr '\0' ' ' < /proc/$p/cmdline | sed -E 's/MEB0[A-Za-z0-9_-]+/MEB0.../g'; echo
  echo '-- exe'; readlink /proc/$p/exe
  echo '-- status'; grep -E '^(Name|Uid|Gid|CapEff)' /proc/$p/status
  echo '-- starttime_ticks'; awk '{print $22}' /proc/$p/stat
done
echo '(end)'