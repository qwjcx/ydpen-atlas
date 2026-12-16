#!/bin/sh
# 只读探针：录音服务 8001670668055425 在笔上的安装树/运行态（不写入设备）
APP=8001670668055425
HOSTNAME_LOCAL=$(hostname 2>/dev/null)
echo '== uname'; uname -a 2>/dev/null | sed "s/$HOSTNAME_LOCAL/<pen-host>/g"
echo '== find pkg dirs'
for base in /userdisk /userdata /mnt /sdcard; do
  [ -d "$base" ] && find "$base" -maxdepth 6 -type d -name "$APP" 2>/dev/null | head -10
done
echo '== pkg dir'
P=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP
ls -la "$P" 2>/dev/null
echo '== pkg tree (depth 4)'
find "$P" -maxdepth 4 2>/dev/null | head -80
echo '== a files'
find "$P/a" -type f 2>/dev/null | sort
echo '== a file sizes'
find "$P/a" -type f -exec ls -la {} \; 2>/dev/null | awk '{print $5, $9}' | sort -k2
echo '== a md5/sha256'
find "$P/a" -type f \( -name '*.bin' -o -name '*.so' -o -name 'manifest.json' \) -exec md5sum {} \; 2>/dev/null
find "$P/a" -type f \( -name '*.so' \) -exec sha256sum {} \; 2>/dev/null
echo '== a manifest fields'
grep -E '"(appName|version|appid|otaVersion|supportUnInstall)"' "$P/a/manifest.json" 2>/dev/null | head -12
grep -o '"[^"]*\.so"' "$P/a/manifest.json" 2>/dev/null | head
echo '== a libs dir'
ls -la "$P/a/libs/arm64-orange" 2>/dev/null || ls -la "$P/a/libs" 2>/dev/null
echo '== data tree'
ls -la "$P/data" 2>/dev/null; find "$P/data" -maxdepth 4 2>/dev/null | head -40
echo '== du'
du -sk "$P/a" "$P/data" 2>/dev/null
echo '== processes'
ps w 2>/dev/null | grep -E 'miniapp|falcon' | grep -v grep | head -10
echo '== maps record'
for p in $(pidof miniapp 2>/dev/null) $(pidof miniapp_cli 2>/dev/null); do
  echo "pid=$p"
  grep -E 'record|libquickjs|libfalcon' /proc/$p/maps 2>/dev/null | awk '{print $6}' | sort -u | head -30
done
echo '== logs mention record-service (names only)'
grep -l -i 'record-service' /tmp/*.log /tmp/log/* /var/log/* 2>/dev/null | head -10
echo '== done'
