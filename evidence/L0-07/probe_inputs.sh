#!/bin/sh
# L0-07 传感器与按键 — 只读探针（无任何写设备/写 sysfs/注入事件操作）
# 运行: Get-Content -Raw probe_inputs.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s" > out1_pen_probe.txt
echo '=== probe: date / uptime ==='
date
cat /proc/uptime
echo '=== kernel (uname -srmo, 不含主机名) ==='
uname -srmo
echo '=== pcba / model ==='
get_pcba_version
tr '\000' ' ' < /proc/device-tree/model; echo

echo '=== /proc/bus/input/devices ==='
cat /proc/bus/input/devices

echo '=== /sys/class/input/input* name ==='
for i in /sys/class/input/input*; do printf '%s name=%s\n' "$i" "$(cat $i/name 2>/dev/null)"; done

echo '=== /dev/input ==='
ls -l /dev/input/
echo '=== /dev/input/by-path ==='
ls -l /dev/input/by-path/

echo '=== DT: numeric props (od -tx1, big-endian cells) ==='
for spec in 'adc-keys/io-channels' 'adc-keys/keyup-threshold-microvolt' 'adc-keys/poll-interval' 'adc-keys/home-key/linux,code' 'adc-keys/home-key/press-threshold-microvolt' 'led_control/debounce-interval' 'led_control/ir-gpio' 'led_control/left_gpio' 'led_control/right_gpio' 'led_control/white-gpio' 'i2c@ff200000/sensor@26/reg' 'i2c@ff200000/sensor@26/type' 'i2c@ff200000/sensor@26/layout' 'i2c@ff200000/sensor@26/poll_delay_ms' 'i2c@ff200000/sensor@26/irq_enable' 'i2c@ff200000/sensor@26/irq-gpio' 'i2c@ff200000/sensor@26/irq1-gpio' 'i2c@ffa00000/hynitron@1a/reg' 'i2c@ffa00000/hynitron@1a/hynitron,display-coords' 'i2c@ffa00000/hynitron@1a/hynitron,irq-gpio' 'i2c@ffa00000/hynitron@1a/hynitron,reset-gpio' 'i2c@ffa00000/hynitron@1a/hynitron,max-touch-number' 'i2c@ffa00000/hynitron@1a/power-supply'; do p=/proc/device-tree/$spec; printf '%s = ' "$spec"; od -An -tx1 -v "$p" 2>/dev/null | tr -d ' \n'; echo; done
echo '=== DT: string props ==='
for spec in 'adc-keys/compatible' 'adc-keys/name' 'adc-keys/io-channel-names' 'adc-keys/home-key/label' 'adc-keys/home-key/name' 'led_control/compatible' 'led_control/status' 'led_control/name' 'led_control/pinctrl-names' 'i2c@ff200000/sensor@26/compatible' 'i2c@ff200000/sensor@26/status' 'i2c@ff200000/sensor@26/name' 'i2c@ffa00000/hynitron@1a/compatible' 'i2c@ffa00000/hynitron@1a/status' 'i2c@ffa00000/hynitron@1a/name'; do p=/proc/device-tree/$spec; printf '%s = ' "$spec"; tr '\000' ' ' < "$p" 2>/dev/null; echo; done
echo '=== DT: node listings ==='
for n in adc-keys adc-keys/home-key led_control i2c@ff200000/sensor@26 i2c@ffa00000/hynitron@1a i2c@ff200000/pmic@20/pwrkey; do echo "-- $n"; ls /proc/device-tree/$n 2>&1; done

echo '=== drivers (platform / i2c) ==='
ls /sys/bus/platform/drivers/ | grep -iE 'adc|led|key|rk805|pwr|rk808'
ls /sys/bus/i2c/drivers/ | grep -iE 'hyn|mir|rk808|rk8'
echo '=== platform dev: adc-keys ==='; ls /sys/bus/platform/devices/adc-keys/
echo '=== platform dev: led_control ==='; ls /sys/bus/platform/devices/led_control/
echo '=== led_control driver dir ==='; ls -l /sys/bus/platform/drivers/led_control/; ls /sys/bus/platform/drivers/led_control/led_control/ 2>&1
echo '=== led_control hall_down ==='; ls -l /sys/bus/platform/drivers/led_control/led_control/hall_down 2>&1; cat /sys/bus/platform/drivers/led_control/led_control/hall_down 2>&1
echo '=== i2c 1-001a (hyn_ts) ==='; ls /sys/bus/i2c/devices/1-001a/
echo '=== i2c 0-0026 (gsensor) ==='; ls /sys/bus/i2c/devices/0-0026/
echo '=== touchscreen tp_suspend ==='; ls -l /sys/kernel/touchscreen/ 2>&1; cat /sys/kernel/touchscreen/tp_suspend 2>&1; echo

