echo '=== i2c 1-001a full listing'; ls -la /sys/bus/i2c/devices/1-001a/ 2>&1
echo '=== find hyn in sys'; find /sys -maxdepth 5 -iname '*hyn*' 2>/dev/null | head -40
echo '=== module hynitron_touch'; ls -la /sys/module/hynitron_touch 2>&1; ls /sys/module/hynitron_touch/parameters 2>&1; for p in /sys/module/hynitron_touch/parameters/*; do echo "$p=$(cat $p 2>&1)"; done; ls /sys/module/hynitron_touch/holders 2>&1
echo '=== input4/event4 dev'; echo "event4 dev=$(cat /sys/class/input/event4/dev 2>&1)"; echo "input4 dev=$(cat /sys/class/input/input4/dev 2>&1)"
echo '=== debug touchscreen'; ls -la /sys/kernel/debug/touchscreen 2>&1; for f in /sys/kernel/debug/touchscreen/*; do echo "$f=$(head -c 200 $f 2>&1 | tr '\n' ' ')"; done 2>/dev/null
echo '=== debug dri full'; ls -la /sys/kernel/debug/dri/0 2>&1
echo '=== debug dri framebuffer count'; grep -c '^framebuffer' /sys/kernel/debug/dri/0/framebuffer 2>&1; grep -E '^framebuffer|allocated by|size=|format=' /sys/kernel/debug/dri/0/framebuffer 2>&1 | head -40
echo '=== DT hyn node props'
for f in compatible status reg interrupt-parent interrupts hynitron,irq-gpio hynitron,reset-gpio hynitron,pwr-gpio hynitron,max-touch-number hynitron,display-coords hynitron,have-key hynitron,key-number pinctrl-0 pinctrl-names; do p="/proc/device-tree/i2c@ffa00000/hynitron@1a/$f"; if [ -e "$p" ]; then echo "$f: $(od -An -tx1 -v $p 2>&1 | tr '\n' ' ')"; fi; done
echo '=== DT hyn strings'; for f in compatible status; do echo "$f=$(tr -d '\0' < /proc/device-tree/i2c@ffa00000/hynitron@1a/$f 2>&1)"; done
echo '=== DT panel@0 listing'; ls /proc/device-tree/dsi@ffb10000/panel@0 2>&1
echo '=== DT panel props'; for f in compatible reg width-mm height-mm panel-exit-reset panel-init-sequence reset-gpios enable-gpios power-supply backlight dsi,lanes dsi,format dsi,flags rockchip,lane-rate rockchip,force-attached; do p="/proc/device-tree/dsi@ffb10000/panel@0/$f"; if [ -e "$p" ]; then echo "$f: $(od -An -tx1 -v $p 2>&1 | tr '\n' ' ' | head -c 260)"; fi; done
echo '=== DT dsi props'; for f in rockchip,lane-rate status; do p="/proc/device-tree/dsi@ffb10000/$f"; [ -e "$p" ] && echo "$f: $(od -An -tx1 -v $p 2>&1 | tr '\n' ' ')"; done
echo '=== DT backlight brightness-levels count'; python3 -c "import os; d=open('/proc/device-tree/backlight/brightness-levels','rb').read(); import struct; print('bytes',len(d),'entries',len(d)//4,'first',struct.unpack('>'+'I'*(len(d)//4), d)[:8],'last',struct.unpack('>'+'I'*(len(d)//4), d)[-3:])" 2>&1
echo '=== DT backlight default'; python3 -c "import struct; d=open('/proc/device-tree/backlight/default-brightness-level','rb').read(); print(struct.unpack('>I',d)[0])" 2>&1
echo '=== pwm chip'; echo "npwm=$(cat /sys/class/pwm/pwmchip0/npwm 2>&1)"; cat /sys/class/pwm/pwmchip0/device/uevent 2>&1; readlink -f /sys/class/pwm/pwmchip0/device 2>&1; cat /sys/class/pwm/pwmchip0/device/of_node/compatible 2>&1 | tr -d '\0'; echo
echo '=== DT vop'; for f in compatible status; do echo "$f=$(tr -d '\0' < /proc/device-tree/vop@ff400000/$f 2>&1)"; done; ls /proc/device-tree/vop@ff400000 2>&1 | head -30
echo '=== DT display-subsystem'; cat /proc/device-tree/display-subsystem/compatible 2>&1 | tr -d '\0'; echo
echo '=== DT chosen bootargs'; tr -d '\0' < /proc/device-tree/chosen/bootargs 2>&1; echo
echo '=== ps'; ps -eo pid,user,comm,args 2>/dev/null | grep -E 'miniapp|input-event|hal-screen|weston|guardian' | grep -v grep | head -20
echo '=== done'