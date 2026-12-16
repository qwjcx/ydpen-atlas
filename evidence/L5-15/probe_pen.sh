#!/bin/sh
APP=/userdisk/secondary/miniapp/data/mini_app/pkg/8001679380845889
echo "=== probe time ==="
date
echo "=== installed tree ==="
echo "files: $(find $APP -type f 2>/dev/null | wc -l)"
echo "dirs: $(find $APP -type d 2>/dev/null | wc -l)"
echo "top:"; ls -la $APP 2>&1
echo "b entries count: $(ls $APP/b 2>/dev/null | wc -l)"
echo "b entries sample:"; ls $APP/b 2>/dev/null | head -12
echo "=== hashes ==="
md5sum $APP/b/manifest.json $APP/b/app.js.bin 2>&1
sha256sum $APP/b/manifest.json $APP/b/app.js.bin 2>&1
echo "=== libs ==="
find $APP/b -name '*.so' -exec ls -l {} \; 2>&1
find $APP/b -name '*.so' -exec md5sum {} \; 2>&1
find $APP/b -name '*.so' -exec sha256sum {} \; 2>&1
echo "=== manifest fields ==="
head -c 260 $APP/b/manifest.json 2>&1; echo
echo "=== non-b files under appid ==="
find $APP -maxdepth 3 -not -path '*/b/*' 2>/dev/null | head -40
echo "=== data dirs / db ==="
ls -la $APP/data 2>&1
find $APP -maxdepth 5 -name '*.db' -exec ls -l {} \; 2>&1 | head -10
echo "=== process ==="
echo "pidof miniapp: $(pidof miniapp 2>&1)"
for p in $(pidof miniapp); do
  echo "pid=$p quickjs_maps=$(grep -c libquickjs.so /proc/$p/maps 2>/dev/null) falcon_maps=$(grep -c libfalcon.so /proc/$p/maps 2>/dev/null) dictation_maps=$(grep -ci dictation /proc/$p/maps 2>/dev/null)"
done
echo "=== jsapi_dump ==="
ls -l /userdisk/jsapi_dump 2>/dev/null | grep -i dictation | head -5
echo "=== logs ==="
ls /var/log 2>/dev/null | head -20
grep -il dictation /var/log/* 2>/dev/null | head -10
echo "=== dictation resources ==="
ls -ld /userdisk/resource/Dictation 2>&1
ls /userdisk/resource/Dictation 2>/dev/null | head -10
ls -l /userdisk/miniapp/config/dictationTag.json 2>&1
echo "=== done ==="
