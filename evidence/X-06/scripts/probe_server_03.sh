#!/bin/sh
ROOT="${ROOTFS_X:-$(getent passwd ydpen 2>/dev/null | cut -d: -f6)/ydpen/data/rootfs_x}"
cd "$ROOT" || exit 1
echo '===== FILE: etc/init.d/S99-auto-reboot ====='
ls -l "etc/init.d/S99-auto-reboot" 2>/dev/null; cat "etc/init.d/S99-auto-reboot" 2>/dev/null
echo '===== FILE: etc/init.d/S99_run_test_scripts ====='
ls -l "etc/init.d/S99_run_test_scripts" 2>/dev/null; cat "etc/init.d/S99_run_test_scripts" 2>/dev/null
echo '===== FILE: etc/init.d/S99collect_panic ====='
ls -l "etc/init.d/S99collect_panic" 2>/dev/null; cat "etc/init.d/S99collect_panic" 2>/dev/null
echo '===== FILE: etc/init.d/S99crond ====='
ls -l "etc/init.d/S99crond" 2>/dev/null; cat "etc/init.d/S99crond" 2>/dev/null
echo '===== FILE: etc/init.d/S49ntp ====='
ls -l "etc/init.d/S49ntp" 2>/dev/null; cat "etc/init.d/S49ntp" 2>/dev/null
echo '===== FILE: etc/init.d/S22-app-launcher ====='
ls -l "etc/init.d/S22-app-launcher" 2>/dev/null; cat "etc/init.d/S22-app-launcher" 2>/dev/null
echo '===== FILE: usr/bin/watch_ntpd.sh ====='
ls -l "usr/bin/watch_ntpd.sh" 2>/dev/null; cat "usr/bin/watch_ntpd.sh" 2>/dev/null
echo '===== FILE: usr/bin/check_user_space.sh ====='
ls -l "usr/bin/check_user_space.sh" 2>/dev/null; cat "usr/bin/check_user_space.sh" 2>/dev/null
echo '===== FILE: usr/bin/check_ota_version ====='
ls -l "usr/bin/check_ota_version" 2>/dev/null; cat "usr/bin/check_ota_version" 2>/dev/null
echo '===== FILE: usr/bin/check_ota_space ====='
ls -l "usr/bin/check_ota_space" 2>/dev/null; cat "usr/bin/check_ota_space" 2>/dev/null
echo '===== FILE: usr/bin/check_updata_result ====='
ls -l "usr/bin/check_updata_result" 2>/dev/null; cat "usr/bin/check_updata_result" 2>/dev/null
echo '===== FILE: usr/bin/check_stop_input_deamon_times.sh ====='
ls -l "usr/bin/check_stop_input_deamon_times.sh" 2>/dev/null; cat "usr/bin/check_stop_input_deamon_times.sh" 2>/dev/null
echo '===== FILE: usr/bin/check_lost_found_dir.sh ====='
ls -l "usr/bin/check_lost_found_dir.sh" 2>/dev/null; cat "usr/bin/check_lost_found_dir.sh" 2>/dev/null
echo '===== FILE: usr/bin/input-event-handle ====='
ls -l "usr/bin/input-event-handle" 2>/dev/null; cat "usr/bin/input-event-handle" 2>/dev/null
echo '===== FILE: usr/bin/reset_input-event ====='
ls -l "usr/bin/reset_input-event" 2>/dev/null; cat "usr/bin/reset_input-event" 2>/dev/null
echo '===== FILE: usr/bin/input_rule.sh ====='
ls -l "usr/bin/input_rule.sh" 2>/dev/null; cat "usr/bin/input_rule.sh" 2>/dev/null
echo '===== FILE: usr/bin/camera_rule.sh ====='
ls -l "usr/bin/camera_rule.sh" 2>/dev/null; cat "usr/bin/camera_rule.sh" 2>/dev/null
echo '===== FILE: usr/bin/freq_adj ====='
ls -l "usr/bin/freq_adj" 2>/dev/null; cat "usr/bin/freq_adj" 2>/dev/null
echo '===== FILE: usr/bin/en_swap.sh ====='
ls -l "usr/bin/en_swap.sh" 2>/dev/null; cat "usr/bin/en_swap.sh" 2>/dev/null
echo '===== FILE: usr/bin/tar_syslog ====='
ls -l "usr/bin/tar_syslog" 2>/dev/null; cat "usr/bin/tar_syslog" 2>/dev/null
echo '===== FILE: usr/bin/start_logging ====='
ls -l "usr/bin/start_logging" 2>/dev/null; cat "usr/bin/start_logging" 2>/dev/null
