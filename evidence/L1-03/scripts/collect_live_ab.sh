#!/bin/sh
# L1-03 07 live read-only capture (recorded). Run: ssh <pen> 'sh -s' < collect_live_ab.sh > 07_live_runtime.txt
echo '# L1-03 07 活体只读采集（recorded）'
echo '# 条件: 通过 ssh 只读登录设备执行；未写设备、未重启、未切槽；update_engine --misc=display 为只读显示子命令'
echo '## uptime (/proc/uptime)'
cat /proc/uptime
echo '## /proc/cmdline'
cat /proc/cmdline
echo '## /proc/mounts (root/userdata/misc filtered)'
grep -E '^(/dev/root|/dev/mmcblk0p(5|8|9|11)) ' /proc/mounts
echo '## /dev/block/by-name'
ls -l /dev/block/by-name/ 2>&1 | sed 's/  */ /g'
echo '## ps (ota/update/guardian)'
ps w | grep -E 'ota_mgr|update_engine|ota_download|runOtaMgr|guardian_run' | grep -v grep
echo '## misc 0x800..0x83f (64 B)'
dd if=/dev/block/by-name/misc bs=1 skip=2048 count=64 2>/dev/null | od -An -tx1 -v
echo '## misc 0x4330..0x435f (48 B)'
dd if=/dev/block/by-name/misc bs=1 skip=17200 count=48 2>/dev/null | od -An -tx1 -v
echo '## misc 0x100000..0x10002f (48 B)'
dd if=/dev/block/by-name/misc bs=1 skip=1048576 count=48 2>/dev/null | od -An -tx1 -v
echo '## misc 0x1001f0..0x1001ff (16 B)'
dd if=/dev/block/by-name/misc bs=1 skip=1049072 count=16 2>/dev/null | od -An -tx1 -v
echo '## /usr/bin/update_engine --misc=display (只读显示)'
/usr/bin/update_engine --misc=display 2>&1 | head -80
echo '## live binary sha256 (rootfs 文件，只读)'
sha256sum /usr/bin/update_engine /usr/bin/ota_mgr /usr/bin/ota_download /usr/bin/switchPartition /usr/bin/runOtaMgr /usr/bin/runDictPen /usr/bin/recovery_other_system /usr/bin/yd_misc_info_tool /usr/lib/libydhal_ota.so 2>&1
ls -l /usr/bin/force_go_back_system_a 2>&1
echo '## dmesg grep slot/recovery/misc'
dmesg | grep -iE 'slot|recovery|mmcblk0p(8|9)|misc' | head -20
echo '(dmesg grep exit='$?')'
echo '## END'
