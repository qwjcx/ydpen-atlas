#!/bin/sh
# L2-06 static collection from an unpacked rootfs tree (erofs rootfs_x, system_a.img, SNAP-2026-12-15).
# Read-only. Usage: sh collect_static_server.sh <rootfs_dir>
R="$1"
[ -d "$R" ] || { echo "rootfs dir required" >&2; exit 2; }
cd "$R" || exit 2
echo "# L2-06 static rootfs_x (from system_a.img erofs; SNAP-2026-12-15)"
echo "== etc/passwd =="
cat etc/passwd
echo "== etc/group =="
cat etc/group
echo "== etc/shadow (masked: no hashes) =="
awk -F: '{pw=$2; t=(pw==""?"EMPTY":(pw ~ /^[*!]+$/?"LOCKED":"HASH("length(pw)" chars)")); printf "%s:<%s>:%s:%s:%s:%s:%s:%s:%s\n",$1,t,$3,$4,$5,$6,$7,$8,$9}' etc/shadow
echo "== etc/gshadow (masked) =="
awk -F: '{pw=$2; t=(pw==""?"EMPTY":(pw ~ /^[*!]+$/?"LOCKED":"HASH")); printf "%s:<%s>:%s:%s:%s\n",$1,t,$3,$4,$5}' etc/gshadow 2>/dev/null
for f in etc/shells etc/nsswitch.conf etc/securetty etc/login.defs etc/inittab etc/busybox.conf etc/sudoers; do
  echo "== $f =="
  if [ -e "$f" ]; then stat -c '%a %u %g %s %F %n' "$f"; head -60 "$f"; else echo "(absent)"; fi
done
echo "== key paths stat (mode uid gid size type name) =="
for p in etc etc/passwd etc/group etc/shadow etc/gshadow etc/init.d etc/init.d/rcS etc/init.d/S01systeminit etc/init.d/S50launcher etc/init.d/S22syslogd etc/init.d/S41dhcpcd etc/init.d/S80dnsmasq etc/init.d/S99crond etc/profile etc/dbus-1 etc/dbus-1/system.conf usr usr/bin usr/bin/busybox usr/bin/su usr/bin/passwd usr/bin/login usr/bin/setpriv usr/bin/sudo usr/bin/guardian_run usr/sbin usr/sbin/ubusd usr/bin/miniapp usr/bin/dbus-daemon usr/sbin/sshd usr/bin/ssh root home tmp var var/run dev userdisk userdata oem data; do
  [ -e "$p" ] && stat -c '%a %u %g %s %F %n' "$p"
done
echo "== root dir listing =="
ls -la root 2>&1 | awk '{print}' | head -60
echo "== home dir listing =="
ls -ld home 2>&1; ls -la home 2>&1 | head -40
echo "== SUID files (mode & 04000) =="
find . -xdev -type f -perm -4000 -exec stat -c '%a %u %g %s %n' {} \; 2>/dev/null
echo "== SGID files (mode & 02000, not SUID) =="
find . -xdev -type f -perm -2000 ! -perm -4000 -exec stat -c '%a %u %g %s %n' {} \; 2>/dev/null
echo "== world-writable files (mode & 0002) =="
find . -xdev -type f -perm -0002 -exec stat -c '%a %u %g %s %n' {} \; 2>/dev/null
echo "== world-writable dirs (mode & 0002) =="
find . -xdev -type d -perm -0002 -exec stat -c '%a %u %g %s %n' {} \; 2>/dev/null | head -60
echo "== socket/fifo nodes in rootfs image =="
find . -xdev \( -type s -o -type p \) -exec stat -c '%a %u %g %F %n' {} \; 2>/dev/null | head -40
echo "== busybox / su / passwd / login / setpriv links =="
ls -l usr/bin/busybox usr/bin/su usr/bin/passwd usr/bin/login usr/bin/setpriv usr/bin/sudo usr/bin/chpasswd usr/bin/sulogin usr/bin/vlock usr/bin/setlogcons 2>&1
echo "== symlink counts =="
printf 'all_symlinks=%s\n' "$(find . -xdev -type l | wc -l)"
printf 'busybox_target_symlinks=%s\n' "$(find . -xdev -type l -lname '*busybox*' | wc -l)"
echo "== etc/dbus-1/system.conf =="
cat etc/dbus-1/system.conf 2>/dev/null
echo "== etc/dbus-1 tree =="
ls -la etc/dbus-1 etc/dbus-1/system.d 2>&1 | head -40
echo "== usr/bin/runDbus =="
cat usr/bin/runDbus 2>/dev/null
echo "== usr/bin/run* modes =="
ls -l usr/bin/run* 2>&1 | head -40
echo "== init.d references to privilege/applet names =="
grep -rnE '(chmod|chown|setuid|setpriv|/bin/su|busybox|sudo)' etc/init.d/ 2>/dev/null | head -80
echo "== dbus/dhcpcd/account references in init scripts and run* =="
grep -rnE '(dbus|dhcpcd|nobody|nfsnobody|1000|1001)' etc/init.d/ etc/dbus-1/ usr/bin/run* 2>/dev/null | head -80
echo "== busybox.fragment =="
cat busybox.fragment 2>/dev/null
