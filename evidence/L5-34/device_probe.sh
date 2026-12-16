APP=8080272425914438
PKG=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP
echo '== pkg parent =='
ls -la /userdisk/secondary/miniapp/data/mini_app/pkg/ 2>&1 | head -60
echo '== app dir =='
ls -la "$PKG" 2>&1
echo '== find manifest =='
find "$PKG" -maxdepth 3 -name manifest.json 2>/dev/null
M=$(find "$PKG" -maxdepth 3 -name manifest.json 2>/dev/null | head -1)
echo "manifest=$M"
[ -n "$M" ] || { echo 'no manifest'; exit 0; }
D=$(dirname "$M"); echo "dir=$D"
head -c 400 "$M" 2>/dev/null; echo
echo '== slot file counts =='
echo "files=$(find "$D" -type f 2>/dev/null | wc -l)"
echo "jsbin=$(find "$D" -name '*.js.bin' 2>/dev/null | wc -l)"
echo "so=$(find "$D" -name '*.so' 2>/dev/null | wc -l)"
echo "img=$(find "$D" -path '*images*' -type f 2>/dev/null | wc -l)"
echo '== dirs =='
find "$D" -maxdepth 3 -type d 2>/dev/null | head -30
echo '== du =='
du -sk "$D" 2>/dev/null
echo '== so list =='
find "$D" -name '*.so' -exec ls -l {} \; 2>/dev/null
echo '== md5 key files =='
md5sum "$D/manifest.json" "$D/app.js.bin" "$D/services/settings.js.bin" "$D/SettingManager-41d1e6fb.js.bin" "$D/legalMixin-3ea8c288.js.bin" "$D/brightnessMixin-a66e1e5e.js.bin" "$D/wifi.js.bin" 2>&1
find "$D" -name '*.so' -exec md5sum {} \; 2>/dev/null
echo '== data dir =='
ls -la "$PKG/data" 2>&1 | head -20
echo '== running procs =='
ps 2>/dev/null | grep -E 'miniapp|falcon' | grep -v grep
echo '== maps hit =='
for p in $(ps 2>/dev/null | grep miniapp | grep -v grep | awk '{print $1}'); do echo "pid $p maps=$(wc -l < /proc/$p/maps 2>/dev/null)"; echo "hits=$(grep -c '8080272425914438' /proc/$p/maps 2>/dev/null)"; done
echo '== end =='