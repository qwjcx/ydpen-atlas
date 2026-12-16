#!/bin/sh
# L4-07 live scan: thread totals, thread counts of key processes, processes mapping IPC libs. Read-only.
echo "### NOW"
date
cat /proc/uptime
echo "### THREAD_COUNTS"
tp=0; tt=0
for d in /proc/[0-9]*; do
  [ -r "$d/status" ] || continue
  tp=$((tp+1))
  th=$(awk '/^Threads:/{print $2}' "$d/status" 2>/dev/null)
  [ -n "$th" ] && tt=$((tt+th))
  comm=$(cat "$d/comm" 2>/dev/null)
  exe=$(readlink "$d/exe" 2>/dev/null); base=${exe##*/}
  case "$comm $base" in
    *miniapp*|*SoundPlayer*|*SoundRecord*|*CaptureFrame*|*ubusd*|*dbus-daemon*|*wifi-manager*|*bt-manager*|*ota_mgr*|*sysconfig*|*guardian_run*)
      echo "T $th pid=${d#/proc/} comm=$comm exe=$exe" ;;
  esac
done
echo "PROCS=$tp THREADS=$tt"
echo "### MAPS_IPC"
for d in /proc/[0-9]*; do
  [ -r "$d/maps" ] || continue
  pid=${d#/proc/}
  comm=$(cat "$d/comm" 2>/dev/null)
  libs=$(grep -oE '/(usr|oem)[^ ]*(libev\.so\.4|libubus\.so|libubox\.so|libdbus-1\.so\.3|libydubus_sender\.so|libydubus_center\.so|libyddal_base_ipc\.so|libfalcon\.so|libblobmsg_json\.so)' "$d/maps" 2>/dev/null | sed 's#.*/##' | sort -u | tr '\n' ',')
  [ -n "$libs" ] && echo "PID $pid $comm : $libs"
done
echo "### END"
# end
