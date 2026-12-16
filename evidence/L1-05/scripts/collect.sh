#!/bin/sh
set -u
R="${ROOTFS_X:?set ROOTFS_X to the extracted rootfs tree}"
cd "$R" || exit 1
echo "#### TOOLS"
python3 --version 2>&1
python3 -c "import capstone; print('capstone', capstone.__version__)" 2>&1
readelf --version 2>&1 | head -1
echo "#### FILEMETA"
for f in etc/debug.cfg etc/syslog.conf etc/init.d/S01DisableDebugUart etc/init.d/S22syslogd etc/init.d/S23klogd etc/init.d/S99collect_panic etc/init.d/S99-auto-reboot etc/init.d/S99_run_test_scripts etc/init.d/S01systeminit etc/init.d/rcS etc/inittab etc/init.d/.usb_config etc/profile.d/adbd_shell.sh etc/profile.d/adbd_tcp_port.sh usr/bin/adbd usr/bin/adbd_auth.sh usr/bin/start_logging usr/bin/tar_syslog usr/bin/S98usbdevice usr/bin/miniapp usr/bin/miniapp_cli usr/bin/zlog-chk-conf usr/lib/libzlog.so.1.2 usr/lib/libfalcon.so usr/lib/libydhal_base.so usr/lib/libjsapi_proxy.so etc/miniapp/jsapis/libjsapi_export_core.so oem/YoudaoDictPen/output/libs/libyddal_business_core.so oem/YoudaoDictPen/output/libs/libyddal_adapter_core.so rockchip-test/rockchip_test.sh; do
  if [ -e "$f" ]; then
    printf '%s | %s | %s\n' "$f" "$(sha256sum "$f" | cut -d' ' -f1)" "$(stat -c '%a %s' "$f")"
  else
    printf '%s | MISSING\n' "$f"
  fi
done
for f in usr/configs/zlog_*.conf oem/YoudaoDictPen/output/configs/zlog_*.conf; do
  printf '%s | %s | %s\n' "$f" "$(sha256sum "$f" | cut -d' ' -f1)" "$(stat -c '%a %s' "$f")"
done
echo "#### SYMLINKS"
ls -ld bin sbin data var/log var/run var /run /tmp 2>&1
echo "#### CAT_FILES"
for f in etc/init.d/S01DisableDebugUart etc/init.d/rcS etc/inittab etc/debug.cfg etc/syslog.conf etc/init.d/S22syslogd etc/init.d/S23klogd etc/init.d/S99collect_panic etc/init.d/S99-auto-reboot etc/init.d/S99_run_test_scripts etc/profile.d/adbd_shell.sh etc/profile.d/adbd_tcp_port.sh usr/bin/start_logging usr/bin/adbd_auth.sh usr/bin/tar_syslog; do
  echo "===== $f"
  cat "$f"
done
echo "===== etc/init.d/.usb_config"
cat etc/init.d/.usb_config
echo "===== S01systeminit 640-660"
sed -n '640,660p' etc/init.d/S01systeminit
echo "===== S98usbdevice relevant lines"
grep -n 'usb_adb_en\|ADB_EN\|ffs.adb\|adb\b\|adbd\|USB_CONFIG_FILE\|program_kill\|USB_FUNCTIONS_DIR=\|USB_CONFIG_DIR=\|USB_CONFIGS_DIR' usr/bin/S98usbdevice | head -60
echo "===== S98usbdevice pre_run_binary and usb_device_stop"
sed -n '/^pre_run_binary()/,/^}/p' usr/bin/S98usbdevice
sed -n '/^usb_device_stop()/,/^}/p' usr/bin/S98usbdevice
echo "===== S98usbdevice parameter_init adb line"
sed -n '144,158p' usr/bin/S98usbdevice
echo "===== zlog configs"
for f in usr/configs/zlog_*.conf oem/YoudaoDictPen/output/configs/zlog_*.conf; do echo "===== $f"; cat "$f"; done
echo "===== rockchip_test.sh"
cat rockchip-test/rockchip_test.sh
echo "#### COUNTS"
echo "zlog_usr_configs=$(ls usr/configs/zlog_*.conf | wc -l)"
echo "zlog_oem_configs=$(ls oem/YoudaoDictPen/output/configs/zlog_*.conf | wc -l)"
echo "rockchip_test_files=$(find rockchip-test -type f | wc -l)"
echo "rockchip_test_sh=$(find rockchip-test -type f -name '*.sh' | wc -l)"
echo "rockchip_test_dirs=$(find rockchip-test -mindepth 1 -type d | wc -l)"
echo "#### STRINGS"
echo "-- adbd env/auth strings"
strings -t x usr/bin/adbd | grep -i -E "ADB_TCP_PORT|ADBD_SHELL|adb_auth|adb_keys|\.adbOn" | head -20
echo "-- miniapp_cli miniapp-dbg context"
strings -t x usr/bin/miniapp_cli | grep -B3 -A6 -i "miniapp-dbg"
echo "-- libfalcon miniapp-dbg context"
strings -t x usr/lib/libfalcon.so | grep -B4 -A8 -i "miniapp-dbg"
echo "-- libydhal_base adb command templates"
strings -t x usr/lib/libydhal_base.so | grep -E "usb_config|usbdevice|sshd_service" | head -20
echo "#### READELF"
echo "-- core dynsym adb"
readelf -Ws etc/miniapp/jsapis/libjsapi_export_core.so | grep -i "adb" | head -20
echo "-- core dynsym JSGlobalProxy adb"
readelf -Ws etc/miniapp/jsapis/libjsapi_export_core.so | grep "JSGlobalProxy" | grep -i "adb" | head
echo "-- business_core syms"
readelf -Ws oem/YoudaoDictPen/output/libs/libyddal_business_core.so | grep -i "AdbEnable\|setAdbStatus" | head
echo "-- adapter_core syms"
readelf -Ws oem/YoudaoDictPen/output/libs/libyddal_adapter_core.so | grep -i "setAdbStatus\|youdao_set_adb" | head
echo "-- libydhal_base syms"
readelf -Ws usr/lib/libydhal_base.so | grep -i "youdao_set_adb" | head
echo "#### END"
