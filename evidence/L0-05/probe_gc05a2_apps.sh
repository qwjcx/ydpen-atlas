#!/bin/sh
echo '=== 1 app inventory (pkg dirs) ==='
for d in /userdisk/secondary/miniapp/data/mini_app/pkg/*/; do id=$(basename $d); n=''; for s in a b; do f=$d/$s/manifest.json; [ -f "$f" ] && n=$(grep -a -o '"appName"[^,]*' $f | head -1); done; echo "$id $n"; done
echo '=== 2 apps JS bytes containing camera manager atoms (UTF-16 atoms, NUL-stripped) ==='
for f in /userdisk/secondary/miniapp/data/mini_app/pkg/*/*/*.js.bin; do if tr -d '\000' < "$f" 2>/dev/null | grep -a -q -E 'getCameraManager|onTakepictureFinish|getTakepictureRusult'; then echo "$f"; fi; done | sed 's#/userdisk/secondary/miniapp/data/mini_app/pkg/##'
echo '=== 3 AI拍照 (8001699004677776) JS camera atoms ==='
for f in /userdisk/secondary/miniapp/data/mini_app/pkg/8001699004677776/a/*.js.bin; do r=$(tr -d '\000' < "$f" 2>/dev/null | strings -n 4 | grep -a -E 'Camera|camera|Takepicture|takepicture|TakePhoto' | sort -u | head -12); if [ -n "$r" ]; then echo "-- $(basename $f)"; echo "$r"; fi; done | head -100
echo '=== 4 AI拍照 libs ==='
ls /userdisk/secondary/miniapp/data/mini_app/pkg/8001699004677776/a/libs 2>/dev/null | head -20
echo '=== 5 done ==='