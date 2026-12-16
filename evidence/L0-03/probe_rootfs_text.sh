R="${ROOTFS_X:?set ROOTFS_X to the extracted rootfs tree}"
echo '=== files'
for f in usr/bin/hal-screen usr/bin/screen_switch_drmmode usr/bin/screen_switch_nodrm usr/bin/screen_onoff usr/bin/len_onoff.sh usr/bin/runLcdEsd usr/bin/single_drm usr/bin/drmdevice usr/bin/input-event-handle system/lib/modules/hynitron_touch.ko etc/input-event-daemon_Orange.conf usr/lib/udev/rules.d/60-drm.rules; do echo "-- $f"; ls -l $R/$f 2>&1; done
echo '=== Orange conf'; cat $R/etc/input-event-daemon_Orange.conf 2>&1
echo '=== screen_onoff'; cat $R/usr/bin/screen_onoff 2>&1
echo '=== runLcdEsd'; cat $R/usr/bin/runLcdEsd 2>&1
echo '=== len_onoff.sh'; cat $R/usr/bin/len_onoff.sh 2>&1
echo '=== screen_switch_drmmode'; cat $R/usr/bin/screen_switch_drmmode 2>&1
echo '=== run_screen_test'; cat $R/usr/bin/run_screen_test.sh 2>&1
echo '=== 60-drm.rules'; cat $R/usr/lib/udev/rules.d/60-drm.rules 2>&1
echo '=== S99 tail'; tail -40 $R/etc/init.d/S99input-event-daemon 2>&1
echo '=== done'
