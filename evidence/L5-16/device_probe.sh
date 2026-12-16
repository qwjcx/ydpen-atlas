#!/bin/sh
# L5-16 查词问答 (8001684209830578) read-only probe; run on the pen via: ssh ... 'sh -s' < device_probe.sh
echo '# L5-16 device_probe (recorded) - pen, read-only, 2026-12-16'
echo '## uname'; uname -r; uname -m
APP=8001684209830578
P=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP/b
echo '## pkg dirs'
ls -d /userdisk/secondary/miniapp/data/mini_app/pkg/$APP /userdisk/miniapp/data/mini_app/pkg/$APP 2>/dev/null
ls /userdisk/secondary/miniapp/data/mini_app/pkg/$APP
echo '## tree b'
ls -la $P
echo '## top entries'; ls $P | wc -l
echo '## root js.bin'; ls $P/*.js.bin | wc -l
echo '## services'; ls $P/services
echo '## libs'; ls -l $P/libs
echo '## images count'; ls $P/images | wc -l
echo '## md5 all installed files'
find $P -type f | sort | while read f; do md5sum "$f"; done
echo '## jsapi_dump'
ls -l /userdisk/jsapi_dump | grep -i universal
md5sum /userdisk/jsapi_dump/${APP}__libjsapi_universal_scan_1244313591.so
echo '## data dir'
ls -la /userdisk/secondary/miniapp/data/mini_app/pkg/$APP/data
echo '## processes'
ps w | grep -E 'miniapp' | grep -v grep