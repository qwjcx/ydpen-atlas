#!/bin/sh
ROOT="${ROOTFS_X:-$(getent passwd ydpen 2>/dev/null | cut -d: -f6)/ydpen/data/rootfs_x}"
cd "$ROOT" || exit 1
echo '=== libydhal_devices watchdog ctx ==='
strings -a usr/lib/libydhal_devices.so | grep -n -B3 -A3 -iE "watchdog" | head -60
echo '=== dynsym watchdog ==='
readelf -Ws usr/lib/libydhal_devices.so 2>/dev/null | grep -i watchdog | head -20
echo '=== who references feed_watchdog grep binary ==='
grep -rlF "feed_watchdog" usr/lib oem/YoudaoDictPen/output/libs usr/bin usr/sbin 2>/dev/null | head -20
echo '=== adapter_core check_ota_space ctx ==='
strings -a oem/YoudaoDictPen/output/libs/libyddal_adapter_core.so | grep -n -B2 -A2 "check_ota_space" | head -40
echo '=== init.d S01 mdev/watchdog lines ==='
sed -n '612,625p' etc/init.d/S01systeminit
echo '=== hashes of key files ==='
for f in etc/mdev.conf etc/syslog.conf etc/profile.d/bootenv.sh etc/profile.d/adbd_tcp_port.sh etc/profile.d/adbd_shell.sh etc/init.d/S99-auto-reboot etc/init.d/S99_run_test_scripts etc/init.d/S99collect_panic etc/init.d/S99crond usr/bin/watch_ntpd.sh usr/bin/check_user_space.sh usr/bin/check_ota_version usr/bin/check_ota_space usr/bin/check_updata_result usr/bin/input-event-handle usr/bin/freq_adj usr/bin/en_swap.sh usr/bin/system_power_off usr/bin/safe_powerdown usr/bin/system_sleep_wakeup usr/bin/system_post_wakeup usr/bin/factory_reset usr/bin/factory_clear usr/bin/factory_and_clear usr/bin/save_sys_cfg usr/bin/load_sys_cfg usr/bin/usbdevice_action.sh usr/bin/input_rule.sh usr/bin/recovery_wifi_bt usr/bin/bes_recovery usr/bin/bt_init.sh usr/bin/wifi_start.sh usr/bin/S98usbdevice usr/bin/S40network usr/bin/S10udev usr/bin/usbconfig usr/bin/usbenable usr/bin/input-event-handle usr/bin/len_onoff.sh usr/bin/reset_input-event usr/bin/tar_syslog usr/bin/start_logging usr/bin/check_stop_input_deamon_times.sh usr/bin/check_lost_found_dir.sh usr/bin/remount_diskpart usr/bin/on_ac_power usr/bin/adbd_auth.sh usr/bin/dropbear_service usr/bin/sshd_sevice; do sha256sum $f 2>/dev/null; done
