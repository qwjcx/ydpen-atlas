echo '=== backlight DT levels'; wc -c /sys/firmware/devicetree/base/backlight/brightness-levels 2>&1; od -An -tu4 -N 64 /sys/firmware/devicetree/base/backlight/brightness-levels 2>&1 | head -4; od -An -tx1 -N 8 /sys/firmware/devicetree/base/backlight/default-brightness-level 2>&1; od -An -tx1 -N 16 /sys/firmware/devicetree/base/backlight/pwms 2>&1
echo '=== dri summary'; head -60 /sys/kernel/debug/dri/0/summary 2>&1
echo '=== dri state head'; head -25 /sys/kernel/debug/dri/0/state 2>&1
echo '=== pwm debug'; head -20 /sys/kernel/debug/pwm 2>&1
echo '=== which screen_switch'; ls -l /usr/bin/screen_switch /usr/bin/screen_switch_drmmode /usr/bin/hal-screen /usr/bin/screen_onoff /usr/bin/input-event-daemon 2>&1
echo '=== interrupts hyn'; grep -iE 'hyn|i2c-1|ffa00000' /proc/interrupts 2>&1 | head -10
echo '=== event4 device link'; readlink -f /sys/class/input/event4/device 2>&1; cat /sys/class/input/event4/device/name 2>&1
echo '=== active screen state'; cat /tmp/screen_status 2>&1; ls -l /tmp/.screen_state /tmp/brightness 2>&1
echo '=== dri crtc'; ls /sys/kernel/debug/dri/0/crtc-0 2>&1; ls /sys/kernel/debug/dri/0/DSI-1 2>&1
echo '=== regulator lcd'; for r in vcc_lcd_tp vccio_lcd; do d=/sys/class/regulator; grep -l "$r" /sys/class/regulator/*/name 2>/dev/null | head -2; done; for d in /sys/class/regulator/*; do n=$(cat $d/name 2>/dev/null); case "$n" in *lcd*) echo "$d $n state=$(cat $d/state 2>&1) use=$(cat $d/num_users 2>&1)";; esac; done
echo '=== done'