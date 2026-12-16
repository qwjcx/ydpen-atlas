#!/bin/sh
# L2-03：guardian_run 与 run* 壳进程的 status / starttime / environ / 0-2 fd（只读）
for p in $(ps -eo pid,args | grep -E 'guardian_run|/usr/bin/run' | grep -v grep | awk '{print $1}'); do
  echo "===== pid=$p"
  echo '-- cmdline'; tr '\0' ' ' < /proc/$p/cmdline; echo
  echo '-- exe'; readlink /proc/$p/exe
  echo '-- status'; grep -E '^(Name|Uid|Gid|CapEff)' /proc/$p/status
  echo '-- starttime_ticks'; awk '{print $22}' /proc/$p/stat
  echo '-- fd0/1/2'; readlink /proc/$p/fd/0; readlink /proc/$p/fd/1; readlink /proc/$p/fd/2
  echo '-- environ'; tr '\0' '\n' < /proc/$p/environ | sed -E 's/MEB0[A-Za-z0-9_-]+/MEB0.../g'
done
echo '(end)'