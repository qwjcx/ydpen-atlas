#!/bin/sh
# L0-10 extra read-only probe: /dev nodes, typec/extcon/udc, misc dev numbers, sound cards, partitions.
echo '## dev_nodes'
ls /dev | tr '\n' ' '; echo
echo '## dev_dri_snd_input'
ls /dev/dri /dev/snd /dev/input 2>/dev/null | tr '\n' ' '; echo
echo '## tcpc'
ls /sys/class/tcpc/type_c_port0 2>/dev/null | tr '\n' ' '; echo
for f in name power_role data_role port_type; do [ -f /sys/class/tcpc/type_c_port0/$f ] && echo "$f=$(cat /sys/class/tcpc/type_c_port0/$f)"; done
echo '## extcon'
for e in /sys/class/extcon/*; do [ -d "$e" ] && echo "$(basename $e) name=$(cat $e/name 2>/dev/null)"; done
echo '## udc'
for u in /sys/class/udc/*; do [ -d "$u" ] && echo "$(basename $u) state=$(cat $u/state 2>/dev/null)"; done
echo '## android_usb_files'
ls /sys/class/android_usb/android0 2>/dev/null | tr '\n' ' '; echo
echo '## misc_dev'
for x in /sys/class/misc/rga /sys/class/misc/vendor_storage /sys/class/misc/rfkill /sys/class/misc/hw_random /sys/class/mpp_class/mpp_service /sys/class/drm/card0 /sys/class/drm/card1 /sys/class/watchdog/watchdog0 /sys/class/rtc/rtc0 /sys/class/backlight/backlight; do [ -e "$x/dev" ] && echo "$x dev=$(cat $x/dev)"; done
echo '## sound_cards'
cat /proc/asound/cards 2>/dev/null
echo '## sound_pcm'
cat /proc/asound/pcm 2>/dev/null | head -n 8
echo '## partitions'
cat /proc/partitions
echo '## regs'
ls /sys/class/regulator | wc -l
echo '## top_dt_count'
ls /proc/device-tree | wc -l
echo '## leds'
for l in /sys/class/leds/*; do echo "$(basename $l) trigger=$(cat $l/trigger 2>/dev/null)"; done
