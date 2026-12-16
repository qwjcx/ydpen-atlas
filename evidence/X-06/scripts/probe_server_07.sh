#!/bin/sh
ROOT="${ROOTFS_X:-$(getent passwd ydpen 2>/dev/null | cut -d: -f6)/ydpen/data/rootfs_x}"
cd "$ROOT" || exit 1
for f in usr/bin/system_sleep_wakeup usr/bin/system_post_wakeup usr/bin/S98usbdevice; do echo "===== STRUCT: $f ====="; wc -l "$f"; grep -nE '^[a-zA-Z_][a-zA-Z0-9_]*\(\)|^case |^[[:space:]]*(start|stop|restart|resume|init)\)|power/state|wakealarm|poweroff|reboot|pm-|pm_|suspend|resume|rtc|ifconfig|bt_init|ota|mp3|battery|fit|action=' "$f" | head -140; done
echo '===== S98usbdevice FULL ====='; cat usr/bin/S98usbdevice
echo '===== watchdog lines ====='; grep -n watchdog etc/init.d/S01systeminit etc/init.d/S21mountall.sh etc/init.d/S50launcher usr/bin/*.sh usr/bin/system_sleep_wakeup usr/bin/system_post_wakeup 2>/dev/null | head -40
echo '===== live-ish config files ====='; ls -l etc/watchdog.conf var/spool 2>/dev/null; ls -la usr/lib/pm-utils/sleep.d etc/pm/sleep.d etc/pm/power.d 2>/dev/null
echo '===== FILE: usr/bin/len_onoff.sh ====='; cat "usr/bin/len_onoff.sh" 2>/dev/null
echo '===== FILE: usr/bin/screen_onoff ====='; cat "usr/bin/screen_onoff" 2>/dev/null
echo '===== FILE: usr/bin/auto_aging_test.sh ====='; cat "usr/bin/auto_aging_test.sh" 2>/dev/null
echo '===== FILE: usr/bin/reboot_test.sh ====='; cat "usr/bin/reboot_test.sh" 2>/dev/null
echo '===== FILE: usr/bin/stressapptest_test.sh ====='; cat "usr/bin/stressapptest_test.sh" 2>/dev/null
echo '===== FILE: usr/bin/kill_test.sh ====='; cat "usr/bin/kill_test.sh" 2>/dev/null
echo '===== FILE: usr/bin/wakeuptest.sh ====='; cat "usr/bin/wakeuptest.sh" 2>/dev/null
