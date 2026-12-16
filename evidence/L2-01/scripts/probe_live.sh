#!/bin/sh
# L2-01 read-only probe: init system / init.d runtime state (no writes).
echo '### META'
date '+%Y-%m-%d %H:%M:%S %Z'
uptime | sed 's/^ *//'
echo '### PID1'
tr '\0' ' ' </proc/1/cmdline; echo
readlink /proc/1/exe
grep -E '^(Name|State|PPid|Uid|Gid|CapEff):' /proc/1/status
echo '### INITD_SHA256'
cd /etc/init.d && sha256sum .usb_config ninfod.sh rcK rcS S??* 2>&1
echo '### INITD_COUNT'
echo "total=$(ls -1A /etc/init.d | wc -l) S=$(ls -1 /etc/init.d/S??* | wc -l)"
echo '### DAEMONS'
ps -eo pid,ppid,user,args | grep -E 'syslogd|klogd|crond|input-event|dnsmasq|dhcpcd|ntpd|ninfod|/bin/login' | grep -v grep
echo '### FILES'
for f in /var/lib/random-seed /tmp/SecondaryStartupFlag /tmp/mountall.log /tmp/MiniappCreateFinishFlag /userdisk/corefile /userdata/rockchip-test /userdisk/skip_re /etc/init.d/.usb_config /etc/fstab_userdisk /etc/sysctl.conf /var/spool/cron/crontabs/root; do if [ -e "$f" ]; then ls -ld "$f"; else echo "MISSING $f"; fi; done
echo '### BYNAME'
ls -l /dev/block/by-name 2>&1 | head -20
echo '### CRON'
crontab -l 2>&1 | head -10
ls -la /var/spool/cron/crontabs 2>&1 | head -10
echo '### CRONTAB_FILE'
cat /var/spool/cron/crontabs/root 2>&1 | head -10
echo '### SYSCTL_DIRS'
for d in /etc/sysctl.d /usr/local/lib/sysctl.d /usr/lib/sysctl.d /lib/sysctl.d /etc/sysctl.conf; do if [ -e "$d" ]; then ls -ld "$d"; else echo "MISSING $d"; fi; done
echo '### INPUT_EVENT'
get_pcba_version 2>&1
ls -l /etc/input-event-daemon.conf /data/cfg/input-event-daemon.conf /etc/input-event-daemon_Orange.conf 2>&1
grep 'input-event' /proc/mounts 2>&1 | head -5
echo '### TOOLS'
for c in bash modetest single_drm hwclock devmem i2cget usleep sys_config amixer alsactl hal-audio get_pcba_version update_engine blkid freq_adj input-event-daemon input-event-handle; do if command -v $c >/dev/null 2>&1; then p=$(command -v $c); echo "FOUND $c -> $p"; else echo "MISSING $c"; fi; done
echo '### ROCKCHIP_TEST'
ls -la /userdata/rockchip-test 2>&1 | head -20
echo '### SKIP_RE'
ls -la /userdisk/skip_re 2>&1 | head -20
echo '### COREFILE'
ls -la /userdisk/corefile 2>&1 | head -20
echo '### MOUNTALL_LOG'
cat /tmp/mountall.log 2>&1 | head -30
echo '### NTP'
ps -eo pid,ppid,user,args | grep -E '[n]tpd' | head -10
ls -l /usr/bin/watch_ntpd.sh 2>&1
echo '### USB_CONFIG'
cat /etc/init.d/.usb_config
echo '### BRIDGE_FILES'
ls -l /bin/bash /bin/busybox /usr/bin/busybox /sbin/init 2>&1
echo '### LINKS'
ls -ld /data /data/cfg /data/applog /sbin /sbin/init /var /var/lib /var/lib/random-seed 2>&1
readlink -f /data
grep -E ' /data| /userdata| /tmp ' /proc/mounts
echo '### END'
