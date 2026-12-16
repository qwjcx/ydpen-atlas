#!/bin/sh
ROOT="${ROOTFS_X:-$(getent passwd ydpen 2>/dev/null | cut -d: -f6)/ydpen/data/rootfs_x}"
cd "$ROOT" || exit 1
echo '=== system_sleep_wakeup tail ==='; nl -ba usr/bin/system_sleep_wakeup | sed -n '1,60p;690,719p'
echo '=== system_post_wakeup head/tail ==='; nl -ba usr/bin/system_post_wakeup | sed -n '1,16p;290,315p;470,486p'
echo '=== rm_free.sh ==='; cat usr/bin/rm_free.sh
echo '=== sys_config type ==='; ls -l usr/bin/sys_config usr/bin/sys_config.sh 2>/dev/null; file usr/bin/sys_config 2>/dev/null; head -c 60 usr/bin/sys_config 2>/dev/null | od -c | head -3
echo '=== /etc/profile head ==='; sed -n '1,30p' etc/profile
echo '=== udev.conf ==='; cat etc/udev/udev.conf
