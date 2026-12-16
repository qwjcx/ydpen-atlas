#!/system/bin/sh
# L5-27 单词本：设备只读探针（ssh '-i <key> -p 2222 root@<pen-ip> sh -s' < device_probe.sh）
# 只读：ls/find/md5sum/sqlite3 -readonly/grep；不写笔上任何文件。appid=8080212246010681
APP=8080212246010681
BASE=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP
echo '== base =='; ls -la $BASE
echo '== b =='; ls -la $BASE/b | head -80
echo '== b counts =='; find $BASE/b -type f | wc -l; du -sk $BASE/b; du -sb $BASE/b
echo '== b groups =='; for d in images assets libs services; do echo -n "$d "; find $BASE/b/$d -type f 2>/dev/null | wc -l; done
echo '== md5 =='; md5sum $BASE/b/manifest.json $BASE/b/app.js.bin $BASE/b/services/wordbook.js.bin 2>/dev/null
echo '== libs =='; ls -la $BASE/b/libs 2>/dev/null; md5sum $BASE/b/libs/* 2>/dev/null
echo '== jsapi_dump =='; ls -la /userdisk/jsapi_dump/$APP* 2>/dev/null; md5sum /userdisk/jsapi_dump/$APP* 2>/dev/null
echo '== data dirs =='; ls -la $BASE/data 2>/dev/null; find /userdisk/miniapp/data/mini_app/pkg/$APP -maxdepth 3 2>/dev/null | head -20
echo '== global db =='; ls -la /userdisk/database/wordbook.db 2>/dev/null
echo '== wordbook.db tables =='; sqlite3 -readonly /userdisk/database/wordbook.db '.tables' 2>&1 | head -5
echo '== wordbook.db schema =='; sqlite3 -readonly /userdisk/database/wordbook.db '.schema' 2>&1 | head -40
echo '== schema meta =='; sqlite3 -readonly /userdisk/database/wordbook.db 'PRAGMA user_version;' 2>&1 | head -3; sqlite3 -readonly /userdisk/database/wordbook.db 'select count(*) from sqlite_master;' 2>&1 | head -3
echo '== proc maps wordbook =='; pid=$(pgrep -f '/usr/bin/miniapp' | head -1); echo pid=$pid; grep -i 'wordbook' /proc/$pid/maps 2>/dev/null | awk '{print $6}' | sort -u | head -10
echo '== logs referencing appid =='; grep -l '$APP' /userdata/applog/*.log 2>/dev/null | head -10
echo '== log lines (truncated 220) =='; grep -n '$APP' /userdata/applog/DictPen_*.log 2>/dev/null | head -12 | cut -c1-220
echo DONE