#!/bin/sh
# L0-06 音频 只读探针 9：启动/环境脚本（只读）
echo '=== /etc/profile.d/bootenv.sh ==='; ls -la /etc/profile.d/ 2>&1 | head -12; cat /etc/profile.d/bootenv.sh 2>&1
echo '=== S01systeminit runSound lines ==='; grep -n 'runSound' /etc/init.d/S01systeminit 2>&1 | head -10
echo '=== S22-app-launcher runSound lines ==='; sed -n '1,12p' /etc/init.d/S22-app-launcher 2>&1 | cat -n
echo '=== S01systeminit around 584 ==='; sed -n '578,590p' /etc/init.d/S01systeminit 2>&1
echo '=== runtime runSound wrappers present ==='; ls -la /usr/bin/runSoundPlayer /usr/bin/runSoundRecord /usr/bin/runBlueAlsa /usr/bin/guardian_run 2>&1
echo '=== profile references to bootenv ==='; grep -rn 'bootenv' /etc/profile /etc/profile.d/ /etc/init.d/rcS /etc/init.d/S01systeminit 2>/dev/null | head -10