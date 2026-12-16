#!/bin/sh
# L2-03：启动者/调用点 grep（服务器解包树 rootfs_x 只读）
ROOT=${ROOTFS_X:?set ROOTFS_X to the extracted rootfs_x tree}
cd "$ROOT" || exit 1
echo '===== init.d 中对 run*/guardian_run 的引用'
grep -n -E 'guardian_run|runDictPen|runSysconfigMgr|runSoundPlayer|runSoundRecord|runCapFrame|runWpas|runWifiMgr|runBluez|runBlueAlsa|runBtMgr|runOtaMgr|run_uevent_monitor|run_input_event_monitor|runGsorChger|runLcdEsd' etc/init.d/* etc/inittab 2>/dev/null
echo '===== runGsorChger / runLcdEsd 的全部文本引用（etc usr/bin usr/sbin usr/lib oem）'
grep -rn -E 'runGsorChger|runLcdEsd' etc usr/bin usr/sbin usr/lib oem 2>/dev/null | head -60
echo '===== etc/input-event-daemon_Orange.conf 中 gsensor/lcdesd 行'
grep -n -E 'gsensor|lcdesd' etc/input-event-daemon_Orange.conf 2>/dev/null
echo '(end)'