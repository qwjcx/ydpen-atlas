#!/bin/sh
# L0-06 音频 只读探针 3：SoundPlayer/SoundRecord 进程 fd/maps + asoc debugfs + DT dai-link（只读）
for pid in 343 780; do
  echo "=== PID $pid ==="
  echo -n 'comm: '; cat /proc/$pid/comm 2>&1
  echo -n 'cmdline: '; tr '\0' ' ' < /proc/$pid/cmdline 2>&1; echo
  echo -n 'exe: '; readlink /proc/$pid/exe 2>&1
  echo -n 'Threads: '; grep -E 'Threads|VmRSS|PPid' /proc/$pid/status 2>&1 | tr '\n' ' '; echo
  echo '--- fd'; ls -l /proc/$pid/fd 2>&1 | sed 's/.*-> //' | sort | uniq -c | head -40
  echo '--- fd (full links)'; ls -l /proc/$pid/fd 2>&1 | grep -E 'snd|shm|sem|socket|pipe' | head -40
  echo '--- maps (unique paths)'; awk '{print $6}' /proc/$pid/maps 2>/dev/null | grep -E '^/' | sort -u | head -60
  echo '--- threads'; ls /proc/$pid/task 2>&1 | tr '\n' ' '; echo
done
echo '=== dmesg audio (ring now) ==='; dmesg | grep -iE 'rk817-codec|asoc|alsa|sai|pdm|i2s|sound|codec|audio' | head -80
echo '=== debugfs asoc components ==='; cat /sys/kernel/debug/asoc/components 2>&1 | head -30
echo '=== debugfs asoc dais ==='; cat /sys/kernel/debug/asoc/dais 2>&1 | head -30
echo '=== debugfs asoc card dir ==='; ls -R /sys/kernel/debug/asoc/ff800000.sai-rk817-hifi 2>&1 | head -40
echo '=== debugfs asoc dais detail ==='; for f in /sys/kernel/debug/asoc/ff800000.sai-rk817-hifi/dais/*/name /sys/kernel/debug/asoc/ff800000.sai-rk817-hifi/dais/*/playback /sys/kernel/debug/asoc/ff800000.sai-rk817-hifi/dais/*/capture; do [ -r $f ] && echo "--- $f" && cat $f 2>&1 | head -40; done 2>&1 | head -120
echo '=== clk_summary audio ==='; cat /sys/kernel/debug/clk/clk_summary 2>/dev/null | grep -iE 'sai|pdm|i2s|mclk|audio|codec' | head -20
echo '=== DT dai-link@0 ==='; ls /proc/device-tree/rk817-sound/simple-audio-card,dai-link@0/ 2>&1; for f in /proc/device-tree/rk817-sound/simple-audio-card,dai-link@0/*; do [ -f $f ] && echo "--- $f" && (tr -d '\0' < $f | head -c 200) && echo; done 2>&1
echo '=== DT dai-link@1 ==='; ls /proc/device-tree/rk817-sound/simple-audio-card,dai-link@1/ 2>&1; for f in /proc/device-tree/rk817-sound/simple-audio-card,dai-link@1/*; do [ -f $f ] && echo "--- $f" && (tr -d '\0' < $f | head -c 200) && echo; done 2>&1
echo '=== DT rk817 codec node ==='; ls /proc/device-tree/i2c@ff200000/pmic@20/codec 2>&1; for f in /proc/device-tree/i2c@ff200000/pmic@20/codec/*; do [ -f $f ] && echo "--- $f" && (tr -d '\0' < $f | head -c 300) && echo; done 2>&1 | head -60
echo '=== DT pdm props ==='; for f in /proc/device-tree/pdm@ff830000/*; do [ -f $f ] && echo "--- $f" && (tr -d '\0' < $f | head -c 200) && echo; done 2>&1 | head -60
echo '=== DT pmic@20 codec related props ==='; ls /proc/device-tree/i2c@ff200000/pmic@20 2>&1 | head -30