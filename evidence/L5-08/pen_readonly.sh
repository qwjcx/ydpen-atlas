#!/bin/sh
# pen_readonly.sh — 只读探测（无写盘；不读取用户内容）
echo "=== P4_START ==="
date
uname -a
echo "=== MOUNTS ==="
mount | grep -Ei ' on / |userdata|userdisk' | head -10
echo "=== INSTALLED_TREE ==="
APP=/userdisk/secondary/miniapp/data/mini_app/pkg/8001666679481944
ls -la "$APP"
echo "files_a=$(find "$APP/a" -type f | wc -l) files_images=$(find "$APP/a/images" -type f | wc -l) files_data=$(find "$APP/data" -type f 2>/dev/null | wc -l)"
du -sb "$APP/a" 2>/dev/null
echo "=== SHA256 ==="
sha256sum "$APP/a/manifest.json" "$APP/a/app.js.bin" 2>/dev/null
echo "=== ALL_MD5 ==="
( cd "$APP/a" && find . -type f | sort | while read f; do md5sum "$f"; done )
echo "=== IME_RES ==="
ls -la /etc/miniapp/resources/ime_res/lib /etc/miniapp/resources/ime_res/lib64 2>/dev/null
sha256sum /etc/miniapp/resources/ime_res/lib/dict_pinyin.dat /etc/miniapp/resources/ime_res/lib64/dict_pinyin.dat 2>/dev/null
echo "=== USER_DICT ==="
find /userdisk /userdata -maxdepth 7 -name 'user_dict.dat' -ls 2>/dev/null | head -10
echo "=== USERDATA_PKGS ==="
ls /userdata/miniapp/data/mini_app/pkg 2>/dev/null
for id in 8080222437664451 8080252464522508; do
  d=$(ls -d /userdata/miniapp/data/mini_app/pkg/$id/* 2>/dev/null | head -1)
  echo "-- $id dir=$d"
  head -c 160 "$d/manifest.json" 2>/dev/null; echo
done
echo "=== PROC ==="
ps | grep -E 'miniapp' | grep -v grep | head -5
echo "maps_total=$(grep -c . /proc/222/maps 2>/dev/null) maps_appid=$(grep -c '8001666679481944' /proc/222/maps 2>/dev/null) maps_falcon=$(grep -c 'libfalcon.so' /proc/222/maps 2>/dev/null)"
echo "=== LOG_HITS_FILENAMES ==="
grep -l 'youdao-im' /userdata/applog/* /var/log/* 2>/dev/null | head -10
echo "=== P4_END ==="
