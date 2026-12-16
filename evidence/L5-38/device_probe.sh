#!/system/bin/sh
# L5-38 history: device read-only probe (ssh '-i <key> -p 2222 root@<pen-ip> sh -s' < device_probe.sh)
# read-only: ls/find/md5sum/sqlite3 -readonly/grep; writes nothing on the pen. appid=8080292157485624
APP=8080292157485624
echo '== uname =='; uname -srm
echo '== base =='; ls -la /userdisk/secondary/miniapp/data/mini_app/pkg/$APP 2>&1
BASE=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP/a
echo '== installed a top =='; ls -la $BASE 2>/dev/null | head -40
echo '== installed a counts =='; find $BASE -type f 2>/dev/null | wc -l; du -sk $BASE 2>/dev/null; du -sb $BASE 2>/dev/null
echo '== installed a groups =='; for d in images assets libs services; do echo -n "$d "; find $BASE/$d -type f 2>/dev/null | wc -l; done
echo '== manifest fields =='; grep -a -E '"version"|"appName"|"appid"' $BASE/manifest.json 2>/dev/null | head -5
echo '== md5 =='; md5sum $BASE/manifest.json $BASE/app.js.bin $BASE/services/history.js.bin $BASE/list.js.bin 2>/dev/null
echo '== libs =='; ls -la $BASE/libs $BASE/libs/* 2>/dev/null | head -30; md5sum $BASE/libs/* $BASE/libs/*/* 2>/dev/null | head -10
echo '== data dir =='; ls -la /userdisk/secondary/miniapp/data/mini_app/pkg/$APP/data 2>/dev/null | head -10
echo '== jsapi_dump =='; ls -la /userdisk/jsapi_dump/$APP* 2>/dev/null; md5sum /userdisk/jsapi_dump/$APP* 2>/dev/null
echo '== jsapi_dump strings (module names) =='; grep -a -o -E 'custom_init_jsapis: [a-z]+|JSHistoryProxy|startUploadHistory|history' /userdisk/jsapi_dump/$APP*.so 2>/dev/null | sort | uniq -c | head -10
echo '== history db =='; ls -la /userdisk/database/history.db 2>/dev/null
echo '== history db tables =='; sqlite3 -readonly /userdisk/database/history.db '.tables' 2>&1 | head -5
echo '== history db schema =='; sqlite3 -readonly /userdisk/database/history.db '.schema' 2>&1 | head -20
echo '== history db meta =='; sqlite3 -readonly /userdisk/database/history.db 'PRAGMA user_version;' 2>&1 | head -3; sqlite3 -readonly /userdisk/database/history.db 'select count(*) from sqlite_master;' 2>&1 | head -3
echo '== proc maps history =='; pid=$(pgrep -f '/usr/bin/miniapp' | head -1); echo pid=$pid; grep -i 'history' /proc/$pid/maps 2>/dev/null | awk '{print $6}' | sort -u | head -10
echo '== logs referencing appid =='; grep -l '$APP' /userdata/applog/*.log 2>/dev/null | head -10
echo '== log lines (truncated 200) =='; grep -n '$APP' /userdata/applog/DictPen_*.log 2>/dev/null | head -12 | cut -c1-200 | sed -e 's/YoudaoDictionaryPen-[0-9A-Za-z]*/<pen-host>/g'
echo DONE