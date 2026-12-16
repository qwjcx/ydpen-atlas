#!/bin/sh
echo '=== date ==='; date -u '+%Y-%m-%dT%H:%M:%SZ'
show_dt() { d=$1; echo "DT $d"; for f in $d/*; do [ -f $f ] || continue; b=$(basename $f); hex=$(od -An -tx1 $f | tr -d '\n'); asc=$(cat $f 2>/dev/null | tr -d '\000' | tr -c '[:print:]' '.' | cut -c1-80); echo "  $b hex=[$hex] str=[$asc]"; done; }
show_dt /proc/device-tree/i2c@ff200000/pmic@20/battery
show_dt /proc/device-tree/i2c@ff200000/pmic@20/charger
for f in compatible name reg rockchip,system-power-controller wakeup-source pmic-reset-func; do [ -e /proc/device-tree/i2c@ff200000/pmic@20/$f ] && echo "pmic/$f hex=[$(od -An -tx1 /proc/device-tree/i2c@ff200000/pmic@20/$f | tr -d '\n')]"; done
show_dt /proc/device-tree/i2c@ff200000/pmic@20/rk808-rtc 2>/dev/null | sed -n '1,20p'
echo '=== charge-animation DT ==='; for f in /proc/device-tree/charge-animation/*; do [ -f $f ] && echo "  $(basename $f) hex=[$(od -An -tx1 $f | tr -d '\n')] str=[$(cat $f 2>/dev/null | tr -d '\000' | tr -c '[:print:]' '.' | cut -c1-60)]"; done
echo '=== tsadc key props ==='; for f in compatible status rockchip,hw-tshut-temp rockchip,hw-tshut-mode rockchip,hw-tshut-polarity; do [ -e /proc/device-tree/tsadc@ffa70000/$f ] && echo "  $f hex=[$(od -An -tx1 /proc/device-tree/tsadc@ffa70000/$f | tr -d '\n')]"; done
echo '=== cpu idle/cpufreq ==='; echo "cpuidle_driver=$(cat /sys/devices/system/cpu/cpuidle/current_driver 2>/dev/null) governor=$(cat /sys/devices/system/cpu/cpuidle/current_governor 2>/dev/null)"; echo "cpufreq_gov=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null) avail=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_available_governors 2>/dev/null)"
echo '=== charge-animation sysfs ==='; ls /sys/devices/platform/charge-animation/ | tr '\n' ' '; echo