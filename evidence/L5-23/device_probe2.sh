#!/bin/sh
# L5-23 设备只读探针 2：安装态 manifest/.so md5、数据目录仅计数、jsapi_dump、进程 maps 计数
APP=8001733817189797
B=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP/b
echo "== manifest md5 =="
md5sum $B/manifest.json
echo "== b file count/bytes =="
find $B -type f | wc -l
find $B -type f -exec ls -l {} \; 2>/dev/null | awk '{s+=$5} END{print "bytes="s}'
echo "== b jsbin/png/so counts =="
for e in js.bin png so json; do echo -n "$e="; find $B -type f -name "*.$e" | wc -l; done
echo "== jsapi_dump md5 =="
ls -l /userdisk/jsapi_dump/8001733817189797__libjsapi_chinese_article_548280238.so 2>/dev/null
md5sum /userdisk/jsapi_dump/8001733817189797__libjsapi_chinese_article_548280238.so 2>/dev/null
echo "== data subdirs counts only =="
for d in /userdisk/secondary/miniapp/data/mini_app/pkg/$APP/data/*; do
  if [ -d "$d" ]; then echo "$(basename $d) files=$(find "$d" -type f | wc -l) bytes=$(find "$d" -type f -exec ls -l {} \; 2>/dev/null | awk '{s+=$5} END{print s+0}')"; fi
done
echo "== maps miniapp =="
for p in /proc/[0-9]*; do
  if [ -r "$p/comm" ] && grep -q '^miniapp$' "$p/comm" 2>/dev/null; then
    echo "PID $(basename $p) map_lines=$(wc -l < "$p/maps" 2>/dev/null)"
    grep -c 'chinese_article' "$p/maps" 2>/dev/null | sed 's/^/chinese_article_lines=/'
    grep -E 'libfalcon|libquickjs|libbusiness_chinese|libjsapi_chinese' "$p/maps" 2>/dev/null | awk '{print $6}' | sort -u | head -8
  fi
done
echo "== DONE2 =="
