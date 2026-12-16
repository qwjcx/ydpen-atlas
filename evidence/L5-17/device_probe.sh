#!/bin/sh
# L5-17 53中高考 (8001689142645268) 只读探针；在笔上以 sh -s 经 stdin 执行
echo '## uname'; uname -r; uname -m
P=/userdisk/secondary/miniapp/data/mini_app/pkg/8001689142645268/a
D=/userdisk/secondary/miniapp/data/mini_app/pkg/8001689142645268/data
echo '## pkg dirs'
ls -d /userdisk/miniapp/data/mini_app/pkg/8001689142645268 /userdisk/secondary/miniapp/data/mini_app/pkg/8001689142645268 2>/dev/null
echo '## top entries'
ls -la $P
echo '## du_kb'
du -sk $P $D
echo '## libs'
ls -la $P/libs
echo '## images_count'
ls $P/images | wc -l
echo '## md5'
md5sum $P/manifest.json $P/app.js.bin $P/index.js.bin $P/detail.js.bin $P/cleanUp.js.bin $P/content.js.bin $P/img.js.bin $P/libs/*.so
echo '## data top'
ls -la $D
echo '## data file count'
find $D -type f | wc -l
echo '## data ext counts'
find $D -type f | sed 's/.*\.//' | sort | uniq -c | sort -rn | head -10
echo '## unzip dirs'
for x in $D/unzip/*; do echo "$(basename $x) files=$(ls $x | wc -l)"; done
echo '## unzip output.json'
for x in $D/unzip/*; do if [ -f $x/output.json ]; then echo "$(basename $x) yes"; else echo "$(basename $x) no"; fi; done
echo '## zip dir count'
ls $D/zip | wc -l
echo '## database'
ls -la $D/database
echo '## db tables'
sqlite3 -readonly $D/database/entrance-exam-sprint.db '.tables'
echo '## db schema'
sqlite3 -readonly $D/database/entrance-exam-sprint.db '.schema'
echo '## processes'
ps w | grep miniapp | grep -v grep
