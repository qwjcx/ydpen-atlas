#!/bin/sh
# L2-03：在服务器解包树 rootfs_x 上只读执行（ssh 管道 sh -s）
ROOT=${ROOTFS_X:?set ROOTFS_X to the extracted rootfs_x tree}
cd "$ROOT" || exit 1
echo '===== sha256 of run* + init.d'
sha256sum usr/bin/run* etc/init.d/S01systeminit etc/init.d/S22-app-launcher etc/init.d/S50launcher etc/init.d/S99input-event-daemon etc/init.d/S99-auto-reboot etc/init.d/S99_run_test_scripts etc/init.d/S99collect_panic etc/init.d/rcS etc/init.d/rcK 2>/dev/null
echo '===== ls -l usr/bin/run*'
ls -l usr/bin/run* 2>/dev/null | awk '{print $1,$2,$3,$4,$5,$NF}'
for f in usr/bin/runBlueAlsa usr/bin/runBluez usr/bin/runBtMgr usr/bin/runCapFrame usr/bin/runCapTools usr/bin/runDbus usr/bin/runDictPen usr/bin/runGsorChger usr/bin/runLcdEsd usr/bin/runOtaMgr usr/bin/runResourceManager usr/bin/runRkbtServer usr/bin/runSoundPlayer usr/bin/runSoundRecord usr/bin/runSysconfigMgr usr/bin/runUbusd usr/bin/runWifiMgr usr/bin/runWpas usr/bin/run_input_event_monitor usr/bin/run_screen_test.sh usr/bin/run_uevent_monitor; do
  echo "===== /$f"
  cat "$f"
  echo
done
echo '(end)'