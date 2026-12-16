#!/bin/sh
# L6-08 pen probe (read-only): processes, threads, mapped engine libs, shm/sem
echo '== candidate processes =='
ps w 2>/dev/null | grep -E 'miniapp|SoundRecord|SoundPlayer|ResourceManager' | grep -v grep
PIDS=''
for nm in miniapp SoundRecord SoundPlayer ResourceManager; do
  for p in $(ls /proc 2>/dev/null | grep -E '^[0-9]+$'); do
    c=$(cat /proc/$p/comm 2>/dev/null)
    e=$(readlink /proc/$p/exe 2>/dev/null)
    case "$e" in *"$nm"|*/"$nm") PIDS="$PIDS $p";; esac
    [ "$c" = "$nm" ] && PIDS="$PIDS $p"
  done
done
PIDS=$(echo $PIDS | tr ' ' '\n' | sort -un | tr '\n' ' ')
echo "PIDS=[$PIDS]"
for p in $PIDS; do
  echo "===== PID $p"
  printf 'comm=%s\n' "$(cat /proc/$p/comm 2>/dev/null)"
  printf 'exe=%s\n' "$(readlink /proc/$p/exe 2>/dev/null)"
  printf 'cmdline=%s\n' "$(tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null)"
  nt=$(ls /proc/$p/task 2>/dev/null | wc -l); echo "threads=$nt"
  echo -n 'thread_names: '
  for t in /proc/$p/task/*; do echo -n "$(cat $t/comm 2>/dev/null) "; done; echo
  echo 'mapped_engine_libs (maps-line counts):'
  for lib in librknnrt.so librknn_api.so libyocr.so libYoudaoStitch.so libyasr2.so libytts.so libvhumanoffline.so libmini-llm.so libmini-nmt.so libqwen2translate.so libyddal_base_nmt.so libyddal_base_dict.so libfuzzy_search.so libyddal_base_ipc.so libyddal_common_soundrecord.so libyddal_common_soundplayer.so libncnn.so libyoudao_afe_lim.so libbf.so; do
    n=$(grep -c "$lib" /proc/$p/maps 2>/dev/null)
    [ "$n" != "0" ] && [ -n "$n" ] && echo "  $lib $n"
  done
  echo 'rknn map paths:'
  grep -E 'librknn' /proc/$p/maps 2>/dev/null | awk '{print $6}' | sort -u | head -6
  echo 'fd config/model opens:'
  for fd in /proc/$p/fd/*; do t=$(readlink "$fd" 2>/dev/null); case "$t" in *conf*|*cfg*|*model*|*npz*|*rknn*|*tokenizer*|*tts.bin*|*localdict*|*asr/*|*tts/*|*ocr/*|*nmt/*|*vhuman/*) echo "  $t";; esac; done | sort -u | head -30
done
echo '===== /proc/sysvipc/shm (header + rows)'
cat /proc/sysvipc/shm 2>/dev/null | head -20
echo '===== /dev/shm sem entries'
ls -la /dev/shm 2>/dev/null | head -30
echo '===== /userdata/shm'
ls -la /userdata/shm 2>/dev/null | head -20