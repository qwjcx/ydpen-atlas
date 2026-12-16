#!/bin/sh
ROOT="${ROOTFS_X:-$(getent passwd ydpen 2>/dev/null | cut -d: -f6)/ydpen/data/rootfs_x}"
cd "$ROOT" || exit 1
echo '=== TOP ==='
ls -la | head -40
echo '=== mdev.conf stat ==='
ls -la etc/mdev.conf; cat etc/mdev.conf
echo '=== udev rules ==='
ls -la etc/udev/rules.d usr/lib/udev/rules.d 2>/dev/null
for f in etc/udev/rules.d/* usr/lib/udev/rules.d/*; do [ -f "$f" ] && { echo "--- $f"; cat "$f"; }; done
echo '=== usbmount ==='
ls -la etc/usbmount 2>/dev/null; for f in etc/usbmount/*; do [ -f "$f" ] && { echo "--- $f"; cat "$f"; }; done
echo '=== network dir ==='
find etc/network etc/ifup.d etc/network.d etc/ppp 2>/dev/null | head -60
for f in etc/network/*; do [ -f "$f" ] && { echo "--- $f"; cat "$f"; }; done
echo '=== profile.d ==='
for f in etc/profile.d/*; do echo "--- $f"; cat "$f"; done
echo '=== syslog.conf ==='
cat etc/syslog.conf 2>/dev/null
echo '=== cron/at/watchdog/logrotate files ==='
ls -la etc/cron* etc/at* var/spool/cron 2>/dev/null
find . -maxdepth 5 \( -iname '*cron*' -o -iname '*logrotate*' -o -iname '*watchdog*' -o -iname 'atd' -o -iname 'at' -o -iname '*syslog*' \) 2>/dev/null | grep -v '^./proc' | head -80
echo '=== busybox applets grep ==='
busybox --list 2>/dev/null | grep -E '^(at|atd|cron|crontab|crond|watchdog|logrotate|ntpd|hwclock|syslogd)$'
echo '=== /etc listing tail ==='
ls etc | tail -80
