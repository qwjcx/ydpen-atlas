#!/bin/sh
# X-05 read-only: loader/config scripts and firmware naming strings
set -u
R="${ROOTFS_X:?set ROOTFS_X to the rootfs_x directory}"
cd "$R" || exit 1
echo '## usr/bin/S40network'
sed -n '1,80p' usr/bin/S40network
echo '## usr/bin/bt_load_bes2600_firmware'
cat usr/bin/bt_load_bes2600_firmware
echo '## usr/bin/set_rk817_config'
cat usr/bin/set_rk817_config
echo '## usr/bin/wifi_ap6xxx_rftest.sh (legacy Broadcom naming; not used at boot)'
cat usr/bin/wifi_ap6xxx_rftest.sh
echo '## usr/bin/load_3A_server.sh'
cat usr/bin/load_3A_server.sh
echo '## usr/bin/load_module.sh line with aw883'
grep -n 'aw883' usr/bin/load_module.sh
echo '## usr/bin/runWpas dpd excerpt (lines 57-64)'
sed -n '57,64p' usr/bin/runWpas
echo '## etc/init.d/S20blocklink p3 link'
grep -n 'mmcblk0p3' etc/init.d/S20blocklink
echo '## librkaiq.so IQ naming strings'
strings -n 4 usr/lib/librkaiq.so | grep -E '^/etc/iqfiles/$|^%s/%s\.json$|^%s_%s_%s\.json$' | sort -u
echo '## rkaiq_3A_server NEEDED'
readelf -d usr/bin/rkaiq_3A_server | grep NEEDED | sed 's/.*\[//;s/\]//'
echo '## rkaiq_3A_server iqfiles literal'
strings -n 4 usr/bin/rkaiq_3A_server | grep -E '^/etc/iqfiles/$'
echo '## rkaiq_tool_server iq paths'
strings -n 4 usr/bin/rkaiq_tool_server | grep -E 'iqfiles' | sort -u
echo '## hal-press AW8680X / press refs'
strings -n 4 usr/bin/hal-press | grep -E 'aw8680x|cs_press|ndt_|firmware version' | sort -u
echo '## asound.state variants mentioning aw883xx'
grep -l 'aw883xx' etc/asound.state.* | head -n 20
echo END