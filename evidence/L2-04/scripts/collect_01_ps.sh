#!/bin/sh
# collect_01_ps.sh — process identity, /proc status, fds, mapped files (read-only)
echo '### META'
uname -a
date
uptime
cat /proc/stat | grep -E '^(btime|processes)'
getconf CLK_TCK 2>/dev/null || echo 'CLK_TCK: getconf unavailable (assume 100)'
echo
echo '### PS_FULL'
ps -eo pid,ppid,user,pgid,stat,etime,args
echo
echo '### INIT_PID'
echo -n 'init exe: '; readlink /proc/1/exe; echo -n 'init cmdline: '; tr '\0' ' ' < /proc/1/cmdline; echo
echo
echo '### PROC_DETAIL'
for d in /proc/[0-9]*; do
  p=${d#/proc/}
  cmd=$(tr '\0' ' ' < $d/cmdline 2>/dev/null)
  case "$cmd" in
    *guardian_run*|*ubusd*|*runDictPen*|*runSysconfigMgr*|*runSoundPlayer*|*runSoundRecord*|*runCapFrame*|*runWpas*|*runWifiMgr*|*run_uevent_monitor*|*run_input_event_monitor*|*runBluez*|*runBlueAlsa*|*runBtMgr*|*runOtaMgr*|*sysconfig-manager*|*/SoundPlayer*|*SoundRecord*|*CaptureFrame*|*rkaiq_3A_server*|*dbus-daemon*|*wpa_supplicant*|*wifi-manager*|*/miniapp*|*syslogd*|*klogd*|*dhcpcd*|*dnsmasq*|*watch_ntpd*|*crond*|*input-event-daemon*|*hciattach*|*bluetoothd*|*bt-manager*|*bluealsa*|*ota_mgr*|*ueventmon*|*input_subsytem_monitor*)
      echo "--- PID $p"
      echo "cmdline: $cmd"
      grep -E '^(Name|State|PPid|Uid|Gid|Groups|CapInh|CapPrm|CapEff|CapBnd|CapAmb|NoNewPrivs|Seccomp|Threads):' $d/status 2>/dev/null
      awk '{print "starttime_ticks=" $22 " vsize_bytes=" $23 " rss_pages=" $24 " comm=" $2}' $d/stat 2>/dev/null
      echo -n 'exe='; readlink $d/exe 2>/dev/null
      echo -n 'cwd='; readlink $d/cwd 2>/dev/null
      echo -n 'root='; readlink $d/root 2>/dev/null
      echo 'fds:'
      for f in $d/fd/*; do [ -e "$f" ] || continue; echo "  $(basename $f) -> $(readlink $f 2>/dev/null)"; done
      echo 'mapped_files:'
      awk '$6 ~ /^\// {print $6}' $d/maps 2>/dev/null | sort -u
      ;;
  esac
done
echo '### END'