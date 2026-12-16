#!/bin/sh
# L2-03 run* 服务：运行态 ps 快照（只读，经 ssh stdin 送入笔侧 sh -s 执行）
echo '===== /proc/stat btime + /proc/uptime'
grep '^btime' /proc/stat
cat /proc/uptime
echo '===== ps guardian_run / run*  (pid,ppid,user,pgid,etime,stat,args)'
ps -eo pid,ppid,user,pgid,etime,stat,args | grep -E 'guardian_run|/usr/bin/run' | grep -v grep
echo '===== ps 受管业务子进程'
ps -eo pid,ppid,user,etime,stat,args | grep -E 'miniapp|sysconfig-manager|SoundPlayer|SoundRecord|CaptureFrame|wpa_supplicant|wifi-manager|ueventmon|input_subsytem_monitor|bluetoothd|hciattach|bluealsa|bt-manager|ota_mgr' | grep -v grep | sed -E 's/MEB0[A-Za-z0-9_-]+/MEB0.../g'
echo '===== ps 中 runGsorChger / runLcdEsd（期望为空：非常驻）'
ps -eo pid,ppid,user,etime,args | grep -E 'runGsorChger|runLcdEsd' | grep -v grep
echo '(end)'