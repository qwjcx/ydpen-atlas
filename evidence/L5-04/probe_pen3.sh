D=/userdisk/secondary/miniapp/data/mini_app/pkg/8001657101235091
echo '== a top =='
ls -la $D/a | head -40
echo '== a/libs =='
ls -la $D/a/libs
echo '== sizes =='
wc -c $D/a/libs/*.so
echo '== ELF header bytes =='
for f in $D/a/libs/*.so; do echo $f; od -An -tx1 -N24 $f; done
echo '== md5 =='
md5sum $D/a/libs/*.so
echo '== counts by dir =='
for sub in . images assets libs; do echo -n "$sub: "; find $D/a/$sub -maxdepth 1 -type f 2>/dev/null | wc -l; done
echo '== history json keys only =='
head -c 1 $D/data/translator_history.json; echo; node -e 1 2>/dev/null || true
grep -o '"[a-zA-Z_]*"' $D/data/translator_history.json | sort -u | head -20
echo '== applog =='
ls /userdata/applog 2>/dev/null | head
ls /userdisk/secondary/miniapp/data 2>/dev/null
ls /userdisk/secondary/miniapp 2>/dev/null
echo '== installed json files =='
find $D/a -name '*.json' -maxdepth 1