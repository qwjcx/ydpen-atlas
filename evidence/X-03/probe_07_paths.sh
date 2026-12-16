echo '== /uresource =='
ls -lad /uresource /userdisk/uresource 2>&1
grep -i uresource /proc/mounts || echo 'no uresource mount'
echo '== miniapp uid =='
ps w | grep -E '/usr/bin/miniapp' | grep -v grep | head -3
echo '== end =='