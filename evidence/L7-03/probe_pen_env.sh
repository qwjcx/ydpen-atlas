#!/bin/sh
# L7-03 read-only probe: scan running process environments for USE_* switch variables.
# Usage: ssh -i <key> -p 2222 root@<pen> 'sh -s' < probe_pen_env.sh
echo '== /proc/[0-9]*/environ: names only (values never printed)'
hit=0; total=0
for e in /proc/[0-9]*/environ; do
  [ -r "$e" ] || continue
  total=$((total+1))
  pid=${e#/proc/}; pid=${pid%/environ}
  m=$(tr '\0' '\n' < "$e" 2>/dev/null | grep -E '^USE_[A-Z0-9_]+=' | sed 's/=.*//' | sort -u | tr '\n' ',')
  if [ -n "$m" ]; then comm=$(cat /proc/$pid/comm 2>/dev/null); echo "pid=$pid comm=$comm vars=$m"; hit=$((hit+1)); fi
done
echo "processes_readable=$total processes_with_USE_vars=$hit"
echo '== pid1 env var names matching USE_|TEST|DEV_URL (names only)'
names=$(tr '\0' '\n' < /proc/1/environ 2>/dev/null | sed 's/=.*//' | grep -E 'USE_|TEST|DEV_URL' | sort -u | tr '\n' ' ')
echo "pid1_env_names_matched=[$names]"