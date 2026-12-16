APP=8080282888534774
PKG=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP
echo "== pkg parent apps =="
ls /userdisk/secondary/miniapp/data/mini_app/pkg/ | wc -l
echo "== app dir =="
ls -la "$PKG"
echo "== a files =="
find "$PKG/a" -type f | wc -l
echo "== a ext counts =="
find "$PKG/a" -type f | awk -F. '{print $NF}' | sort | uniq -c
echo "== a libs =="
ls -la "$PKG/a/libs"
echo "== a assets =="
ls -la "$PKG/a/assets"
echo "== a data =="
ls -la "$PKG/data"
echo "== manifest head =="
head -c 360 "$PKG/a/manifest.json"; echo
echo "== md5 key files =="
md5sum "$PKG/a/manifest.json" "$PKG/a/app.js.bin" "$PKG/a/index.js.bin" "$PKG/a/index-b3373bcf.js.bin" "$PKG/a/vIndex-2455bdd4.js.bin" "$PKG/a/apolloIndex-86400f54.js.bin" "$PKG/a/systemInfoManager-7599e3d2.js.bin"
echo "== md5 so =="
md5sum "$PKG/a/libs/libbusiness_verify_235409165.so" "$PKG/a/libs/libjsapi_verify_235409165.so"
echo "== sizes so =="
ls -l "$PKG/a/libs/libbusiness_verify_235409165.so" "$PKG/a/libs/libjsapi_verify_235409165.so"
echo "== miniapp procs =="
ps | grep miniapp | grep -v grep
echo "== maps =="
P=$(pidof miniapp | awk '{print $1}')
echo "miniapp_pid=$P"
wc -l < /proc/$P/maps
echo "maps_appid_hits=$(grep -c 8080282888534774 /proc/$P/maps)"
echo "maps_verify_hits=$(grep -ci verify /proc/$P/maps)"
echo "== du =="
du -sk "$PKG" 2>/dev/null
echo "== end =="
