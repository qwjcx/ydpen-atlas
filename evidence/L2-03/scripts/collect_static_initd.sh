#!/bin/sh
# L2-03：init.d 启动点原文摘录（服务器解包树 rootfs_x，sudo 只读）
ROOT=${ROOTFS_X:?set ROOTFS_X to the extracted rootfs_x tree}
cd "$ROOT" || exit 1
echo '===== etc/inittab'
cat etc/inittab
echo '===== etc/init.d/S01systeminit lines 560-700'
sed -n '560,700p' etc/init.d/S01systeminit | cat -n | sed 's/^/    /'
echo '===== etc/init.d/S22-app-launcher (full)'
cat -n etc/init.d/S22-app-launcher
echo '===== etc/init.d/S50launcher (full)'
cat -n etc/init.d/S50launcher
echo '===== etc/init.d/S99input-event-daemon lines 60-120'
sed -n '60,120p' etc/init.d/S99input-event-daemon | cat -n
echo '===== etc/init.d/S99_run_test_scripts (full)'
cat -n etc/init.d/S99_run_test_scripts
echo '===== etc/init.d/S99-auto-reboot (full)'
cat -n etc/init.d/S99-auto-reboot
echo '===== etc/input-event-daemon_Orange.conf'
cat -n etc/input-event-daemon_Orange.conf
echo '(end)'