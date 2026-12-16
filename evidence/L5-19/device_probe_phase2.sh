B=/userdisk/secondary/miniapp/data/mini_app/pkg/8001707294117702/b
echo '### b top'
ls -la $B | head -20
echo '### b counts'
echo total_files=$(find $B -type f | wc -l)
echo root_js_bin=$(find $B -maxdepth 1 -name '*.js.bin' | wc -l)
echo all_js_bin=$(find $B -name '*.js.bin' | wc -l)
echo png=$(find $B -name '*.png' | wc -l)
echo gif=$(find $B -name '*.gif' | wc -l)
echo mp3=$(find $B -name '*.mp3' | wc -l)
echo wav=$(find $B -name '*.wav' | wc -l)
echo so=$(find $B -name '*.so' | wc -l)
echo dirs=$(find $B -maxdepth 1 -type d | tr '\n' ' ')
echo '### b sizes'
du -sh $B
echo '### manifest'
ls -la $B/manifest.json $B/app_icon.png 2>&1
md5sum $B/manifest.json $B/app.js.bin 2>&1
echo '### manifest fields'
grep -o '"version":"[^"]*"' $B/manifest.json | head -2
grep -o '"appName":"[^"]*"' $B/manifest.json | head -2
grep -o '"appid":"[^"]*"' $B/manifest.json | head -2
echo cert_count_approx=$(grep -o '"md5":' $B/manifest.json | wc -l)
echo '### libs'
ls -la $B/libs
for f in $B/libs/*.so; do echo SO $f; sha256sum $f; md5sum $f; done
echo '### jsapi_dump so'
ls -la /userdisk/jsapi_dump/8001707294117702* 2>&1
sha256sum /userdisk/jsapi_dump/8001707294117702* 2>&1
echo '### data summary'
D=/userdisk/secondary/miniapp/data/mini_app/pkg/8001707294117702/data
for s in $D/*; do echo SUB $s; ls -1 $s 2>/dev/null | wc -l; du -sh $s 2>/dev/null; done
ls -la $D/sharedpreferences 2>&1 | head -20
echo '### logs'
ls -la /userdisk/applog 2>/dev/null | head -5; ls -la /tmp 2>/dev/null | grep -Ei 'applog|miniapp|falcon' | head -10
echo '### proc cmdline'
tr '\0' ' ' < /proc/222/cmdline; echo
echo done2
