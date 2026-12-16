#!/bin/sh
ROOT="${ROOTFS_X:-$(getent passwd ydpen 2>/dev/null | cut -d: -f6)/ydpen/data/rootfs_x}"
cd "$ROOT" || exit 1
echo '===== FILE: usr/bin/system_power_off ====='
ls -l "usr/bin/system_power_off" 2>/dev/null; cat "usr/bin/system_power_off" 2>/dev/null
echo '===== FILE: usr/bin/safe_powerdown ====='
ls -l "usr/bin/safe_powerdown" 2>/dev/null; cat "usr/bin/safe_powerdown" 2>/dev/null
echo '===== FILE: usr/bin/on_ac_power ====='
ls -l "usr/bin/on_ac_power" 2>/dev/null; cat "usr/bin/on_ac_power" 2>/dev/null
echo '===== FILE: usr/bin/factory_reset ====='
ls -l "usr/bin/factory_reset" 2>/dev/null; cat "usr/bin/factory_reset" 2>/dev/null
echo '===== FILE: usr/bin/factory_clear ====='
ls -l "usr/bin/factory_clear" 2>/dev/null; cat "usr/bin/factory_clear" 2>/dev/null
echo '===== FILE: usr/bin/factory_and_clear ====='
ls -l "usr/bin/factory_and_clear" 2>/dev/null; cat "usr/bin/factory_and_clear" 2>/dev/null
echo '===== FILE: usr/bin/save_sys_cfg ====='
ls -l "usr/bin/save_sys_cfg" 2>/dev/null; cat "usr/bin/save_sys_cfg" 2>/dev/null
echo '===== FILE: usr/bin/load_sys_cfg ====='
ls -l "usr/bin/load_sys_cfg" 2>/dev/null; cat "usr/bin/load_sys_cfg" 2>/dev/null
echo '===== FILE: usr/bin/dropbear_service ====='
ls -l "usr/bin/dropbear_service" 2>/dev/null; cat "usr/bin/dropbear_service" 2>/dev/null
echo '===== FILE: usr/bin/sshd_sevice ====='
ls -l "usr/bin/sshd_sevice" 2>/dev/null; cat "usr/bin/sshd_sevice" 2>/dev/null
echo '===== FILE: usr/bin/usbconfig ====='
ls -l "usr/bin/usbconfig" 2>/dev/null; cat "usr/bin/usbconfig" 2>/dev/null
echo '===== FILE: usr/bin/usbdevice_action.sh ====='
ls -l "usr/bin/usbdevice_action.sh" 2>/dev/null; cat "usr/bin/usbdevice_action.sh" 2>/dev/null
echo '===== FILE: usr/bin/usbenable ====='
ls -l "usr/bin/usbenable" 2>/dev/null; cat "usr/bin/usbenable" 2>/dev/null
echo '===== FILE: usr/bin/get_usb_status ====='
ls -l "usr/bin/get_usb_status" 2>/dev/null; cat "usr/bin/get_usb_status" 2>/dev/null
echo '===== FILE: usr/bin/S10udev ====='
ls -l "usr/bin/S10udev" 2>/dev/null; cat "usr/bin/S10udev" 2>/dev/null
echo '===== FILE: usr/bin/remount_diskpart ====='
ls -l "usr/bin/remount_diskpart" 2>/dev/null; cat "usr/bin/remount_diskpart" 2>/dev/null
echo '===== FILE: usr/bin/get_pcba_version ====='
ls -l "usr/bin/get_pcba_version" 2>/dev/null; cat "usr/bin/get_pcba_version" 2>/dev/null
