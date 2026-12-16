#!/bin/sh
# L0-09 read-only live probe (pen, root ssh). Consumes no state; no writes to device.
echo '=== META ==='
date -u '+%Y-%m-%dT%H:%M:%SZ'; date '+%Y-%m-%dT%H:%M:%S%z'; uname -a; cat /proc/uptime; cat /proc/cmdline; get_pcba_version 2>&1
echo '=== POWER_SUPPLY ==='
ls -l /sys/class/power_supply/
for d in /sys/class/power_supply/*; do echo "--- $d -> $(readlink -f $d/device 2>/dev/null)"; for f in "$d"/*; do b=$(basename "$f"); case "$b" in subsystem|device|power) continue;; esac; [ -f "$f" ] && echo "$b=$(cat "$f" 2>/dev/null)"; done; done
echo '--- battery samples (3 x 5s) ---'
for i in 1 2 3; do echo "t=$(date +%s) capacity=$(cat /sys/class/power_supply/battery/capacity) voltage_now=$(cat /sys/class/power_supply/battery/voltage_now) current_now=$(cat /sys/class/power_supply/battery/current_now) status=$(cat /sys/class/power_supply/battery/status) health=$(cat /sys/class/power_supply/battery/health) temp=$(cat /sys/class/power_supply/battery/temp) charge_counter=$(cat /sys/class/power_supply/battery/charge_counter) charge_full=$(cat /sys/class/power_supply/battery/charge_full) ac_online=$(cat /sys/class/power_supply/ac/online) usb_online=$(cat /sys/class/power_supply/usb/online)"; [ $i -lt 3 ] && sleep 5; done
echo '=== RK817 PMIC ==='
readlink -f /sys/bus/i2c/devices/0-0020/of_node; cat /sys/bus/i2c/devices/0-0020/name; cat /sys/bus/i2c/devices/0-0020/modalias
ls /sys/bus/i2c/devices/0-0020/ | tr '\n' ' '; echo
for r in /sys/bus/i2c/devices/0-0020/regulator/*; do echo "$(basename $r) name=$(cat $r/name 2>/dev/null) state=$(cat $r/state 2>/dev/null)"; done
echo '--- /sys/kernel/rk817_cur ---'; for f in /sys/kernel/rk817_cur/*; do [ -f $f ] && echo "$(basename $f)=$(cat $f)"; done
echo '=== THERMAL ==='
for z in /sys/class/thermal/thermal_zone*; do echo "--- $z type=$(cat $z/type) temp=$(cat $z/temp) mode=$(cat $z/mode 2>/dev/null) policy=$(cat $z/policy 2>/dev/null) cdev0=$(basename $(readlink $z/cdev0 2>/dev/null) 2>/dev/null)"; for t in "$z"/trip_point_*; do [ -e "$t" ] && echo "  $(basename $t)=$(cat $t)"; done; done
for c in /sys/class/thermal/cooling_device*; do echo "$c type=$(cat $c/type) cur=$(cat $c/cur_state) max=$(cat $c/max_state)"; done
for d in /proc/device-tree/thermal-zones/*; do echo "DT zone $(basename $d)"; for f in $d/*; do [ -f $f ] && echo "  $(basename $f)=$(od -An -tx1 $f | tr -d '\n')"; done; for t in $d/trips/*; do [ -d $t ] || continue; echo "  trip $(basename $t):"; for g in $t/*; do echo "    $(basename $g)=$(od -An -tx1 $g | tr -d '\n')"; done; done; done
echo '=== RTC / WAKEUP ==='
ls -l /sys/class/rtc/rtc0/ | sed -n '1,30p'
for f in name date time since_epoch wakealarm hctosys; do echo "rtc0/$f=$(cat /sys/class/rtc/rtc0/$f 2>&1)"; done
cat /proc/driver/rtc
echo "last_resume_reason=[$(cat /sys/kernel/wakeup_reasons/last_resume_reason 2>/dev/null)]"; echo "last_suspend_time=[$(cat /sys/kernel/wakeup_reasons/last_suspend_time 2>/dev/null)]"
cat /sys/kernel/debug/suspend_stats 2>/dev/null | sed -n '1,22p'
for f in state mem_state disk_state; do echo "power/$f=$(cat /sys/power/$f 2>/dev/null)"; done
echo 'wakeup_count:'; timeout 2 cat /sys/power/wakeup_count 2>&1; echo "rc=$?"
echo 'wakeup_sources head:'; sed -n '1,6p' /sys/kernel/debug/wakeup_sources 2>/dev/null
echo '=== CONFIG ==='
echo '--- /etc/input-event-daemon.conf ---'; cat /etc/input-event-daemon.conf
echo '--- /data/cfg/input-event-daemon.conf markers ---'; grep -nE '^(570s|600s|1200s|30s|60s|reset)' /data/cfg/input-event-daemon.conf 2>&1
echo '--- sys_config ---'; for k in bright_time idle_poweroff_time idle_poweroff_mode bag_mode; do echo "$k=$(sys_config $k 2>&1)"; done
echo '=== RUNTIME ==='
echo '--- ps ---'; ps -o pid,ppid,args | grep -E 'input-event|system_sleep|system_post|safepowerdown|hal-battery|hal-rtc|antishutdown|guardian' | grep -v grep
echo '--- /tmp flags ---'; for f in /tmp/wait_for_sleep_flag /tmp/system_status /tmp/.screen_state /tmp/mp3playing /tmp/miniapp_downloading /tmp/in_call; do [ -e $f ] && echo "$f=$(cat $f 2>/dev/null)"; done; ls -l /tmp/mp3playing /tmp/.screen_state /tmp/wait_for_sleep_flag 2>/dev/null
echo '--- sleep.log tail ---'; tail -n 15 /userdata/syslog/sleep.log 2>/dev/null
echo '--- antishutdown scripts ---'; cat /userdisk/antishutdown.sh 2>/dev/null
echo '=== INTERRUPTS ==='
grep -Ei 'rk817|rk808|rtc|tsadc|thermal|rkem' /proc/interrupts | sed -n '1,30p'
echo '=== HAL TOOLS ==='
/usr/bin/hal-battery 2>&1 | sed -n '1,5p'
echo '--- hal-rtc get_alarm ---'; /usr/bin/hal-rtc get_alarm 2>&1 | sed -n '1,8p'
echo '--- hal-rtc get_avatime ---'; /usr/bin/hal-rtc get_avatime 2>&1 | sed -n '1,6p'
echo '=== DMESG (power-related tail, bounded) ==='
dmesg | grep -Ei 'rk817|rk808-rtc|thermal|tsadc|PM:|suspend|resume|power_supply|charger' | grep -vEi 'sc2356|gc05a2|hyn|bes2600|wifi|bluetooth' | tail -n 40