echo '=== /proc/modules (filter) ==='; cat /proc/modules | grep -E 'fake_keys|gs_da267|hynitron_touch|rk817|rk805'
echo '=== module dirs ==='; ls /sys/module/gs_da267/drivers 2>/dev/null; cat /sys/module/gs_da267/parameters/dbg_level 2>/dev/null; ls /sys/module/hynitron_touch 2>/dev/null | tr '\n' ' '; echo
echo '=== /proc/interrupts (input/charger) ==='; grep -iE 'hyn|gsensor|rk805|rk817|adc' /proc/interrupts

echo '=== gsensor: /proc/gsensor ==='; ls -la /proc/gsensor/ 2>&1; cat /proc/gsensor/chip_id 2>&1; echo
echo '=== gsensor: /sys/kernel/gsensor ==='; ls -l /sys/kernel/gsensor/ 2>&1
for f in axis_data cali_data log_level primary_offset report_active report_frequency wake_enable x_threshold y_threshold z_threshold; do printf '%s: ' $f; cat /sys/kernel/gsensor/$f 2>/dev/null | head -c 200; echo; done
echo '=== gsensor input caps ==='; for i in 6 7 8; do echo "-- input$i $(cat /sys/class/input/input$i/name)"; for f in /sys/class/input/input$i/capabilities/*; do printf '%s: ' "$(basename $f)"; cat "$f"; done; done

echo '=== power_supply ==='; ls /sys/class/power_supply/
for f in online type status capacity voltage_now current_now health technology charge_type constant_charge_current_max; do for p in ac usb battery; do [ -f /sys/class/power_supply/$p/$f ] && echo "$p/$f = $(cat /sys/class/power_supply/$p/$f)"; done; done
echo '=== rk817_cur ==='; ls -l /sys/kernel/rk817_cur/ 2>&1; cat /sys/kernel/rk817_cur/charge_cur 2>&1; echo
echo '=== /tmp/.screen_state ==='; cat /tmp/.screen_state 2>&1; echo
echo '=== /data/cfg/sys_config.conf bright_time ==='; grep -i '^bright_time' /data/cfg/sys_config.conf 2>&1
echo '=== wakeup sources ==='; for w in /sys/class/wakeup/wakeup*; do n=$(cat $w/name 2>/dev/null); case "$n" in *led_control*|*rk805*|*hyn*|*gsensor*) echo "$w name=$n";; esac; done

echo '=== runtime input-event-daemon config (/data/cfg/input-event-daemon.conf) ==='; cat /data/cfg/input-event-daemon.conf 2>&1
echo '=== ps (input related) ==='; ps -eo pid,args 2>/dev/null | grep -vE 'ps -eo|grep' | grep -iE 'input-event|input_subsytem|hal-|gsor|screen' 
echo '=== fds: input-event-daemon ==='; pid=$(pidof input-event-daemon | awk '{print $1}'); echo pid=$pid; ls -l /proc/$pid/fd 2>/dev/null | grep -E 'input|event'
echo '=== fds: input_subsytem_monitor ==='; pid2=$(pidof input_subsytem_monitor); echo pid=$pid2; ls -l /proc/$pid2/fd 2>/dev/null | grep -E 'input|event'
echo '=== /dev/input/event* openers ==='; for p in /proc/[0-9]*; do pid=${p#/proc/}; for l in $p/fd/*; do t=$(readlink $l 2>/dev/null); case "$t" in /dev/input/event*) printf '%s %s -> %s\n' "$pid" "$(cat $p/comm 2>/dev/null)" "$t";; esac; done; done

echo '=== live dmesg ring: first line (说明 ring 已回绕) ==='; dmesg | sed -n '1p'
echo '=== live dmesg: gsensor runtime (wake/read) ==='; dmesg | grep -E '\[MIR3DA\].*(wake_enable=[01]|open_active_interrupt|close_interrupt|report_wakeup)|read gsensor raw data' | sed -n '1,40p'
echo '=== probe end ==='