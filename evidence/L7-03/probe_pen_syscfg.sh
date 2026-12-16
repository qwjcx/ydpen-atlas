#!/bin/sh
# L7-03 read-only probe: list sys_config.conf / debug.cfg keys (values masked).
# Usage: ssh -i <key> -p 2222 root@<pen> 'sh -s' < probe_pen_syscfg.sh
for f in /data/cfg/sys_config.conf /userdata/cfg/sys_config.conf /data/cfg/debug.cfg; do
  echo "== $f"
  if [ -f "$f" ]; then
    echo "bytes=$(wc -c < "$f")"
    echo '-- keys (value masked):'
    tr ';' '\n' < "$f" | sed -E 's/=.*/=<v>/' | tr -d '\r' | grep -v '^$' | sort | tr '\n' ' '; printf '\n'
    echo '-- keys matching test|env|url:'
    tr ';' '\n' < "$f" | sed -E 's/=.*/=<v>/' | tr -d '\r' | grep -iE 'test|env|url' | tr '\n' ' '; echo '[end]'
  fi
done
echo '== /data/cfg listing'
ls /data/cfg 2>&1 | tr '\n' ' '; printf '\n'