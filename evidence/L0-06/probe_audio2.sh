#!/bin/sh
# L0-06 音频 只读探针 2：进程/设备占用/DT/混音器（只读）
echo '=== dmesg check ==='; dmesg 2>&1 | head -3; echo "lines=$(dmesg 2>/dev/null | wc -l)"; cat /proc/sys/kernel/dmesg_restrict 2>&1
echo '=== aplay -l ==='; aplay -l 2>&1
echo '=== arecord -l ==='; arecord -l 2>&1
echo '=== amixer -c 0 scontrols ==='; amixer -c 0 scontrols 2>&1 | head -60
echo '=== amixer -c 0 contents ==='; amixer -c 0 contents 2>&1 | head -220
echo '=== ps audio ==='; ps -ef 2>/dev/null | grep -iE 'sound|audio|record|player|alsa|pulse|rockaa|hal' | grep -v grep
echo '=== ps all (pid/args) ==='; ps -eo pid,ppid,user,args 2>/dev/null | head -80
echo '=== /proc/asound hw_params ==='; for d in pcm0p pcm0c pcm1c; do for s in /proc/asound/card0/$d/sub*; do echo "--- $s"; cat $s/hw_params 2>&1; head -20 $s/status 2>&1; done; done
echo '=== DT top audio names ==='; ls /proc/device-tree | grep -iE 'sound|sai|i2s|pdm|codec|rk817|audio|acodec' 2>&1
echo '=== DT rk817-sound props ==='; for f in /proc/device-tree/rk817-sound/*; do echo "--- $f"; (tr -d '\0' < $f 2>/dev/null | head -c 300); echo; done 2>&1 | head -120
echo '=== DT sai props ==='; for n in /proc/device-tree/*sai*; do echo "### $n"; ls $n 2>&1; for f in $n/*; do [ -f $f ] && echo "--- $f" && (tr -d '\0' < $f | head -c 200) && echo; done; done 2>&1 | head -150
echo '=== DT pdm props ==='; for n in /proc/device-tree/*pdm*; do echo "### $n"; ls $n 2>&1 | head -20; done 2>&1 | head -60
echo '=== platform device links ==='; for n in rk817-sound rk817-codec ff800000.sai ff830000.pdm; do echo "### $n"; ls -la /sys/bus/platform/devices/$n 2>&1 | head -12; echo "driver -> $(readlink /sys/bus/platform/devices/$n/driver 2>/dev/null)"; echo "of_node -> $(readlink /sys/bus/platform/devices/$n/of_node 2>/dev/null)"; done
echo '=== platform drivers audio binds ==='; for d in rockchip-sai rk817-codec rk-multicodecs; do echo "### $d"; ls -la /sys/bus/platform/drivers/$d 2>&1 | head -20; done
echo '=== debugfs asoc ==='; ls /sys/kernel/debug/asoc 2>&1 | head -20; ls /sys/kernel/debug/clk 2>&1 | head -3
echo '=== /dev/shm all ==='; ls -la /dev/shm 2>&1 | head -30
echo '=== /proc/meminfo sound? ==='; ls /proc/asound/card0/pcm0p/sub0 2>&1