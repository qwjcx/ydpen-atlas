#!/bin/sh
# L2-07 replay (run on the analysis server; read-only on the image)
# usage: sh collect_userdata.sh [userdata.img]
# debugfs -n: read-only, no journal replay. Dumps go only to a scratch dir under /tmp.
set -e
IMG="$1"
: "$IMG"
OUT=/tmp/l207_extract
rm -rf "$OUT"; mkdir -p "$OUT/cfg" "$OUT/rockchip-test" "$OUT/recovery"
debugfs -n -R 'ls -l /' "$IMG" 2>&1 | head -40
debugfs -n -R 'ls -l /cfg' "$IMG" 2>&1 | head -60
debugfs -n -R 'ls -l /rockchip-test' "$IMG" 2>&1 | head -20
debugfs -n -R 'ls -l /recovery' "$IMG" 2>&1 | head -20
debugfs -n -R "dump /rockchip-test/power_lost_test.sh $OUT/rockchip-test/power_lost_test.sh" "$IMG" >/dev/null 2>&1
debugfs -n -R "dump /cfg/debug.cfg $OUT/cfg/debug.cfg" "$IMG" >/dev/null 2>&1
debugfs -n -R "dump /cfg/sys_config.conf $OUT/cfg/sys_config.conf" "$IMG" >/dev/null 2>&1
debugfs -n -R "dump /cfg/bes2600_factory.txt $OUT/cfg/bes2600_factory.txt" "$IMG" >/dev/null 2>&1
debugfs -n -R "dump /cfg/ota_shm_data $OUT/cfg/ota_shm_data" "$IMG" >/dev/null 2>&1
debugfs -n -R "dump /recovery/command $OUT/recovery/command" "$IMG" >/dev/null 2>&1
echo '--- redact sys_config before publication ---'
sed -i 's/^dev_sn=.*/dev_sn=<redacted>/' "$OUT/cfg/sys_config.conf"
sha256sum "$OUT"/rockchip-test/power_lost_test.sh "$OUT"/cfg/debug.cfg "$OUT"/cfg/sys_config.conf "$OUT"/cfg/ota_shm_data