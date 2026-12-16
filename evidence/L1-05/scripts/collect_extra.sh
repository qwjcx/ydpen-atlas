#!/bin/sh
set -u
R="${ROOTFS_X:?set ROOTFS_X}"
cd "$R" || exit 1
echo "#### FSTAB"; cat etc/fstab
echo "#### DEFAULT"; ls -la etc/default 2>&1 | head -20; for f in etc/default/syslogd etc/default/klogd etc/default/logging; do [ -f "$f" ] && { echo "===== $f"; cat "$f"; }; done
echo "#### FILETYPES"; file usr/bin/miniapp usr/bin/adbd usr/bin/miniapp_cli usr/lib/libzlog.so.1.2 2>&1
echo "#### REFS"; echo "-- start_logging refs"; grep -rIn "start_logging" etc usr/bin usr/sbin usr/libexec 2>/dev/null | head -10; echo "-- tar_syslog refs"; grep -rIn "tar_syslog" etc usr/bin usr/sbin usr/libexec 2>/dev/null | head -10; echo "-- adbd_auth refs"; grep -rIn "adbd_auth" etc usr/bin usr/sbin usr/libexec 2>/dev/null | head -10; echo "-- S98usbdevice callers"; grep -rn "S98usbdevice\|usbdevice" etc/init.d usr/bin usr/sbin 2>/dev/null | grep -v "^usr/bin/S98usbdevice" | head -20
echo "#### DEBUGCFG_CONSUMERS"; grep -rn "debug.cfg" usr/bin etc/init.d 2>/dev/null | head -30; echo "-- remount_diskpart"; cat usr/bin/remount_diskpart 2>/dev/null
echo "#### ROCKCHIP_DIRS"; ls rockchip-test; echo "-- files by dir"; find rockchip-test -maxdepth 1 -mindepth 1 -printf '%y %f\n' | sort
echo "#### MINIAPP_CLI_USAGE"; strings usr/bin/miniapp_cli | sed -n '/^Usage:/,/debugService:/p' | head -40
echo "#### S22S23_SCRIPT_HASH_CHECK"; sha256sum rockchip-test/auto_reboot/S99-auto-reboot etc/init.d/S99-auto-reboot
echo "#### END"
