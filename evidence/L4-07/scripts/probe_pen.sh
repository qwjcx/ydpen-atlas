#!/bin/sh
# L4-07 read-only live probe (IPC / threads / signals). No writes on device.
echo "### META"
date
cat /proc/uptime
uname -srm
cat /proc/sys/kernel/random/boot_id 2>/dev/null
echo "### LIB_HASHES"
for f in /usr/lib/libubus.so /usr/lib/libubox.so /usr/lib/libblobmsg_json.so /usr/lib/libydubus_sender.so /usr/lib/libydubus_center.so /usr/lib/libev.so.4.0.0 /usr/lib/libdbus-1.so.3.19.4 /usr/lib/libfalcon.so /usr/bin/dbus-daemon /usr/sbin/ubusd /usr/bin/miniapp /usr/bin/miniapp_cli /usr/bin/CaptureFrame /usr/bin/guardian_run /oem/YoudaoDictPen/output/SoundPlayer /oem/YoudaoDictPen/output/SoundRecord /oem/YoudaoDictPen/output/libs/libyddal_base_ipc.so; do
  sha256sum "$f" 2>/dev/null
done
echo "### KEY_PROCESSES"
NAMES=" miniapp SoundPlayer SoundRecord CaptureFrame guardian_run ubusd dbus-daemon sysconfig-manage wifi-manager bt-manager ota_mgr "
for d in /proc/[0-9]*; do
  pid=${d#/proc/}
  comm=$(cat "$d/comm" 2>/dev/null) || continue
  exe=$(readlink "$d/exe" 2>/dev/null)
  base=${exe##*/}
  case "$NAMES" in
    *" $comm "*|*" $base "*) ;;
    *) continue ;;
  esac
  echo "--- PID $pid comm=$comm exe=$exe"
  grep -E '^(Name|State|Tgid|Pid|PPid|Threads|SigQ|SigPnd|ShdPnd|SigBlk|SigIgn|SigCgt|Uid|Gid|VmRSS|CapEff):' "$d/status" 2>/dev/null
  case "$comm" in
    sysconfig-manage) echo "cmdline: <omitted>" ;;
    *) cmd=$(tr '\0' ' ' < "$d/cmdline" 2>/dev/null); case "$cmd" in *MEB*) cmd="<redacted>" ;; esac; echo "cmdline: $cmd" ;;
  esac
  echo "threads:"
  for t in "$d"/task/*; do
    tid=${t##*/}
    tcomm=$(cat "$t/comm" 2>/dev/null)
    tstat=$(awk '{print $3}' "$t/stat" 2>/dev/null)
    twchan=$(cat "$t/wchan" 2>/dev/null)
    echo "  tid=$tid comm=$tcomm state=$tstat wchan=$twchan"
  done
  echo "maps_ipc:"
  grep -E 'libev\.so|libubus|libubox|libdbus|libydubus|libyddal_base_ipc|libfalcon|libevent' "$d/maps" 2>/dev/null | awk '{print $6}' | sort | uniq -c
  echo "fds_ipc:"
  for f in "$d"/fd/*; do
    l=$(readlink "$f" 2>/dev/null) || continue
    case "$l" in
      socket:*|/dev/shm/*|/dev/log|/var/run/*|/run/*|anon_inode:eventpoll|anon_inode:eventfd|anon_inode:timerfd|anon_inode:[eventpoll]|anon_inode:[eventfd]|anon_inode:[timerfd]) echo "  fd=${f##*/} -> $l" ;;
    esac
  done
done
echo "### PROC_NET_UNIX_NAMED"
grep -E ' /' /proc/net/unix | awk '{print "type="$5" st="$6" inode="$7" path="$8}' | sort | uniq -c
echo "### PROC_NET_UNIX_COUNTS"
awk 'NR>1{t[$5"/"$6]++} END{for(k in t) print k, t[k]}' /proc/net/unix
echo "### SOCKET_FILES"
ls -la /run/ubus /run/dbus /run/miniapp-dbg.socket /run/sdp /tmp/UNIX.domain0 /tmp/UNIX.domain1 /dev/log 2>/dev/null
echo "### SOCKET_OWNERS"
for d in /proc/[0-9]*; do
  pid=${d#/proc/}
  comm=$(cat "$d/comm" 2>/dev/null) || continue
  for f in "$d"/fd/*; do
    l=$(readlink "$f" 2>/dev/null) || continue
    case "$l" in
      socket:*) ino=${l#socket:[}; ino=${ino%]}; p=$(awk -v i="$ino" '$7==i && $8!="" {print $8}' /proc/net/unix | head -1); [ -n "$p" ] && echo "PID $pid $comm inode=$ino $p" ;;
    esac
  done
done
echo "### SHM_DEV"
ls -la /dev/shm 2>/dev/null
echo "### SHM_USERDATA"
ls -la /userdata/shm 2>/dev/null || echo "no /userdata/shm"
echo "### SYSVIPC_SHM"
cat /proc/sysvipc/shm 2>/dev/null | head -40
echo "### SYSVIPC_SEM"
cat /proc/sysvipc/sem 2>/dev/null | head -40
echo "### UBUS_LIST"
ubus list 2>&1 | head -80
echo "### UBUS_LIST_V"
ubus list -v 2>&1 | head -160
echo "### END"
# end
