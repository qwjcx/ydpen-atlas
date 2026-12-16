APP=8080272425914438
D=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP/a
echo '== maps lines (unique file paths) =='
grep '8080272425914438' /proc/260/maps 2>/dev/null | awk '{print $6}' | sort -u | head -30
echo '== data/database listing =='
ls -la "$D/../data/database" 2>&1 | head -20
echo '== adb/debug props =='
getprop 2>/dev/null | grep -iE 'adb|debug|usb' | head -25
echo '== installed md5 list =='
cd "$D" && find . -type f 2>/dev/null | sort | xargs md5sum 2>/dev/null
echo '== end =='