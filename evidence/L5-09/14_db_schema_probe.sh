#!/bin/sh
# 只读：仅导出 schema（sqlite_master.sql），不选任何用户行
DB=/userdisk/secondary/miniapp/data/mini_app/pkg/8001667273038889/data/database/clouddisk.db
echo '== tables'
sqlite3 -readonly "$DB" '.tables' 2>&1
echo '== schema'
sqlite3 -readonly "$DB" '.schema' 2>&1 | head -120
echo '== indexes count'
sqlite3 -readonly "$DB" "select count(*) from sqlite_master where type='index'" 2>&1
echo '== done'