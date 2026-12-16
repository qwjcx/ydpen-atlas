#!/system/bin/sh
echo '=== uname'; uname -a
echo '=== cmdline'; cat /proc/cmdline
echo '=== dev fb and dri'; ls -l /dev/fb* /dev/dri 2>&1
echo '=== sys class graphics'; ls -l /sys/class/graphics 2>&1
echo '=== sys class backlight'; ls -l /sys/class/backlight 2>&1
for d in /sys/class/backlight/*; do echo "-- $d"; for f in brightness max_brightness actual_brightness type power/type device/name device/uevent; do [ -f "$d/$f" ] && echo "$f=$(cat $d/$f 2>&1 | tr '\n' ' ')"; done; echo "real=$(readlink -f $d/device 2>&1)"; echo "device_files=$(ls $d/device 2>&1 | tr '\n' ' ')"; done
echo '=== sys class drm'; for d in /sys/class/drm/*; do echo "$d -> $(readlink -f $d 2>&1)"; done
for c in /sys/class/drm/card0-DSI-1; do for f in status enabled modes dpms; do echo "$c/$f=$(cat $c/$f 2>&1 | tr '\n' ' ')"; done; echo "edid_bytes=$(wc -c < $c/edid 2>&1)"; done
echo '=== card0 uevent'; cat /sys/class/drm/card0/device/uevent 2>&1 | head -40
echo '=== drm version'; cat /sys/class/drm/version 2>&1
echo '=== debugfs dri'; ls /sys/kernel/debug/dri 2>&1
for f in /sys/kernel/debug/dri/0/name /sys/kernel/debug/dri/0/clients /sys/kernel/debug/dri/0/framebuffer; do [ -f $f ] && { echo "-- $f"; head -25 $f; }; done
echo '=== proc fb'; cat /proc/fb 2>&1
echo '=== input devices'; cat /proc/bus/input/devices
echo '=== dev input'; ls -l /dev/input 2>&1; echo '--- by-path'; ls -l /dev/input/by-path 2>&1; echo '--- by-id'; ls -l /dev/input/by-id 2>&1
echo '=== evdev4 sysfs'; for f in name phys uniq id/bustype id/vendor id/product id/version dev capabilities/ev capabilities/abs capabilities/key capabilities/prop; do echo "$f=$(cat /sys/class/input/input4/$f 2>&1 | tr '\n' ' ')"; done
echo '=== input4 uevent'; cat /sys/class/input/input4/uevent 2>&1
echo '=== normalize name map'; for i in /sys/class/input/input*; do echo "$i name=$(cat $i/name 2>&1)"; done
echo '=== i2c 1-001a'; ls /sys/bus/i2c/devices/1-001a 2>&1; echo "driver=$(readlink /sys/bus/i2c/devices/1-001a/driver 2>&1)"; echo "name=$(cat /sys/bus/i2c/devices/1-001a/name 2>&1)"; echo "modalias=$(cat /sys/bus/i2c/devices/1-001a/modalias 2>&1)"
echo '=== hyn custom attrs'; for f in /sys/bus/i2c/devices/1-001a/*; do case "$f" in */of_node|*/power|*/driver|*/subsystem|*/supplier*|*/uevent|*/name|*/modalias) ;; *) [ -f "$f" ] && echo "$f": $(head -c 200 "$f" 2>&1 | tr '\n' ' ');; esac; done
echo '=== input event daemon conf'; cat /etc/input-event-daemon.conf 2>&1 | head -40
echo '=== init S99'; head -60 /etc/init.d/S99input-event-daemon 2>&1
echo '=== leds'; ls /sys/class/leds 2>&1
echo '=== backlight raw files'; for f in /sys/class/backlight/*/*; do [ -f $f ] && echo "$f=$(head -c 100 $f 2>&1 | tr '\n' ' ')"; done
echo '=== pwm'; ls /sys/class/pwm 2>&1; ls /sys/class/pwm/pwmchip* 2>&1
echo '=== dt base'; ls /proc/device-tree 2>&1 | head -50
echo '=== dt backlight'; ls /proc/device-tree/backlight 2>&1; tr -d '\0' < /proc/device-tree/backlight/compatible 2>&1; echo; for f in /proc/device-tree/backlight/*; do case $f in *compatible|*name|*status) echo "$f=$(tr -d '\0' < $f 2>&1)";; *) echo "$f: $(od -An -tx1 -v $f 2>&1 | tr '\n' ' ' | head -c 200)";; esac; done
echo '=== dt dsi'; ls /proc/device-tree/dsi@ffb10000 2>&1; for f in compatible status panel@0/compatible panel@0/status; do echo "$f=$(tr -d '\0' < /proc/device-tree/dsi@ffb10000/$f 2>&1)"; done
echo '=== dt i2c1 hyn'; ls /proc/device-tree/i2c@ffa00000 2>&1 | head -30
echo '=== fd users'; for p in /proc/[0-9]*; do pid=${p#/proc/}; for fd in $p/fd/*; do t=$(readlink $fd 2>/dev/null); case "$t" in /dev/dri/*|/dev/input/event*|/dev/fb*) echo "$pid $(cat $p/comm 2>/dev/null) -> $t";; esac; done; done 2>/dev/null | sort -u | head -60
echo '=== done'