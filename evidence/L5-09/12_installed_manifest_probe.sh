#!/bin/sh
P=/userdisk/secondary/miniapp/data/mini_app/pkg/8001667273038889
echo '== installed manifest fields'
grep -E '"(appName|version|appid|otaVersion)"' "$P/a/manifest.json" | head -6
echo '== cert keys matching so'
grep -o 'lib[a-z_]*clouddisk[^\"]*' "$P/a/manifest.json" | sort -u | head
echo '== count of _1664980540 in manifest'
grep -c '1664980540' "$P/a/manifest.json"
echo '== data dir'
ls -la "$P/data/database" "$P/data/sharedpreferences"
echo '== db md5/size'
md5sum "$P/data/database/clouddisk.db"
echo '== sqlite3 present?'
which sqlite3 || echo no-sqlite3
echo '== db table strings (schema only, strings of sqlite_master)'
grep -a -o 'CREATE TABLE [a-zA-Z0-9_]*' "$P/data/database/clouddisk.db" | head -20
echo '== app package dirs count'
find "$P/a" -type f | wc -l
echo '== done'