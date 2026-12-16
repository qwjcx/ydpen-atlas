echo '### date'
date
uname -srm; uptime
echo '### pkg dir count'
ls /userdisk/secondary/miniapp/data/mini_app/pkg/ 2>/dev/null | wc -l
ls -d /userdisk/secondary/miniapp/data/mini_app/pkg/8001678699362882 2>/dev/null || echo 'no match'
echo '### installed tree'
A=/userdisk/secondary/miniapp/data/mini_app/pkg/8001678699362882/a
ls "$A" 2>/dev/null | head -n 30
find "$A" -type f 2>/dev/null | wc -l
du -sk "$A" 2>/dev/null
ls -la /userdisk/secondary/miniapp/data/mini_app/pkg/8001678699362882/ 2>/dev/null | head -n 12
echo '### key file hashes'
for f in manifest.json app.js.bin index.js.bin; do echo -n "$f "; md5sum "$A/$f" 2>/dev/null | cut -d' ' -f1; done
echo '### aggregate md5 manifest (read-only pipe)'
cd "$A" && find . -type f | sed 's#^\./##' | LC_ALL=C sort | while read f; do echo "$(md5sum "$f" | cut -d' ' -f1)  $f"; done | md5sum
cd "$A" && find . -type f | sed 's#^\./##' | LC_ALL=C sort | while read f; do echo "$(md5sum "$f" | cut -d' ' -f1)  $f"; done | sha256sum
echo '### so files under package'
find "$A" -name '*.so' 2>/dev/null | wc -l
echo '### data dir'
ls -la /userdisk/secondary/miniapp/data/mini_app/pkg/8001678699362882/data 2>/dev/null | head -n 12
find /userdisk/secondary/miniapp/data/mini_app/pkg/8001678699362882/data -maxdepth 3 2>/dev/null | head -n 20
echo '### jsapi_dump entries for 2882'
ls /userdisk/jsapi_dump/ 2>/dev/null | grep -c 8001678699362882
echo '### miniapp proc and maps'
PID=$(pidof miniapp 2>/dev/null | awk '{print $1}')
echo "miniapp pid=$PID"
if [ -n "$PID" ] && [ -r "/proc/$PID/maps" ]; then grep -E 'quickjs|falcon|chinesebook|text_memory|text-memory' "/proc/$PID/maps" | awk '{print $6}' | sort -u | head -n 10; fi
echo '### applog'
ls -la /userdisk/applog 2>/dev/null | head -n 10
echo '### pkg appids present'
ls /userdisk/secondary/miniapp/data/mini_app/pkg/ 2>/dev/null | head -n 50