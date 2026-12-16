echo '### pkg dir'
ls -d /userdisk/secondary/miniapp/data/mini_app/pkg/*702* 2>/dev/null
ls /userdisk/secondary/miniapp/data/mini_app/pkg/ 2>/dev/null | wc -l
D=/userdisk/secondary/miniapp/data/mini_app/pkg/8001707294117702
echo '### tree top'
ls -la $D 2>/dev/null
ls -la $D/a 2>/dev/null | head -12
echo '### file counts'
find $D -maxdepth 2 -type d 2>/dev/null | head -30
find $D/a -type f 2>/dev/null | wc -l
find $D/a -maxdepth 1 -name '*.js.bin' 2>/dev/null | wc -l
find $D/a -name '*.so' 2>/dev/null
find $D/a -maxdepth 1 -type d 2>/dev/null
echo '### manifest head'
head -c 1200 $D/a/manifest.json 2>/dev/null; echo
echo '### manifest md5'
md5sum $D/a/manifest.json $D/a/app.js.bin 2>/dev/null
echo '### so stat'
ls -la $D/a/libs $D/a/libs/* 2>/dev/null | head -30
for f in $(find $D/a -name '*.so' 2>/dev/null); do echo SO $f; sha256sum $f; md5sum $f; done
echo '### data dir'
ls -la $D/data 2>/dev/null | head -20
find $D/data -maxdepth 3 2>/dev/null | head -40
echo '### du'
du -sh $D $D/a $D/data 2>/dev/null
echo '### jsapi_dump'
ls -la /userdisk/jsapi_dump 2>/dev/null | grep -i littlep
ls /userdisk/jsapi_dump 2>/dev/null | wc -l
echo '### proc'
ps 2>/dev/null | grep -Ei 'miniapp|falcon' | head -10
echo '### maps littlep'
for p in $(pidof miniapp 2>/dev/null); do echo PID $p; grep -i -E 'littlep|quickjs|falcon' /proc/$p/maps | head -20; grep -c . /proc/$p/maps; done
echo '### logs'
ls -la /userdisk/applog 2>/dev/null | head -20
ls -la /var/log 2>/dev/null | head -30
echo '### mini_app pkg list count'
ls /userdisk/secondary/miniapp/data/mini_app/pkg/ 2>/dev/null
echo '### done'
