#!/bin/sh
echo '=== parentcontrol.db schema ==='
sqlite3 /userdisk/database/parentcontrol.db '.schema' 2>&1 | head -40
echo '=== parentcontrol.db counts ==='
sqlite3 /userdisk/database/parentcontrol.db "select type,name,coalesce(sql,'') from sqlite_master" 2>&1 | head -30
echo '=== studytimespan.db schema ==='
sqlite3 /userdisk/database/studytimespan.db '.schema' 2>&1 | head -40
echo '=== page_count/journal_mode/encoding ==='
sqlite3 /userdisk/database/parentcontrol.db 'pragma page_count; pragma journal_mode; pragma encoding;' 2>&1
sqlite3 /userdisk/database/studytimespan.db 'pragma page_count; pragma journal_mode; pragma encoding;' 2>&1
echo '=== row counts only (no content) ==='
sqlite3 /userdisk/database/parentcontrol.db "select 'parentcontroltable',count(*) from parentcontroltable" 2>&1
sqlite3 /userdisk/database/studytimespan.db "select 'studytimespantable',count(*) from studytimespantable" 2>&1
echo done