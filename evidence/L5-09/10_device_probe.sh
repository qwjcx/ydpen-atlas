#!/bin/sh
# 只读探针：有道云盘 8001667273038889 在笔上的安装树/运行态（不写入设备）
APP=8001667273038889
echo '== uname'; uname -a 2>/dev/null
echo '== find pkg dirs'
for base in /userdisk /userdata /mnt /sdcard; do
  [ -d "$base" ] && find "$base" -maxdepth 6 -type d -name "$APP" 2>/dev/null | head -10
done
echo '== known candidate'
for p in /userdisk/secondary/miniapp/data/mini_app/pkg/$APP /userdisk/secondary/miniapp/data/miniapp/pkg/$APP /userdata/secondary/miniapp/data/mini_app/pkg/$APP /userdisk/miniapp/pkg/$APP; do
  if [ -d "$p" ]; then echo "FOUND $p"; ls -la "$p" 2>/dev/null | head -20; fi
done
echo '== mini_app tree shallow'
ls /userdisk/secondary/miniapp 2>/dev/null; ls /userdisk/secondary/miniapp/data 2>/dev/null; ls /userdisk/secondary/miniapp/data/mini_app 2>/dev/null | head
echo '== installed pkgs count'
ls /userdisk/secondary/miniapp/data/mini_app/pkg 2>/dev/null | wc -l
ls /userdisk/secondary/miniapp/data/mini_app/pkg 2>/dev/null | head -60
echo '== mini_app state files'
find /userdisk/secondary/miniapp -maxdepth 4 -type f \( -name 'packages.json' -o -name 'preference.json' -o -name '*.db' \) 2>/dev/null | head -20
echo '== processes'
ps w 2>/dev/null | grep -E 'miniapp|falcon|clouddisk' | grep -v grep | head -20
echo '== maps clouddisk'
for p in $(pidof miniapp 2>/dev/null; pidof miniapp_cli 2>/dev/null); do echo "pid=$p"; grep -E 'clouddisk|libquickjs|libfalcon' /proc/$p/maps 2>/dev/null | awk '{print $6}' | sort -u | head -20; done
echo '== clouddisk.db presence'
ls -la /userdisk/resource/osconfig/database/ 2>/dev/null | head; ls -la /userdisk/resource/osconfig/database/clouddisk.db 2>/dev/null
echo '== logs'
ls -la /var/log 2>/dev/null | head -20; grep -l -i clouddisk /var/log/* 2>/dev/null | head
echo '== done'