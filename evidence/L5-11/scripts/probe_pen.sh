#!/bin/sh
echo '=== pkg dir ==='
ls -la /userdisk/secondary/miniapp/data/mini_app/pkg/8001671616562847/ 2>&1
for d in /userdisk/secondary/miniapp/data/mini_app/pkg/8001671616562847/*/; do echo "=== $d"; ls -la "$d" 2>&1; done
echo '=== find all under pkg app ==='
find /userdisk/secondary/miniapp/data/mini_app/pkg/8001671616562847 -maxdepth 3 2>&1 | head -80
echo '=== userdata candidates ==='
ls -la /userdata 2>&1 | head -30
ls -la /userdata/secondary/miniapp/data/mini_app/pkg/ 2>&1 | head -10
echo '=== data dir ==='
ls -laR /userdisk/secondary/miniapp/data/mini_app/pkg/8001671616562847/data 2>&1 | head -60
echo '=== processes ==='
ps w 2>/dev/null | grep -i -E 'miniapp|parent' | grep -v grep | head -10
echo '=== done ==='