echo '### ls pkg dir'
ls -d /userdisk/secondary/miniapp/data/mini_app/pkg/*9766* 2>/dev/null || echo 'no match 9766'
ls /userdisk/secondary/miniapp/data/mini_app/pkg/ 2>/dev/null | head -60
echo '### count'
ls /userdisk/secondary/miniapp/data/mini_app/pkg/ 2>/dev/null | wc -l
echo '### candidate dirs'
for d in /userdisk/secondary/miniapp/data/mini_app/pkg/8001660789649766 /userdata/secondary/miniapp/data/mini_app/pkg/8001660789649766; do echo "== $d"; ls -la "$d" 2>/dev/null | head; done
echo '### find any 9766'
find /userdisk /userdata -maxdepth 6 -iname '*8001660789649766*' 2>/dev/null | head -20
echo '### mini_app proc'
ps 2>/dev/null | grep -i mini | head -10
echo '### mount hints'
ls /userdata 2>/dev/null | head; ls /userdisk 2>/dev/null | head