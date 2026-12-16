#!/bin/sh
cd /userdisk/secondary/miniapp/data/mini_app/pkg/8001671616562847/b || exit 1
md5sum app.js.bin index.js.bin page.js.bin services/parentcontrol-service.js.bin manifest.json libs/*.so
ls -l app.js.bin index.js.bin page.js.bin services/parentcontrol-service.js.bin manifest.json libs/*.so
echo '--- data dir ---'
ls -la ../data
echo '--- databases ---'
ls -la /userdisk/database/ 2>&1 | head -20
ls -la /userdisk/database/parentcontrol.db /userdisk/database/studytimespan.db /userdisk/database/crashdmp.db 2>&1
echo '--- corefile ---'
ls -la /userdisk/corefile/ 2>&1 | head -10
echo done