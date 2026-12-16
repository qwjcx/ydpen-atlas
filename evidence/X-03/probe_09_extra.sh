#!/bin/sh
# X-03 read-only extras: cache/uresource mount state/posture
echo '== /userdisk/.cache =='
ls -lad /userdisk/.cache 2>&1
echo '== /uresource =='
ls -la /uresource 2>&1
echo '== mounts uresource =='
grep -i uresource /proc/mounts || echo 'no uresource mount'
echo '== /userdisk/uresource stat =='
ls -ld /userdisk/uresource /userdisk/uresource/localdict /userdisk/uresource/localsound
echo '== /userdisk/resource =='
ls -lad /userdisk/resource 2>&1
echo '== tunes =='
readlink /etc/localtime; wc -c /etc/timezone; find /usr/share/zoneinfo -type f | sort
echo '== end =='