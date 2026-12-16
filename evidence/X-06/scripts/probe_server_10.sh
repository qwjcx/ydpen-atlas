#!/bin/sh
ROOT="${ROOTFS_X:-$(getent passwd ydpen 2>/dev/null | cut -d: -f6)/ydpen/data/rootfs_x}"
cd "$ROOT" || exit 1
echo '=== active command lines in input-event confs (non-comment) ==='
grep -nE 'factory|reboot|poweroff|system_|freq_adj|len_onoff|hal-screen|ifconfig|runGsor|runLcd' etc/input-event-daemon_*.conf | grep -v ':#' | head -80
echo '=== per-file counts factory_reset ==='
grep -l 'factory_reset' etc/input-event-daemon_*.conf | wc -l; grep -c 'factory_reset' etc/input-event-daemon_Orange.conf etc/input-event-daemon.conf
echo '=== all active lines default conf ==='
grep -vE '^#|^$' etc/input-event-daemon_Orange.conf
