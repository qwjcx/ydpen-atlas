#!/bin/sh
# L5-12 fetch (read-only): pull the installed app tree a/ of appid 8001673244388308 into raw/a
# usage: sh fetch_a.sh <pen-ip> <ssh-key-path> [port]
#   e.g. sh fetch_a.sh <pen-ip> <key> 2222
set -e
PEN="${1:-<pen-ip>}"; KEY="${2:-<key-path>}"; PORT="${3:-2222}"
APP=/userdisk/secondary/miniapp/data/mini_app/pkg/8001673244388308/a
mkdir -p raw/a
ssh -i "$KEY" -p "$PORT" -o StrictHostKeyChecking=no root@"$PEN" "tar cf - -C $APP ." > raw/a.tar
tar -xf raw/a.tar -C raw/a
echo "fetched: $(find raw/a -type f | wc -l) files"
