#!/bin/sh
# L0-06 音频 只读探针 5：日志中的 PCM 打开路径/环境（只读）
echo '=== env of SoundPlayer/SoundRecord (full keys) ==='; for pid in 343 780; do echo "--- pid $pid"; tr '\0' '\n' < /proc/$pid/environ 2>/dev/null; done
echo '=== get_pcba_version resolve ==='; command -v get_pcba_version 2>&1; ls -la /usr/bin/get_pcba_version /sbin/get_pcba_version /bin/get_pcba_version 2>&1
echo '=== SoundPlayer log: hal-audio / Audio open / alsa is ==='; grep -nE 'hal-audio|Audio open|alsa is|snd_pcm|ASoC|rk817' /userdata/applog/SoundPlayer.log 2>/dev/null | head -25
echo '=== SoundRecord log: hal-audio / Audio open / alsa is ==='; grep -nE 'hal-audio|Audio open|alsa is|snd_pcm|ASoC|rk817|IS_DMIC|ADD_GAIN' /userdata/applog/SoundRecord.log 2>/dev/null | head -25
echo '=== SoundPlayer log head ==='; head -12 /userdata/applog/SoundPlayer.log 2>/dev/null
echo '=== SoundRecord log head ==='; head -12 /userdata/applog/SoundRecord.log 2>/dev/null
echo '=== guardian_run ps of audio wrappers ==='; ps -eo pid,ppid,args 2>/dev/null | grep -E 'runSound|SoundPlayer|SoundRecord' | grep -v grep