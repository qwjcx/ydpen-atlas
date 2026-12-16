#!/bin/sh
ROOT="${ROOTFS_X:-$(getent passwd ydpen 2>/dev/null | cut -d: -f6)/ydpen/data/rootfs_x}"
cd "$ROOT" || exit 1
echo '=== mode usage in system_sleep_wakeup ==='; grep -n 'mode' usr/bin/system_sleep_wakeup | head -40
echo '=== system_sleep_wakeup suspend branch context ==='; nl -ba usr/bin/system_sleep_wakeup | sed -n '195,270p'
echo '=== check_miniapp_downloading_status/check_call_status/check_device_provisioned usage ==='; grep -n 'DEVICE_PROVISIONED\|system_post_wakeup\|wake_up_source\|sleep 60\|system_sleep_wakeup resume' usr/bin/system_sleep_wakeup | head -30
