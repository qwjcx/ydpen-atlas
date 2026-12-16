#!/bin/sh
echo '### WHICH'
which strings readelf objdump nm gdb file hexdump xxd 2>&1
echo '### FILES'
ls -l /usr/bin/guardian_run /usr/sbin/ubusd /usr/bin/miniapp /usr/bin/CaptureFrame /usr/bin/rkaiq_3A_server /usr/bin/sysconfig-manager /usr/bin/wifi-manager /usr/sbin/wpa_supplicant /usr/bin/dbus-daemon /usr/sbin/dhcpcd /usr/sbin/dnsmasq /usr/bin/bluealsa /usr/bin/bt-manager /usr/bin/ota_mgr /usr/bin/ueventmon /usr/bin/input_subsytem_monitor /usr/bin/input-event-daemon /usr/bin/hciattach /usr/libexec/bluetooth/bluetoothd /usr/bin/busybox /oem/YoudaoDictPen/output/SoundPlayer /oem/YoudaoDictPen/output/SoundRecord /usr/bin/load_3A_server.sh /usr/bin/S40network /usr/bin/bt_init.sh /etc/init.d/S01systeminit /etc/init.d/S22-app-launcher /etc/init.d/S50launcher 2>&1
echo '### SHA256'
sha256sum /usr/bin/guardian_run /usr/sbin/ubusd /usr/bin/miniapp /usr/bin/CaptureFrame /usr/bin/rkaiq_3A_server /usr/bin/sysconfig-manager /usr/bin/wifi-manager /usr/sbin/wpa_supplicant /usr/bin/dbus-daemon /usr/sbin/dhcpcd /usr/sbin/dnsmasq /usr/bin/bluealsa /usr/bin/bt-manager /usr/bin/ota_mgr /usr/bin/ueventmon /usr/bin/input_subsytem_monitor /usr/bin/input-event-daemon /usr/bin/hciattach /usr/libexec/bluetooth/bluetoothd /usr/bin/busybox /oem/YoudaoDictPen/output/SoundPlayer /oem/YoudaoDictPen/output/SoundRecord /usr/bin/runDictPen /usr/bin/runSysconfigMgr /usr/bin/runSoundPlayer /usr/bin/runSoundRecord /usr/bin/runCapFrame /usr/bin/runWpas /usr/bin/runWifiMgr /usr/bin/run_uevent_monitor /usr/bin/run_input_event_monitor /usr/bin/runBluez /usr/bin/runBlueAlsa /usr/bin/runBtMgr /usr/bin/runOtaMgr /usr/bin/runDbus /usr/bin/load_3A_server.sh /usr/bin/S40network /etc/init.d/S01systeminit /etc/init.d/S22-app-launcher /etc/init.d/S50launcher /etc/init.d/S22syslogd /etc/init.d/S23klogd 2>&1
echo '### GUARDIAN_STRINGS'
strings -a /usr/bin/guardian_run 2>&1 | head -120
echo '### LOAD3A'
cat /usr/bin/load_3A_server.sh 2>&1
echo '### S40NETWORK'
cat /usr/bin/S40network 2>&1 | head -120
echo '### BT_INIT'
cat /usr/bin/bt_init.sh 2>&1 | head -80
echo '### GUARD_LIST'
ls -l /tmp/guard_list 2>&1; cat /tmp/guard_list 2>&1 | head -20
echo '### END'