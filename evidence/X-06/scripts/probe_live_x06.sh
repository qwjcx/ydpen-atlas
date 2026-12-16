#!/bin/sh
# X-06 read-only live probe (no writes, no service changes)
echo '### META'
date '+%Y-%m-%d %H:%M:%S %Z'; uptime | sed 's/^ *//'
echo '### PCBA'
get_pcba_version 2>/dev/null
echo '### MDEV'
ls -l /etc/mdev.conf 2>&1; cat /etc/mdev.conf 2>&1
echo '### DEV_PERMS'
ls -l /dev/input/event* 2>&1 | head -12
ls -l /dev/bes2600 2>&1
ls -ld /dev /tmp /var/spool/cron /var/spool/cron/crontabs 2>&1
echo '### HOTPLUG'
cat /proc/sys/kernel/hotplug 2>&1
echo '### PROCESSES'
ps | grep -E 'crond|watch_ntpd|input-event|udevd|atd|ntpd|mdev|logrotate' | grep -v grep
echo '### CRONTAB'
crontab -l 2>&1 | head -5
echo '### WATCHDOG'
cat /sys/class/watchdog/watchdog0/state /sys/class/watchdog/watchdog0/timeout /sys/class/watchdog/watchdog0/nowayout 2>&1
echo '### WATCHDOG_SYSFS_MISC'
ls -l /sys/class/misc/watchdog/ 2>&1 | head -10
echo '### OTA_SHM'
ls -l /data/cfg/ota_shm_data 2>&1
echo '### PROFILES'
ls -1 /etc/profile.d 2>&1
echo '### S99_LIST'
ls -1 /etc/init.d/S99* 2>&1
echo '### TMP_FLAGS'
ls -l /tmp/.usb_config /tmp/UpdateInfo /tmp/mp3playing /tmp/crontab_file /tmp/stop_input_event_daemon 2>&1
echo '### DONE'
