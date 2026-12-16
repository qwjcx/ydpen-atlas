#!/bin/sh
# L2-06 live read-only runtime collection v2 (uid/caps/process tree/socket perms/environ names/home modes).
# Run as root over SSH; read-only: no device writes, no signals, no restarts.
echo "# L2-06 live read-only runtime collection (v2)"
echo "== time =="
date '+%Y-%m-%d %H:%M:%S %Z'
echo "uptime_s=$(cut -d. -f1 /proc/uptime)"
echo "boot_id=$(cat /proc/sys/kernel/random/boot_id 2>/dev/null)"
echo "kernel=$(uname -r)"
echo "== id =="
id
echo "== /etc/passwd =="
cat /etc/passwd
echo "== /etc/group =="
cat /etc/group
echo "== /etc/shadow (masked: no hash material) =="
awk -F: '{pw=$2; if(pw=="") t="EMPTY"; else if(pw ~ /^[*!]+$/) t="LOCKED"; else if(pw ~ /^\$5\$/) t="HASH_SHA256CRYPT_58chars"; else if(pw ~ /^\$/) t="HASH_OTHER("length(pw)"chars)"; else t="OTHER"; printf "%s:<%s>:%s:%s:%s:%s:%s:%s:%s\n",$1,t,$3,$4,$5,$6,$7,$8,$9}' /etc/shadow 2>/dev/null
echo "== key paths stat (mode uid gid A size type name) =="
for p in / /etc /etc/passwd /etc/group /etc/shadow /etc/init.d /etc/init.d/rcS /etc/profile /etc/dbus-1 /usr/share/dbus-1/system.conf /usr/bin /usr/bin/busybox /bin/busybox /usr/bin/su /usr/bin/passwd /usr/bin/login /usr/bin/setpriv /usr/bin/mount /usr/bin/umount /usr/bin/ping /root /home /tmp /var /run /dev /dev/log /var/run/ubus /var/run/ubus/ubus.sock /var/run/dbus /var/run/dbus/system_bus_socket /run/dbus/system_bus_socket /var/run/miniapp-dbg.socket /run/miniapp-dbg.socket /var/run/dhcpcd /run/dhcpcd/sock /run/dhcpcd/unpriv.sock /run/wpa_supplicant /run/wpa_supplicant/wlan0 /run/sdp /userdisk /userdata /oem /data; do
  if [ -e "$p" ]; then stat -c '%a %u %g %A %s %F %n' "$p" 2>/dev/null || ls -ld "$p"; else echo "ABSENT $p"; fi
done
echo "== mounts (selected) =="
mount | grep -E ' on / | on /tmp | on /dev | on /userdisk | on /userdata | on /oem | on /etc | on /root ' | head -20
echo "== busybox mode and applets =="
ls -l /usr/bin/busybox /usr/bin/su /usr/bin/passwd /usr/bin/login /usr/bin/setpriv /usr/bin/vlock 2>&1
busybox 2>&1 | head -1
busybox --list 2>/dev/null | grep -E '^(su|setpriv|login|passwd|chpasswd|sudo|sulogin|vlock|mdev|httpd|telnetd|crond)$' | tr '\n' ' '; echo
echo "== SUID/SGID on root fs (find / -xdev) =="
timeout 25 find / -xdev \( -perm -4000 -o -perm -2000 \) -exec stat -c '%a %u %g %A %n' {} \; 2>/dev/null | head -60
echo "== SUID/SGID on rw mounts (/userdisk /userdata /oem /run), head =="
timeout 15 find /userdisk /userdata /oem /run -xdev \( -perm -4000 -o -perm -2000 \) -exec stat -c '%a %u %g %A %n' {} \; 2>/dev/null | head -30
echo "== world-writable files/dirs on root fs (excluding symlinks) =="
timeout 25 find / -xdev ! -type l -perm -0002 -exec stat -c '%a %u %g %A %F %n' {} \; 2>/dev/null | head -40
echo "== process table ps -eo pid,ppid,user,args =="
ps -eo pid,ppid,user,args 2>/dev/null | head -80
echo "== per-process credential summary from /proc =="
printf 'pid\tppid\tuid\tgid\tcapeff\tcapbnd\tnnp\tcomm\n'
for d in /proc/[0-9]*; do
  s="$d/status"; [ -r "$s" ] || continue
  pid=$(basename "$d")
  awk -v pid="$pid" '
    /^Name:/{name=$2}
    /^PPid:/{ppid=$2}
    /^Uid:/{uid=$2":"$3":"$4":"$5}
    /^Gid:/{gid=$2":"$3":"$4":"$5}
    /^CapEff:/{eff=$2}
    /^CapBnd:/{bnd=$2}
    /^NoNewPrivs:/{nnp=$2}
    END{printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n", pid, ppid, uid, gid, eff, bnd, nnp, name}
  ' "$s" 2>/dev/null
done
echo "== CapEff/CapBnd/NoNewPrivs value counts =="
grep -h -E '^(CapEff|CapBnd|CapPrm|CapInh|CapAmb|NoNewPrivs):' /proc/[0-9]*/status 2>/dev/null | sort | uniq -c | sort -rn | head -25
echo "== non-kernel processes: pid ppid uid capeff argv =="
for d in /proc/[0-9]*; do
  [ -r "$d/cmdline" ] || continue
  cmd=$(tr '\000' ' ' < "$d/cmdline" 2>/dev/null)
  case "$cmd" in "") continue;; esac
  pid=$(basename "$d")
  ppid=$(awk '/^PPid:/{print $2}' "$d/status" 2>/dev/null)
  uid=$(awk '/^Uid:/{print $2}' "$d/status" 2>/dev/null)
  eff=$(awk '/^CapEff:/{print $2}' "$d/status" 2>/dev/null)
  echo "$pid $ppid $uid $eff $cmd"
