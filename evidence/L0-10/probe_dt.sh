#!/bin/sh
# L0-10 read-only probe: device tree, bus bindings, drivers, classes, key sysfs, dmesg excerpt.
# Run: Get-Content -Raw probe_dt.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s"
echo '## uname'
uname -a
echo '## dt_root'
printf 'model='; tr '\0' ' ' < /proc/device-tree/model 2>/dev/null; echo
printf 'compatible='; tr '\0' ' ' < /proc/device-tree/compatible 2>/dev/null; echo
echo '## dt_aliases'
for a in /proc/device-tree/aliases/*; do [ -f "$a" ] && { printf '%s=' "$(basename "$a")"; tr '\0' ' ' < "$a"; echo; }; done
echo '## dt_chosen_bootargs'
printf 'bootargs='; tr '\0' ' ' < /proc/device-tree/chosen/bootargs 2>/dev/null; echo
echo '## dt_reserved_memory'
ls /proc/device-tree/reserved-memory 2>/dev/null | tr '\n' ' '; echo
echo '## dt_nodes'
echo 'PATH|COMPATIBLE|STATUS|REG_HEX'
find -L /proc/device-tree/ -name compatible 2>/dev/null | LC_ALL=C sort | while read p; do
  d=$(dirname "$p")
  c=$(tr '\0' ';' < "$p" | sed 's/;$//')
  st=''
  [ -f "$d/status" ] && st=$(tr -d '\0' < "$d/status")
  reg=''
  [ -f "$d/reg" ] && reg=$(od -An -tx1 "$d/reg" 2>/dev/null | tr -d ' \n')
  echo "$d|$c|$st|$reg"
done
echo '## bus_devices'
echo 'BUS|DEVICE|DRIVER|MODALIAS|OF_NODE'
for b in /sys/bus/*; do
  bn=$(basename "$b")
  for d in "$b"/devices/*; do
    [ -e "$d" ] || continue
    n=$(basename "$d")
    drv=''
    [ -e "$d/driver" ] && drv=$(basename "$(readlink -f "$d/driver" 2>/dev/null)")
    ma=''
    [ -f "$d/modalias" ] && ma=$(cat "$d/modalias" 2>/dev/null | tr -d '\0')
    of=''
    if [ -e "$d/of_node" ]; then
      of=$(readlink -f "$d/of_node" 2>/dev/null)
      of=$(echo "$of" | sed 's#.*/firmware/devicetree/base##')
    fi
    echo "$bn|$n|$drv|$ma|$of"
  done
done
echo '## bus_drivers'
echo 'BUS|DRIVER|BOUND_DEVICES'
for b in /sys/bus/*/drivers; do
  bus=$(basename "$(dirname "$b")")
  for dr in "$b"/*; do
    [ -d "$dr" ] || continue
    n=$(basename "$dr")
    devs=''
    for x in "$dr"/*; do [ -L "$x" ] && [ "$(basename "$x")" != "module" ] && devs="$devs $(basename "$x")"; done
    echo "$bus|$n|$devs"
  done
done
echo '## classes'
for c in /sys/class/*; do
  cn=$(basename "$c")
  items=$(ls "$c" 2>/dev/null | tr '\n' ' ')
  echo "CLASS|$cn|$items"
done
echo '## key_sysfs'
show(){ for f in $1; do [ -e "$f" ] && { printf '%s=' "$f"; cat "$f" 2>/dev/null | tr '\n' ' '; echo; }; done; }
show '/sys/class/backlight/*/max_brightness /sys/class/backlight/*/brightness /sys/class/backlight/*/actual_brightness'
show '/sys/class/leds/*/max_brightness /sys/class/leds/*/brightness /sys/class/leds/*/trigger'
for t in /sys/class/thermal/thermal_zone*; do [ -d "$t" ] && { printf '%s=' "$t"; printf 'type=%s temp=%s ' "$(cat $t/type 2>/dev/null)" "$(cat $t/temp 2>/dev/null)"; echo; }; done
echo '-- rtc --'
for r in /sys/class/rtc/rtc*; do [ -d "$r" ] && echo "$r name=$(cat $r/name 2>/dev/null)"; done
echo '-- watchdog --'
for w in /sys/class/watchdog/watchdog*; do [ -d "$w" ] && echo "$w identity=$(cat $w/identity 2>/dev/null) state=$(cat $w/state 2>/dev/null) timeout=$(cat $w/timeout 2>/dev/null) nowayout=$(cat $w/nowayout 2>/dev/null)"; done
echo '-- gpiochip --'
for g in /sys/class/gpio/gpiochip*; do [ -d "$g" ] && echo "$(basename $g) label=$(cat $g/label 2>/dev/null) base=$(cat $g/base 2>/dev/null) ngpio=$(cat $g/ngpio 2>/dev/null)"; done
echo '-- input --'
for i in /sys/class/input/input*; do [ -d "$i" ] && echo "$(basename $i) name=$(cat $i/name 2>/dev/null)"; done
echo '-- power_supply --'
for p in /sys/class/power_supply/*; do [ -d "$p" ] && echo "$(basename $p) type=$(cat $p/type 2>/dev/null) status=$(cat $p/status 2>/dev/null) capacity=$(cat $p/capacity 2>/dev/null) present=$(cat $p/present 2>/dev/null) online=$(cat $p/online 2>/dev/null)"; done
echo '-- net --'
for n in /sys/class/net/*; do [ -e "$n" ] && echo "$(basename $n) type=$(cat $n/type 2>/dev/null) operstate=$(cat $n/operstate 2>/dev/null)"; done
echo '-- rfkill --'
for r in /sys/class/rfkill/rfkill*; do [ -d "$r" ] && echo "$(basename $r) name=$(cat $r/name 2>/dev/null) type=$(cat $r/type 2>/dev/null) soft=$(cat $r/soft 2>/dev/null) hard=$(cat $r/hard 2>/dev/null)"; done
echo '-- sound --'
ls /sys/class/sound 2>/dev/null | tr '\n' ' '; echo
echo '-- drm --'
for d in /sys/class/drm/*; do [ -e "$d" ] && [ -f "$d/status" ] && echo "$(basename $d) status=$(cat $d/status 2>/dev/null)"; done
echo '-- pwm --'
ls /sys/class/pwm 2>/dev/null | tr '\n' ' '; echo
echo '-- extcon --'
ls /sys/class/extcon 2>/dev/null | tr '\n' ' '; echo
echo '-- wifi class --'
ls /sys/class/rkwifi /sys/class/bes2600_chrdev 2>/dev/null | tr '\n' ' '; echo
echo '## checksums'
wc -l /proc/modules /proc/devices
sha256sum /proc/device-tree/model 2>/dev/null
