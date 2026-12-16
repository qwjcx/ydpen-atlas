#!/bin/sh
# pen_probe.sh - L5-25 YoudaoOpenEar 只读设备探针（在笔上执行；不写设备、不改文件）
# 用法（主机侧，不在此文件内嵌内网地址）: ssh <pen> "sh -s" < pen_probe.sh
APPID=8001736586947101
P="$APPID"__
echo "== date =="; date "+%Y-%m-%d %H:%M:%S %Z"
echo "== uname =="; uname -a
for base in /userdisk/secondary/miniapp/data/mini_app/pkg /userdata/secondary/miniapp/data/mini_app/pkg; do
  [ -d "$base/$APPID" ] && echo "PKGDIR_FOUND $base/$APPID"
done
echo "== find appid (maxdepth 9) =="
find /userdisk /userdata -maxdepth 9 -name "$APPID*" 2>/dev/null | head -20
D=/userdisk/secondary/miniapp/data/mini_app/pkg/$APPID
if [ -d "$D" ]; then
  echo "== slots =="; ls -la "$D"
  A="$D/a"
  if [ -d "$A" ]; then
    echo "== a top =="; ls -la "$A" | head -30
    echo "== counts =="
    echo "files_total=$(find "$A" -type f | wc -l)"
    echo "jsbin=$(find "$A" -type f -name "*.js.bin" | wc -l)"
    echo "png=$(find "$A" -type f -name "*.png" | wc -l)"
    echo "jpg=$(find "$A" -type f -name "*.jpg" | wc -l)"
    echo "so=$(find "$A" -type f -name "*.so" | wc -l)"
    echo "bytes_du=$(du -sb "$A" | cut -f1)"
    echo "== libs =="; find "$A/libs" -type f -exec ls -l {} \; 2>/dev/null
    echo "== key files =="
    for f in manifest.json app.js.bin app_icon.png index.js.bin; do [ -f "$A/$f" ] && echo "$f size=$(stat -c %s "$A/$f") sha256=$(sha256sum "$A/$f" | cut -d" " -f1) md5=$(md5sum "$A/$f" | cut -d" " -f1)"; done
    echo "== data dir =="
    ls -la "$D/data" 2>/dev/null | head -20
    echo "== installed md5 list =="
    cd "$A" && find . -type f -exec md5sum {} + | sort -k2
  fi
fi
echo "== jsapi_dump =="
ls -l /userdisk/jsapi_dump/"$P"* 2>/dev/null
for f in /userdisk/jsapi_dump/"$P"*; do
  [ -f "$f" ] && echo "dump file=$(basename "$f") size=$(stat -c %s "$f") sha256=$(sha256sum "$f" | cut -d" " -f1)"
done
echo "== process maps =="
for p in /proc/[0-9]*; do
  n=$(cat $p/comm 2>/dev/null)
  case "$n" in miniapp|falcon*) echo "PROC $(basename $p) $n maps_hits=$(grep -c "$APPID" $p/maps 2>/dev/null)";; esac
done
echo "== log locations =="
ls -d /var/log* /userdisk/*log* /userdisk/log 2>/dev/null | head -20
echo "== log hits (bounded) =="
for lg in /var/log/messages /var/log/syslog /var/log/miniapp*.log /userdisk/log/*; do
  [ -f "$lg" ] || continue
  c=$(grep -c -i -e "$APPID" -e "openear" "$lg" 2>/dev/null)
  [ "$c" != "0" ] && echo "LOG $lg hits=$c"
done
echo "== end =="