done
echo "== /proc/<pid>/environ observations (names only + safe USER/HOME/PATH/PWD/SHELL values) =="
stat -c 'mode=%a uid=%u gid=%g %A %n' /proc/1/environ 2>/dev/null
for d in /proc/[0-9]*; do
  cmd=$(tr '\000' ' ' < "$d/cmdline" 2>/dev/null)
  hit=0
  case "$cmd" in
    *"/usr/sbin/ubusd"*|*"/usr/bin/miniapp"*|*"sysconfig-manager"*|*"dbus-daemon"*|*"wpa_supplicant"*|*"ssh-keysign"*|*"/usr/sbin/sshd -f"*|*"crond"*|*"syslogd"*|*"klogd"*|*"guardian_run ubusd"*|*"guardian_run /usr/bin/runDictPen"*) hit=1;;
  esac
  [ "$hit" = 1 ] || continue
  pid=$(basename "$d")
  [ -r "$d/environ" ] || { echo "PID $pid READ_DENIED"; continue; }
  names=$(tr '\000' '\n' < "$d/environ" 2>/dev/null | sed 's/=.*//' | sort -u | tr '\n' ',')
  nvars=$(printf '%s' "$names" | tr ',' '\n' | grep -c .)
  safe=$(tr '\000' '\n' < "$d/environ" 2>/dev/null | grep -E '^(PATH|HOME|USER|PWD|SHELL|LOGNAME)=' | tr '\n' ' ')
  st=$(stat -c '%a %u %g' "$d/environ" 2>/dev/null)
  echo "PID $pid environ_mode=[$st] n_vars=$nvars"
  echo "    names=$names"
  echo "    safe_values=$safe"
  echo "    cmd=$(echo "$cmd" | cut -c1-90)"
done
echo "== /proc/net/unix (all) =="
cat /proc/net/unix
echo "== socket inode -> owning pid/comm (from /proc/<pid>/fd) =="
ls -l /proc/[0-9]*/fd/* 2>/dev/null | grep 'socket:' | sed -n 's#.*/proc/\([0-9]*\)/fd/[0-9]* -> socket:\[\([0-9]*\)\]#\2 \1#p' | sort -u | while read ino pid; do echo "$ino $pid $(cat /proc/$pid/comm 2>/dev/null)"; done | head -150
echo "== dbus config directives =="
grep -nE '<user>|<pidfile>|<listen>|<auth>|<allow_anonymous' /usr/share/dbus-1/system.conf 2>/dev/null | head -20
echo "== root/home listing =="
ls -ld /root /home 2>&1
ls -la /root 2>&1 | head -30
ls -la /home 2>&1 | head -30
echo "== socket dirs listing =="
ls -la /dev/log 2>&1
ls -la /run /run/dbus /run/ubus /run/dhcpcd /run/wpa_supplicant 2>&1 | head -70
echo "# END"
