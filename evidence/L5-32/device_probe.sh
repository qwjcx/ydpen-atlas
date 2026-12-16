#!/bin/sh
# L5-32 听力精选 read-only device probe (run on pen: ssh ... 'sh -s' < device_probe.sh). No writes, no user data content.
D=/userdisk/secondary/miniapp/data/mini_app/pkg/8080232418330628
echo '== identity =='
uname -m; cat /Version 2>/dev/null | head -3
echo '== app dir =='
ls -la $D 2>/dev/null | head -8
echo 'file_count_all:' $(find $D -type f 2>/dev/null | wc -l)
echo 'b_file_count:' $(find $D/b -type f 2>/dev/null | wc -l)
echo 'b_bytes:' $(du -sb $D/b 2>/dev/null | cut -f1)
Aslot=$(ls -d $D/a 2>/dev/null | wc -l); echo 'a_slot_exists:' $Aslot
echo '== b subdirs =='
find $D/b -maxdepth 1 -type d 2>/dev/null | sort
echo '== top-level counts in b =='
for e in js.bin png gif so json; do echo "$e:" $(find $D/b -maxdepth 1 -type f -name "*.$e" 2>/dev/null | wc -l); done
echo 'js.bin_nested:' $(find $D/b/services $D/b/providers -type f -name '*.js.bin' 2>/dev/null | wc -l)
echo '== md5 manifest + key bins =='
for f in manifest.json app.js.bin ydListenManager-921d27ac.js.bin services/listeningService.js.bin; do md5sum $D/b/$f 2>/dev/null; done
echo '== sha256 manifest + libs =='
sha256sum $D/b/manifest.json $D/b/libs/*.so 2>/dev/null
echo '== libs =='
ls -la $D/b/libs 2>/dev/null
echo '== jsapi_dump =='
ls -la /userdisk/jsapi_dump/*8080232418330628* 2>/dev/null
md5sum /userdisk/jsapi_dump/*8080232418330628* 2>/dev/null
echo '== processes =='
ps 2>/dev/null | grep -E 'miniapp' | grep -v grep
PID=$(pidof miniapp 2>/dev/null | awk '{print $1}')
echo 'miniapp_pid:' $PID
if [ -n "$PID" ] && [ -r /proc/$PID/maps ]; then
  echo 'maps_lines:' $(wc -l < /proc/$PID/maps)
  echo 'maps_appid_hits:' $(grep -c '8080232418330628' /proc/$PID/maps 2>/dev/null)
  echo 'maps_listening_lib_hits:' $(grep -c 'listening' /proc/$PID/maps 2>/dev/null)
fi
echo '== data dir (listing only) =='
find $D/data -maxdepth 2 2>/dev/null | head -20
echo '== amr presence =='
find /userdisk /userdata -maxdepth 6 -name '8080232418330628.amr' 2>/dev/null | wc -l
echo '== done =='