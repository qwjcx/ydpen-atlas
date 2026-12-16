APP=8080212693101341
PKG=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP
echo '== a =='
ls -la "$PKG/a" 2>&1 | head -40
echo '== a tree dirs =='
find "$PKG/a" -maxdepth 2 -type d 2>/dev/null | head -20
echo '== a file count =='
find "$PKG/a" -type f 2>/dev/null | wc -l
echo '== data =='
ls -la "$PKG/data" 2>&1 | head -20
echo '== find manifest.json =='
find "$PKG" -maxdepth 4 -name manifest.json 2>/dev/null
echo '== manifest head =='
M=$(find "$PKG" -maxdepth 4 -name manifest.json 2>/dev/null | head -1); echo "manifest=$M"; head -c 360 "$M" 2>/dev/null; echo
echo '== md5 =='
D=$(dirname "$M"); echo "dir=$D"; md5sum "$M" "$D/app.js.bin" "$D/index-028280ad.js.bin" "$D/index_h.js.bin" "$D/vIndex-467baea1.js.bin" 2>&1
echo '== so count =='
find "$D" -name '*.so' 2>/dev/null | wc -l
echo '== images count =='
find "$D" -path '*images*' -type f 2>/dev/null | wc -l
echo '== end =='
