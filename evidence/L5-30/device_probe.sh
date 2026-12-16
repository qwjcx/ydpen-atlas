APP=8080212693101341
PKG=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP
echo '== pkg parent =='
ls -la /userdisk/secondary/miniapp/data/mini_app/pkg/ 2>&1 | head -60
echo '== app dir =='
ls -la "$PKG" 2>&1
echo '== b dir =='
ls -la "$PKG/b" 2>&1 | head -40
echo '== b file count =='
find "$PKG/b" -type f 2>/dev/null | wc -l
echo '== b dirs =='
find "$PKG/b" -maxdepth 2 -type d 2>/dev/null
echo '== b image count =='
find "$PKG/b/images" -type f 2>/dev/null | wc -l
echo '== manifest fields =='
head -c 320 "$PKG/b/manifest.json" 2>/dev/null; echo
echo '== md5 =='
md5sum "$PKG/b/manifest.json" "$PKG/b/app.js.bin" "$PKG/b/index-028280ad.js.bin" "$PKG/b/index_h.js.bin" "$PKG/b/vIndex-467baea1.js.bin" "$PKG/b/systemInfoManager-0a202f7a.js.bin" "$PKG/b/ScoreAndLabel-705b0d09.js.bin" 2>&1
echo '== so in b =='
find "$PKG/b" -name '*.so' 2>/dev/null | wc -l
echo '== app running? =='
ps 2>/dev/null | grep -E 'miniapp|falcon' | grep -v grep
echo '== maps =='
for p in $(ps 2>/dev/null | grep miniapp | grep -v grep | awk '{print $1}'); do echo "pid $p maps=$(wc -l < /proc/$p/maps 2>/dev/null)"; grep -c '8080212693101341' /proc/$p/maps 2>/dev/null; done
echo '== du =='
du -sk "$PKG" 2>/dev/null
echo '== end =='
