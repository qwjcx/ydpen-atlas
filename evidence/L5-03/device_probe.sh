#!/bin/sh
# L5-03 背单词 (8001654057944134) 只读探针；在笔上以 sh -s 经 stdin 执行
echo '## uname'; uname -r; uname -m
P=/userdisk/secondary/miniapp/data/mini_app/pkg/8001654057944134/a
echo '## pkg dirs'
ls -d /userdisk/miniapp/data/mini_app/pkg/8001654057944134 /userdisk/secondary/miniapp/data/mini_app/pkg/8001654057944134 2>/dev/null
echo '## installed tree counts'
echo top_entries=$(ls $P | wc -l)
echo root_js_bin=$(ls $P/*.js.bin 2>/dev/null | wc -l)
echo services=$(ls $P/services 2>/dev/null | tr '\n' ' ')
echo libs=$(ls $P/libs 2>/dev/null | tr '\n' ' ')
echo images=$(ls $P/images 2>/dev/null | wc -l)
echo assets_images_dirs=$(ls $P/assets/images 2>/dev/null | wc -l)
echo '## md5 (installed)'
md5sum $P/manifest.json $P/app.js.bin $P/services/reciter.js.bin $P/libs/*.so
echo '## libs sizes'
ls -l $P/libs | tail -n +2
echo '## data dir'
ls -la /userdisk/miniapp/data/mini_app/pkg/8001654057944134/data | tail -n +2
ls -la /userdisk/secondary/miniapp/data/mini_app/pkg/8001654057944134/data | tail -n +2
echo '## database dir'
ls -la /userdisk/database | tail -n +2
echo '## memwords.db location'
find /userdisk -maxdepth 5 -name 'memwords.db' 2>/dev/null
echo '## memwords.db tables (app data dir)'
sqlite3 /userdisk/miniapp/data/mini_app/pkg/8001654057944134/data/memwords.db '.tables' 2>&1
echo '## processes'
ps w | grep -E 'miniapp|reciter' | grep -v grep
echo '## presetpkgs count (snapshot side, server)'
echo '(see server ls; not on device)'