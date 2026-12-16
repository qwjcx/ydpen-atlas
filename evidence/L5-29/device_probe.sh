#!/bin/sh
# Read-only on-device probe for L5-29 英语写作 (8080212680903142).
# Invocation: ssh -i <key> -p <port> root@<pen-ip> "sh -s" < device_probe.sh
APP=8080212680903142
BASE=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP
echo "== probe $(date -u +%Y-%m-%dT%H:%M:%SZ) =="
for d in a b; do
  if [ -f "$BASE/$d/manifest.json" ]; then
    echo "== installed dir $d =="
    grep -o '"version"[^,}]*' "$BASE/$d/manifest.json" | head -2
    grep -o '"appName"[^,}]*' "$BASE/$d/manifest.json" | head -1
    grep -o '"otaVersion"[^,}]*' "$BASE/$d/manifest.json" | head -1
    echo "file_count=$(find "$BASE/$d" -type f | wc -l)"
    echo "bytes=$(du -sb "$BASE/$d" 2>/dev/null | cut -f1)"
    echo "manifest_md5=$(md5sum "$BASE/$d/manifest.json" | cut -d' ' -f1)"
    echo "manifest_sha256=$(sha256sum "$BASE/$d/manifest.json" | cut -d' ' -f1)"
    echo "== top entries =="
    ls -la "$BASE/$d" | awk '{print $5, $9}' | tail -n +4
    echo "== libs =="
    for f in "$BASE/$d"/libs/*; do [ -f "$f" ] && echo "$(basename "$f") $(stat -c %s "$f") $(md5sum "$f" | cut -d' ' -f1)"; done
    echo "== jsbins =="
    find "$BASE/$d" -name "*.js.bin" -exec ls -l {} \; 2>/dev/null | awk '{n=$NF; sub(/.*\//,"",n); print n, $5}' | sort
    echo "png=$(find "$BASE/$d" -name "*.png" -type f | wc -l)"
  fi
done
echo "== data dir =="
ls -la "$BASE/data" 2>&1 | head -20
echo "data_files=$(find "$BASE/data" -type f 2>/dev/null | wc -l)"
echo "data_bytes=$(du -sb "$BASE/data" 2>/dev/null | cut -f1)"
PID=$(pidof miniapp | awk '{print $1}')
echo "miniapp_pid=$PID"
if [ -n "$PID" ]; then
  echo "maps_article_lines=$(grep -ci article /proc/$PID/maps 2>/dev/null)"
  echo "maps_article_paths:"
  grep -i article /proc/$PID/maps 2>/dev/null | awk '{print $6}' | sort -u | head -10
fi

