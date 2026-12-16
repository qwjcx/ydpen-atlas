#!/system/bin/sh
# L5-37 read-only device probe; delivered via: ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < device_probe.sh
APP=8080292001695606
PKG=/userdisk/secondary/miniapp/data/mini_app/pkg
P=$PKG/$APP
echo '== pkg parent =='
echo "app_dirs=$(ls -1 $PKG | wc -l)"
echo '== app dir =='
ls -la $P 2>&1
for s in a b; do [ -d $P/$s ] && echo "slot_$s=yes" || echo "slot_$s=no"; done
D=$P/a
echo '== size =='
du -sk $P 2>/dev/null
du -sk $D 2>/dev/null
echo '== file counts =='
echo "files=$(find $D -type f | wc -l)"
find $D -type f | sed 's/.*\.//' | sort | uniq -c | sort -rn
echo '== subdirs =='
find $D -maxdepth 1 -type d | sort
echo '== libs =='
ls -la $D/libs 2>&1
echo '== md5 (manifest/app.js.bin) =='
md5sum $D/manifest.json $D/app.js.bin 2>&1
echo '== app_icon =='
ls -la $D/app_icon.png 2>&1
echo '== data dir =='
ls -la $P/data 2>&1
echo "data_files=$(find $P/data -type f 2>/dev/null | wc -l)"
echo '== miniapp process =='
PID=$(pidof miniapp 2>/dev/null | awk '{print $1}')
echo "miniapp_pid=$PID"
if [ -n "$PID" ]; then
  if [ -r /proc/$PID/maps ]; then
    echo "maps_lines=$(wc -l < /proc/$PID/maps)"
    echo "maps_appid_hits=$(grep -c $APP /proc/$PID/maps)"
  fi
fi
exit 0
