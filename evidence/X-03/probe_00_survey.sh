#!/bin/sh
echo '== mounts =='
grep -E ' / | /userdisk | /oem | /userdata ' /proc/mounts
echo '== userdisk top =='
ls -la /userdisk
echo '== uresource top =='
ls -la /userdisk/uresource
echo '== counts =='
find /userdisk/uresource -type f 2>/dev/null | wc -l
find /userdisk/uresource -type l 2>/dev/null | wc -l
du -sb /userdisk/uresource 2>/dev/null
du -sk /userdisk/uresource/* 2>/dev/null
echo '== depth2 =='
find /userdisk/uresource -mindepth 2 -maxdepth 2 -type d | head -60
echo '== ext =='
find /userdisk/uresource -type f | sed 's/.*\.//' | sort | uniq -c | sort -rn | head -30
echo '== end =='