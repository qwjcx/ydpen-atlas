echo '== / =='
ls / 
echo '== /userdata =='
ls -ld /userdata /userdisk 2>&1
ls /userdata 2>&1 | head -30
echo '== search appid =='
find /userdata /userdisk -maxdepth 7 -iname '*8001657101235091*' 2>/dev/null | head -20
echo '== miniapp dirs =='
ls -d /userdisk/*miniapp* /userdata/*miniapp* 2>/dev/null
ls /userdisk/secondary/miniapp 2>/dev/null | head
ls /userdisk/secondary/miniapp/data 2>/dev/null | head
echo '== ps =='
ps | grep -E 'miniapp|falcon' | grep -v grep | head