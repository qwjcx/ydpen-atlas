#!/bin/sh
# L5-23 语文写作 设备只读探针（ssh stdin 执行；不写设备、不读用户内容正文）
APP=8001733817189797
echo "== date =="; date
echo "== pkg dirs =="
ls -la /userdisk/secondary/miniapp/data/mini_app/pkg/$APP 2>/dev/null || echo "NO_PKG_DIR"
echo "== userdata secondary pkg =="
ls -la /userdata/secondary/miniapp/data/mini_app/pkg/$APP 2>/dev/null || echo "NO_USERDATA_PKG"
for d in /userdisk/secondary/miniapp/data/mini_app/pkg/$APP/a /userdisk/secondary/miniapp/data/mini_app/pkg/$APP/b; do
  if [ -d "$d" ]; then
    echo "== tree $d =="
    find "$d" -type f | wc -l
    find "$d" -type f -exec ls -l {} \; 2>/dev/null | awk '{s+=$5} END{print "bytes="s}'
    ls -la "$d" | head -40
    if [ -f "$d/manifest.json" ]; then
      echo "-- manifest stats --"
      wc -c "$d/manifest.json"
      head -c 400 "$d/manifest.json" | tr -d '\n'; echo
      grep -o '"version":"[^"]*"' "$d/manifest.json" | head -3
      grep -o '"appName":"[^"]*"' "$d/manifest.json" | head -2
    fi
    find "$d" -name '*.so' -type f | while read f; do echo "SO $f"; ls -l "$f" | awk '{print $5}'; md5sum "$f"; sha256sum "$f"; done
  fi
done
echo "== data dir =="
ls -la /userdisk/secondary/miniapp/data/mini_app/data/$APP 2>/dev/null || ls -la /userdisk/secondary/miniapp/data/mini_app/pkg/$APP/data 2>/dev/null || echo "NO_DATA_DIR"
echo "== jsapi_dump =="
ls -l /userdisk/jsapi_dump 2>/dev/null | grep -i 'chinese_article\|3817189797' || echo "NO_DUMP_MATCH"
echo "== miniapp processes =="
ps w 2>/dev/null | grep -i 'miniapp\|falcon' | grep -v grep | head -10
echo "== maps chinese_article =="
for p in /proc/[0-9]*; do
  if [ -r "$p/maps" ] && grep -q 'chinese_article' "$p/maps" 2>/dev/null; then
    echo "PID $p"; grep 'chinese_article' "$p/maps" | awk '{print $6}' | sort -u | head -10
  fi
done
echo "== installed app list contains? =="
ls /userdisk/secondary/miniapp/data/mini_app/pkg 2>/dev/null | grep -c . 
ls /userdisk/secondary/miniapp/data/mini_app/pkg 2>/dev/null | grep "^$APP$" || echo "NOT_IN_PKG_LIST"
echo "== DONE =="
