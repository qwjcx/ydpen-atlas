#!/bin/sh
ROOT="${ROOTFS_X:-$(getent passwd ydpen 2>/dev/null | cut -d: -f6)/ydpen/data/rootfs_x}"
cd "$ROOT" || exit 1
echo '=== pm-utils ==='; find usr/lib/pm-utils etc/pm -maxdepth 3 2>/dev/null | head -60
echo '===== FILE: usr/bin/S40network ====='
ls -l "usr/bin/S40network" 2>/dev/null; cat "usr/bin/S40network" 2>/dev/null
echo '===== FILE: usr/bin/wifi_start.sh ====='
ls -l "usr/bin/wifi_start.sh" 2>/dev/null; cat "usr/bin/wifi_start.sh" 2>/dev/null
echo '===== FILE: usr/bin/bt_init.sh ====='
ls -l "usr/bin/bt_init.sh" 2>/dev/null; cat "usr/bin/bt_init.sh" 2>/dev/null
echo '===== FILE: usr/bin/reconnect_saved_bt.sh ====='
ls -l "usr/bin/reconnect_saved_bt.sh" 2>/dev/null; cat "usr/bin/reconnect_saved_bt.sh" 2>/dev/null
echo '===== FILE: usr/bin/recovery_wifi_bt ====='
ls -l "usr/bin/recovery_wifi_bt" 2>/dev/null; cat "usr/bin/recovery_wifi_bt" 2>/dev/null
echo '===== FILE: usr/bin/bes_recovery ====='
ls -l "usr/bin/bes_recovery" 2>/dev/null; cat "usr/bin/bes_recovery" 2>/dev/null
echo '===== FILE: usr/lib/pm-utils/sleep.d/03wifibt ====='
ls -l "usr/lib/pm-utils/sleep.d/03wifibt" 2>/dev/null; cat "usr/lib/pm-utils/sleep.d/03wifibt" 2>/dev/null
echo '===== FILE: usr/lib/udev/rules.d/usbmount.rules ====='
ls -l "usr/lib/udev/rules.d/usbmount.rules" 2>/dev/null; cat "usr/lib/udev/rules.d/usbmount.rules" 2>/dev/null
echo '===== FILE: usr/lib/udev/rules.d/61-bes.rules ====='
ls -l "usr/lib/udev/rules.d/61-bes.rules" 2>/dev/null; cat "usr/lib/udev/rules.d/61-bes.rules" 2>/dev/null
echo '===== FILE: usr/lib/udev/rules.d/61-usbdevice.rules ====='
ls -l "usr/lib/udev/rules.d/61-usbdevice.rules" 2>/dev/null; cat "usr/lib/udev/rules.d/61-usbdevice.rules" 2>/dev/null
echo '===== FILE: usr/lib/udev/rules.d/61-partition-init.rules ====='
ls -l "usr/lib/udev/rules.d/61-partition-init.rules" 2>/dev/null; cat "usr/lib/udev/rules.d/61-partition-init.rules" 2>/dev/null
echo '===== FILE: usr/lib/udev/rules.d/88-rockchip-camera.rules ====='
ls -l "usr/lib/udev/rules.d/88-rockchip-camera.rules" 2>/dev/null; cat "usr/lib/udev/rules.d/88-rockchip-camera.rules" 2>/dev/null
echo '===== FILE: usr/lib/udev/rules.d/99-rockchip-permissions.rules ====='
ls -l "usr/lib/udev/rules.d/99-rockchip-permissions.rules" 2>/dev/null; cat "usr/lib/udev/rules.d/99-rockchip-permissions.rules" 2>/dev/null
echo '===== FILE: etc/usbmount/mount.d/00_create_model_symlink ====='
ls -l "etc/usbmount/mount.d/00_create_model_symlink" 2>/dev/null; cat "etc/usbmount/mount.d/00_create_model_symlink" 2>/dev/null
echo '===== FILE: etc/usbmount/umount.d/00_remove_model_symlink ====='
ls -l "etc/usbmount/umount.d/00_remove_model_symlink" 2>/dev/null; cat "etc/usbmount/umount.d/00_remove_model_symlink" 2>/dev/null
echo '===== FILE: etc/network/if-pre-up.d/wait_iface ====='
ls -l "etc/network/if-pre-up.d/wait_iface" 2>/dev/null; cat "etc/network/if-pre-up.d/wait_iface" 2>/dev/null
echo '===== FILE: etc/input-event-daemon_Orange.conf ====='
ls -l "etc/input-event-daemon_Orange.conf" 2>/dev/null; cat "etc/input-event-daemon_Orange.conf" 2>/dev/null
echo '===== FILE: etc/input-event-daemon.conf ====='
ls -l "etc/input-event-daemon.conf" 2>/dev/null; cat "etc/input-event-daemon.conf" 2>/dev/null
