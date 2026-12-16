#!/bin/sh
# L0-10 read-only: map each registered driver dir to its module (or builtin).
echo 'BUS|DRIVER|MODULE'
for bdir in /sys/bus/*/drivers; do
  bus=$(basename "$(dirname "$bdir")")
  for dr in "$bdir"/*; do
    [ -d "$dr" ] || continue
    d=$(basename "$dr")
    if [ -L "$dr/module" ]; then
      m=$(basename "$(readlink "$dr/module")")
    else
      m='(builtin)'
    fi
    echo "$bus|$d|$m"
  done
done
