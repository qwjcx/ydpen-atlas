#!/bin/sh
# L0-06 音频 只读探针 8：音频守护进程映射库中的 ALSA/HAL 组件（只读）
echo '=== PID 343 SoundPlayer maps (audio-related) ==='; awk '{print $6}' /proc/343/maps 2>/dev/null | grep -E 'asound|ydhal|rockaa|alsa|vqefile|speex|youdao_.*lim|common_sound' | sort -u
echo '=== PID 780 SoundRecord maps (audio-related) ==='; awk '{print $6}' /proc/780/maps 2>/dev/null | grep -E 'asound|ydhal|rockaa|alsa|vqefile|speex|youdao_.*lim|common_sound|libyasr2' | sort -u
echo '=== /proc/343/maps total unique ==='; awk '{print $6}' /proc/343/maps 2>/dev/null | grep '^/' | sort -u | wc -l
echo '=== /proc/780/maps total unique ==='; awk '{print $6}' /proc/780/maps 2>/dev/null | grep '^/' | sort -u | wc -l
echo '=== SoundPlayer log: any open/play lines ==='; grep -nE 'playFile|playTts|playMedia|Audio open|hal-audio|soundplayer|SoundPlayer' /userdata/applog/SoundPlayer.log 2>/dev/null | head -15
echo '=== SoundRecord log: Audio open lines (all) ==='; grep -nE 'Audio open|hal-audio' /userdata/applog/SoundRecord.log 2>/dev/null | head -15
echo '=== /proc/343/sec? no; /proc/343/status Threads ==='; grep -E 'Threads|VmRSS' /proc/343/status /proc/780/status 2>&1
echo '=== dev/shm sem list ==='; ls /dev/shm 2>&1