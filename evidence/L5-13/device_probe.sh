#!/bin/sh
# L5-13 设备只读探针（ssh root@<pen-ip> -p 2222 'sh -s' < device_probe.sh）
P=/userdisk/secondary/miniapp/data/mini_app/pkg/8001677746544702
echo '## date/host'; date; uname -a
echo '## pkg tree'; ls -la $P; ls -la $P/a | head -40; ls -la $P/a/libs
echo '## a dir counts'; find $P/a -type f | wc -l; du -sh $P/a $P/data
echo '## data dir'; ls -la $P/data
echo '## so sha256'; sha256sum $P/a/libs/*.so
echo '## manifest sha256'; sha256sum $P/a/manifest.json
echo '## other miniapp roots'; ls -d /userdata/mini_app /userdata/miniapp /userdisk/secondary/miniapp/data/* 2>/dev/null
echo '## jsapi_dump'; ls -la /userdisk/jsapi_dump/ 2>/dev/null | grep 8001677746544702
echo '## data txt'; cat $P/data/multidisciplinary.txt; echo
echo '## dat heads'; for f in $P/data/*.dat; do echo $f; head -c 48 $f | od -An -tx1; done
echo '## db schema'; sqlite3 "file:$P/data/multidisciplinary.db?mode=ro" "SELECT type||' '||name FROM sqlite_master ORDER BY type,name;"
echo '## db col counts'; for t in multidisciplinaryTable multidisciplinaryVideoTable multidisciplinaryTeacherTable multidisciplinaryTopicTable; do echo -n "$t "; sqlite3 "file:$P/data/multidisciplinary.db?mode=ro" "SELECT count(*) FROM pragma_table_info('$t');"; done
echo '## db create sql'; sqlite3 "file:$P/data/multidisciplinary.db?mode=ro" "SELECT sql FROM sqlite_master WHERE type='table';"
echo '## db rowcounts'; for t in multidisciplinaryTable multidisciplinaryTopicTable multidisciplinaryTeacherTable multidisciplinaryVideoTable; do echo -n "$t "; sqlite3 "file:$P/data/multidisciplinary.db?mode=ro" "SELECT count(*) FROM $t;"; done
echo '## processes'; ps | grep -i miniapp | grep -v grep | grep -v ' find ' | head -10
echo '## maps'; for pid in $(pidof miniapp 2>/dev/null); do echo PID=$pid; grep -i 'multidisciplinary\|libquickjs\|libfalcon' /proc/$pid/maps 2>/dev/null | awk '{print $6}' | sort -u | head -20; done
echo '## logs'; ls -la /userdisk/secondary/miniapp/data/log 2>/dev/null | tail -10; ls -la /userdata/log 2>/dev/null | tail -10
echo '## done'