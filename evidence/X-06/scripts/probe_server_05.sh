#!/bin/sh
ROOT="${ROOTFS_X:-$(getent passwd ydpen 2>/dev/null | cut -d: -f6)/ydpen/data/rootfs_x}"
cd "$ROOT" || exit 1
echo "--- REF check_ota_version"
grep -rlF "check_ota_version" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF check_ota_space"
grep -rlF "check_ota_space" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF check_updata_result"
grep -rlF "check_updata_result" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF check_stop_input_deamon_times.sh"
grep -rlF "check_stop_input_deamon_times.sh" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF check_lost_found_dir.sh"
grep -rlF "check_lost_found_dir.sh" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF tar_syslog"
grep -rlF "tar_syslog" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF start_logging"
grep -rlF "start_logging" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF adbd_auth.sh"
grep -rlF "adbd_auth.sh" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF dropbear_service"
grep -rlF "dropbear_service" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF sshd_sevice"
grep -rlF "sshd_sevice" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF factory_reset"
grep -rlF "factory_reset" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF factory_clear"
grep -rlF "factory_clear" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF factory_and_clear"
grep -rlF "factory_and_clear" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF save_sys_cfg"
grep -rlF "save_sys_cfg" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF load_sys_cfg"
grep -rlF "load_sys_cfg" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF input-event-handle"
grep -rlF "input-event-handle" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF watchdog"
grep -rlF "watchdog" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF recovery_wifi_bt"
grep -rlF "recovery_wifi_bt" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF wifi_start.sh"
grep -rlF "wifi_start.sh" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF bt_init.sh"
grep -rlF "bt_init.sh" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF reconnect_saved_bt.sh"
grep -rlF "reconnect_saved_bt.sh" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF system_power_off"
grep -rlF "system_power_off" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF system_sleep_wakeup"
grep -rlF "system_sleep_wakeup" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF system_post_wakeup"
grep -rlF "system_post_wakeup" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF safe_powerdown"
grep -rlF "safe_powerdown" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF usbmount"
grep -rlF "usbmount" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF on_ac_power"
grep -rlF "on_ac_power" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF reset_input-event"
grep -rlF "reset_input-event" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo "--- REF check_user_space.sh"
grep -rlF "check_user_space.sh" etc usr/bin usr/sbin usr/lib usr/share 2>/dev/null | head -20
echo '=== OEM libs combined ==='
grep -rlE "check_ota_version|check_ota_space|check_updata_result|check_stop_input_deamon_times[.]sh|check_lost_found_dir[.]sh|tar_syslog|start_logging|adbd_auth[.]sh|dropbear_service|sshd_sevice|factory_reset|factory_clear|factory_and_clear|save_sys_cfg|load_sys_cfg|input-event-handle|watchdog|recovery_wifi_bt|wifi_start[.]sh|bt_init[.]sh|reconnect_saved_bt[.]sh|system_power_off|system_sleep_wakeup|system_post_wakeup|safe_powerdown|usbmount|on_ac_power|reset_input-event|check_user_space[.]sh" oem/YoudaoDictPen/output/libs oem/YoudaoDictPen/output/*.so oem/YoudaoDictPen/output/miniapp 2>/dev/null | head -40
