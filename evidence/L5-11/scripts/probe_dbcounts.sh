#!/bin/sh
echo '=== row counts ==='
sqlite3 /userdisk/database/parentcontrol.db "select count(*) from table_parent_control" 2>&1
sqlite3 /userdisk/database/studytimespan.db "select count(*) from table_study_timespan" 2>&1
echo '=== YD_PEN_APP.log parentcontrol hits ==='
grep -c -i 'parentcontrol' /userdata/applog/YD_PEN_APP.log 2>&1
grep -i 'parentcontrol' /userdata/applog/YD_PEN_APP.log 2>/dev/null | tail -5 | cut -c1-200
echo done