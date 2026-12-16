APP=8080262605498742
PKG=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP
echo '== pkg parent (count) =='
ls /userdisk/secondary/miniapp/data/mini_app/pkg/ 2>/dev/null | wc -l
echo '== pkg parent sample names =='
ls /userdisk/secondary/miniapp/data/mini_app/pkg/ 2>/dev/null | head -40
echo '== app dir =='
ls -la "$PKG" 2>&1
echo '== find manifest =='
find "$PKG" -maxdepth 4 -name manifest.json 2>/dev/null
M=$(find "$PKG" -maxdepth 4 -name manifest.json 2>/dev/null | head -1)
echo "manifest=$M"
D=$(dirname "$M")
echo "dir=$D"
echo '== manifest head =='
head -c 300 "$M" 2>/dev/null; echo
echo '== file count =='
find "$D" -type f 2>/dev/null | wc -l
echo '== dirs =='
find "$PKG" -maxdepth 3 -type d 2>/dev/null | head -30
echo '== images =='
find "$D" -path '*images*' -type f 2>/dev/null | wc -l
echo '== so =='
find "$D" -name '*.so' 2>/dev/null
echo '== data dir =='
ls -la "$PKG/data" 2>&1 | head -20
echo '== md5 ==='
md5sum "$M" "$D/app.js.bin" "$D/index.js.bin" "$D/index-7f371be0.js.bin" "$D/apolloIndex-74893d03.js.bin" "$D/spellManager-3114ff1a.js.bin" "$D/services/spell.js.bin" "$D/Constant-bf9918fe.js.bin" 2>&1
echo '== md5 so =='
for f in $(find "$D" -name '*.so' 2>/dev/null); do md5sum "$f"; done
echo '== du =='
du -sk "$PKG" 2>/dev/null
echo '== ps miniapp/falcon =='
ps 2>/dev/null | grep -E 'miniapp|falcon' | grep -v grep
echo '== maps hit =='
for p in $(ps 2>/dev/null | grep miniapp | grep -v grep | awk '{print $1}'); do echo "pid $p maps_lines=$(wc -l < /proc/$p/maps 2>/dev/null) appid_hits=$(grep -c '8080262605498742' /proc/$p/maps 2>/dev/null)"; done
echo '== userdata alternative =='
ls -d /userdata/secondary/miniapp/data/mini_app/pkg/$APP 2>&1
echo '== end =='
