#!/bin/sh
# L2-07 replay (run on the analysis server; read-only against the extracted erofs tree)
# usage: sh collect_rootfs.sh [rootfs_x]    -> base64(tar.gz) on stdout
set -e
R="$1"
: "$R"
FILES="etc/debug.cfg etc/init.d/rcS etc/init.d/S99_run_test_scripts etc/init.d/S99-auto-reboot etc/init.d/S01systeminit
rockchip-test/rockchip_test.sh rockchip-test/auto_reboot/auto_reboot.sh rockchip-test/flash_test/power_lost_test.sh
rockchip-test/wifibt/wifi_onoff.sh rockchip-test/wifibt/bt_onoff.sh rockchip-test/suspend_resume/suspend_resume.sh
rockchip-test/recovery/recovery_test.sh rockchip-test/npu2/npu_test.sh
usr/bin/factory_and_clear usr/bin/factory_reset usr/bin/factory_clear usr/bin/remount_diskpart
usr/bin/bt_pcba_test usr/bin/stressapptest_test.sh usr/bin/auto_aging_test.sh usr/bin/run_screen_test.sh
usr/bin/reboot_test.sh usr/bin/kill_test.sh usr/bin/system_power_off usr/bin/system_sleep_wakeup"
# shellcheck disable=SC2086
tar czf - -C "$R" $FILES | base64 -w0