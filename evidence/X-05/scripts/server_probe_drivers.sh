#!/bin/sh
# X-05 read-only: driver-side firmware names / embedded blobs / modinfo
set -u
R="${ROOTFS_X:?set ROOTFS_X to the rootfs_x directory}"
cd "$R" || exit 1
echo '# X-05 driver strings and symbols (paths relative to rootfs_x)'
for m in bes2600.ko hynitron_touch.ko gc05a2.ko dw9714.ko gs-da267.ko dio4480.ko hci_uart.ko bluetooth.ko rfkill-rk.ko; do
  echo "--- module=$m firmware-related strings"
  strings -n 5 system/lib/modules/$m | grep -Ei 'request_firmware|best2002_|bes2600_factory|bes2600_dpd|/lib/firmware|/data/cfg|aw8680|aw883|\.bin|cst[0-9a-z]+_fw|checksum err|firmware_info' | sort -u | head -n 40
done
echo '--- bes2600.ko exact firmware names and search paths'
strings -n 4 system/lib/modules/bes2600.ko | grep -E 'best2002|\.bin|\.txt|/data/cfg|/lib/firmware' | sort -u
echo '--- hynitron_touch.ko OBJECT symbols with cst/fw (readelf -sW)'
readelf -sW system/lib/modules/hynitron_touch.ko | grep -E 'OBJECT.*(cst|hynitron_fw)' | awk '{print $2, $3, $4, $8}' | sort
echo '--- hynitron_touch.ko cst3240_update_judge'
readelf -sW system/lib/modules/hynitron_touch.ko | grep 'cst3240_update_judge' | awk '{print $2, $3, $4, $8}'
echo "hynitron_request_firmware_string_hits=$(strings -n 5 system/lib/modules/hynitron_touch.ko | grep -c 'request_firmware')"
echo '--- modinfo (selected fields)'
for m in dio4480.ko dw9714.ko gc05a2.ko hynitron_touch.ko bes2600.ko; do echo "## $m"; modinfo system/lib/modules/$m 2>/dev/null | grep -E '^(description|license|alias|depends|vermagic|name):' | head -n 12; done
echo "module_dir_rtl_bcm_aw8_name_hits=$(ls system/lib/modules | grep -ciE 'rtl|bcm|aw8')"
echo "module_dir_ko_count=$(ls system/lib/modules/*.ko | wc -l)"
echo END