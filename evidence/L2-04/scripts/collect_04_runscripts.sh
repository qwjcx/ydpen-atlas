#!/bin/sh
for f in /usr/bin/runDictPen /usr/bin/runSysconfigMgr /usr/bin/runSoundPlayer /usr/bin/runSoundRecord /usr/bin/runCapFrame /usr/bin/runWpas /usr/bin/runWifiMgr /usr/bin/runBluez /usr/bin/runBlueAlsa /usr/bin/runBtMgr /usr/bin/runOtaMgr /usr/bin/run_uevent_monitor /usr/bin/run_input_event_monitor /usr/bin/runDbus /usr/bin/runUbusd /usr/bin/runRkbtServer /usr/bin/runResourceManager /usr/bin/runCapTools /usr/bin/runGsorChger /usr/bin/runLcdEsd /usr/bin/run_screen_test.sh /usr/bin/watch_ntpd.sh /usr/bin/runCapFrame /usr/bin/runSoundPlayer; do
  echo "===== $f"
  cat "$f" 2>&1
  echo
done
echo '### END'