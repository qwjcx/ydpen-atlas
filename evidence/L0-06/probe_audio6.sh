#!/bin/sh
# L0-06 音频 只读探针 6：DT 数值属性 / sysfs 属性清单（只读）
odx() { od -An -tx1 "$1" 2>/dev/null | tr -d ' \n'; }
echo '=== DT rk817-sound nodes full tree ==='; find /proc/device-tree/rk817-sound -print 2>/dev/null | head -40
echo '=== dai-link@0 codec/cpu phandles ==='; for f in codec cpu; do printf '%s@0: ' $f; odx /proc/device-tree/rk817-sound/simple-audio-card,dai-link@0/$f; echo; printf '%s@1: ' $f; odx /proc/device-tree/rk817-sound/simple-audio-card,dai-link@1/$f; echo; done
echo '=== rk817-codec DT numeric ==='; for f in hp-volume spk-volume spk-mute-delay-ms spk-fs-mode-delay-us assigned-clock-rates '#sound-dai-cells'; do printf '%s: ' "$f"; odx "/proc/device-tree/i2c@ff200000/pmic@20/codec/$f"; echo; done
echo '=== rk817-codec DT strings ==='; for f in compatible status pinctrl-names clock-names name; do printf '%s: ' "$f"; tr -d '\0' < "/proc/device-tree/i2c@ff200000/pmic@20/codec/$f" 2>/dev/null; echo; done
echo '=== sai/pdm DT numeric ==='; for f in reg '#sound-dai-cells' 'rockchip,path-map'; do printf 'pdm %s: ' "$f"; odx "/proc/device-tree/pdm@ff830000/$f"; echo; done; printf 'sai reg: '; odx '/proc/device-tree/sai@ff800000/reg'; echo; printf 'sai #sound-dai-cells: '; odx '/proc/device-tree/sai@ff800000/#sound-dai-cells'; echo
echo '=== sysfs sound dirs ==='; ls -la /sys/devices/platform/rk817-sound/ 2>&1; echo '--- sound/card0'; ls -la /sys/devices/platform/rk817-sound/sound/card0/ 2>&1 | head -30
echo '=== sysfs rk817-codec ==='; ls -la /sys/devices/platform/ff200000.i2c/i2c-0/0-0020/rk817-codec/ 2>&1 | head -20; echo '--- driver dir'; ls -la /sys/bus/platform/drivers/rk817-codec/ 2>&1 | head; 
echo '=== sysfs ff800000.sai ==='; ls -la /sys/devices/platform/ff800000.sai/ 2>&1 | head -25; echo '--- ff830000.pdm'; ls -la /sys/devices/platform/ff830000.pdm/ 2>&1 | head -25
echo '=== module params ==='; for m in snd_soc_rk817 snd_soc_core snd_pcm snd_soc_simple_card; do echo "--- /sys/module/$m"; ls /sys/module/$m 2>&1 | head -8; ls /sys/module/$m/parameters 2>/dev/null | head -10; done
echo '=== /sys/module snd* ... simple ==='; ls -d /sys/module/*simple* /sys/module/*snd* /sys/module/*pdm* /sys/module/*sai* 2>/dev/null | head -30
echo '=== i2c 0-0020 rk817 mfd dir ==='; ls /sys/bus/i2c/devices/0-0020/ 2>&1 | head -40
echo '=== /sys/kernel/debug/gpio (audio pins) ==='; cat /sys/kernel/debug/gpio 2>/dev/null | grep -iE 'speaker|spk|hp|mic|codec|rk817' | head -20