#!/bin/sh
# L0-06 音频 只读探针 1：ALSA 卡/设备/驱动/dmesg/配置（只读，不改系统）
echo '=== date/uname ==='; date; uname -a; uptime
echo '=== /proc/asound/cards ==='; cat /proc/asound/cards 2>&1
echo '=== /proc/asound/pcm ==='; cat /proc/asound/pcm 2>&1
echo '=== /proc/asound/devices ==='; cat /proc/asound/devices 2>&1
echo '=== /proc/asound/version ==='; cat /proc/asound/version 2>&1
echo '=== /proc/asound/modules ==='; cat /proc/asound/modules 2>&1
echo '=== ls /proc/asound ==='; ls -la /proc/asound 2>&1
echo '=== ls /proc/asound/card0 ==='; ls -la /proc/asound/card0 2>&1
echo '=== /proc/asound/card0/id ==='; cat /proc/asound/card0/id 2>&1
echo '=== /dev/snd ==='; ls -la /dev/snd 2>&1
echo '=== /sys/class/sound ==='; for d in /sys/class/sound/*; do echo "$d -> $(readlink -f $d 2>/dev/null)"; done 2>&1
echo '=== platform devices (audio) ==='; ls /sys/bus/platform/devices/ 2>&1 | grep -iE 'sai|i2s|rk817|codec|sound|acodec|aud'
echo '=== platform drivers (audio) ==='; ls /sys/bus/platform/drivers/ 2>&1 | grep -iE 'sai|i2s|rk817|codec|sound|acodec'
echo '=== /proc/modules audio ==='; grep -iE 'snd|codec|rk817' /proc/modules 2>&1
echo '=== /sys/module audio ==='; ls -d /sys/module/*snd* /sys/module/*rk817* /sys/module/*codec* /sys/module/*sai* 2>/dev/null
echo '=== tools ==='; for t in aplay arecord amixer alsactl tinymix tinypcminfo aplaymidi speaker-test; do p=$(which $t 2>/dev/null); echo "$t=${p:-absent}"; done
echo '=== dmesg audio ==='; dmesg 2>&1 | grep -iE 'asoc|alsa|snd|rk817-codec|codec|sai-|sai |i2s|dai|sound|audio|card' | head -120
echo '=== asound.conf ==='; ls -la /etc/asound.conf 2>&1; cat /etc/asound.conf 2>&1
echo '=== mounts asound ==='; grep -i asound /proc/mounts 2>&1; grep -i asound /proc/self/mountinfo 2>&1 | head -5
echo '=== asound.state size ==='; ls -la /etc/asound.state 2>&1; head -c 600 /etc/asound.state 2>&1; echo
echo '=== hal audio config (head) ==='; ls -la /usr/configs/youdao_hal_audio_config.json 2>&1; head -c 3000 /usr/configs/youdao_hal_audio_config.json 2>&1; echo
echo '=== /dev/shm sound sems ==='; ls -la /dev/shm 2>&1 | grep -iE 'sound|record|player|sem\\.' | head -40
echo '=== /proc/device-tree audio nodes ==='; find /proc/device-tree -maxdepth 3 \( -iname '*sound*' -o -iname '*sai*' -o -iname '*i2s*' -o -iname '*rk817*' -o -iname '*codec*' -o -iname '*acodec*' \) 2>/dev/null | head -40