#!/bin/sh
ROOT="${ROOTFS_X:-$(getent passwd ydpen 2>/dev/null | cut -d: -f6)/ydpen/data/rootfs_x}"
cd "$ROOT" || exit 1
echo '=== miniapp dirs ==='; ls etc/miniapp 2>/dev/null | head; find oem/YoudaoDictPen/output -maxdepth 2 -type d 2>/dev/null | head -40
echo '=== text grep in oem output & etc/miniapp ==='
grep -rIlE "chk_ver|ota_checkVersion|check_ota_version|check_ota_space|check_updata_result|check_stop_input_deamon|check_lost_found_dir|tar_syslog|start_logging|adbd_auth|reconnect_saved_bt|wifi_start\.sh" oem/YoudaoDictPen/output etc/miniapp etc/mini* usr/share 2>/dev/null | head -50
echo '=== adapter_core strings around check_ota ==='
strings -a oem/YoudaoDictPen/output/libs/libyddal_adapter_core.so 2>/dev/null | grep -nE "ota|check_user|factory|input-event|save_sys_cfg|load_sys_cfg|reboot|poweroff|sleep" | head -80
echo '=== libydhal_devices watchdog/input strings ==='
strings -a usr/lib/libydhal_devices.so 2>/dev/null | grep -niE "watchdog|input-event|system_power_off|system_sleep|system_post|factory|safe_powerdown|reboot" | head -60
echo '=== refs to watchdog in init.d ==='
grep -rn 'watchdog' etc/init.d | head -20
echo '=== refs to pm-suspend / pm-utils / sleep.d ==='
grep -rnE "pm-suspend|pm-utils|sleep\.d|pm_action|pm-action" etc usr/bin usr/sbin usr/lib/pm-utils/bin 2>/dev/null | head -30
