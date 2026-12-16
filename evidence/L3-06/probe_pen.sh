#!/bin/sh
# read-only probe: audio/ffmpeg libs mapped by the two daemons (match /proc/*/cmdline)
for pid in $(ls /proc | grep -E '^[0-9]+$'); do
  cmd=$(tr '\0' ' ' < /proc/$pid/cmdline 2>/dev/null)
  case "$cmd" in
    */output/SoundPlayer*|*/output/SoundRecord*)
      echo "==== PID $pid cmd=$cmd"
      grep -E 'libasound|libspeex|libFLAC|libav(codec|format|util|filter|device|resample)|libsw(resample|scale)|libopus|libvorbis|libogg|libytts|librockaa|librkaudio|libyoudao_(afe|player)_lim|libbf\.so|libydhal_devices|libsndfile|libmp3lame|libmpg123|libsox|libfaad|libsbc|libpulse' /proc/$pid/maps 2>/dev/null | awk '{print $6}' | sort -u
      echo '--- snd fd ---'
      ls -l /proc/$pid/fd 2>/dev/null | grep -E '/dev/snd|pcm' | head -5
      ;;
  esac
done
echo '==== asound pcm'
cat /proc/asound/pcm 2>/dev/null | head -10
echo '==== asound sub0 status'
for s in /proc/asound/card0/pcm*/sub0/status; do echo "$s: $(cat $s 2>/dev/null)"; done
