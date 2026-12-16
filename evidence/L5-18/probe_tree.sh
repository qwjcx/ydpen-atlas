# Read-only probe (stdin -> ssh 'sh -s'). Device paths only; nothing is written on the pen.
P=/userdisk/secondary/miniapp/data/mini_app/pkg/8001699004677776
echo '=== pkg top ==='
ls -la $P
echo '=== a subdirs ==='
find $P/a -type d
echo '=== a file count / kinds ==='
find $P/a -type f | wc -l
find $P/a -type f | sed 's/.*\.//' | sort | uniq -c | sort -rn
echo '=== a bytes (sum of file sizes) ==='
find $P/a -type f -exec stat -c %s {} + | awk '{s+=$1} END {print s}'
echo '=== a libs ==='
ls -l $P/a/libs
md5sum $P/a/libs/*.so
sha256sum $P/a/libs/*.so
echo '=== manifest head ==='
head -c 160 $P/a/manifest.json; echo
md5sum $P/a/manifest.json
echo '=== jsapi_dump ==='
ls -l /userdisk/jsapi_dump/ | grep -i ai_camera
echo '=== a md5 list ==='
cd $P/a && find . -type f | sort | xargs md5sum
echo '=== data dirs ==='
find $P/data -type d | head -30
echo '=== data file count / kinds / bytes ==='
find $P/data -type f | wc -l
find $P/data -type f | sed 's/.*\.//' | sort | uniq -c
find $P/data -type f -exec stat -c %s {} + | awk '{s+=$1} END {print s}'
for d in $P/data/camera/*; do echo "$(basename $d) $(find $d -type f | wc -l) $(find $d -type f -exec stat -c %s {} + 2>/dev/null | awk '{s+=$1} END {print s+0}')"; done
echo done
