APP=8080262605498742
D=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP/b
echo '== libs ls =='
ls -l "$D/libs/" 2>&1
echo '== libs sha256 =='
sha256sum "$D"/libs/*.so 2>&1
echo '== manifest size/md5 =='
wc -c "$D/manifest.json" 2>&1
md5sum "$D/manifest.json" 2>&1
echo '== manifest so cert entries =='
grep -o '"libs/[^"]*\.so":{[^}]*}' "$D/manifest.json" 2>&1
echo '== all root+service js.bin md5 =='
md5sum "$D"/*.js.bin "$D"/services/*.js.bin 2>&1
echo '== images md5 list =='
cd "$D" && find images -type f | sort | xargs md5sum 2>&1
echo '== images combined =='
cd "$D" && find images -type f | sort | xargs md5sum | md5sum
echo '== end =='
