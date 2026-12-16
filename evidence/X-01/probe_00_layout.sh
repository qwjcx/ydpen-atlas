#!/system/bin/sh
# X-01 read-only probe 00: connectivity, mounts, top-level layout
echo '== uname =='; uname -srm
echo '== mounts =='; mount 2>/dev/null | grep -E 'userdata|userdisk| /data ' | head -20
echo '== root dirs =='; ls -la /userdata /userdisk /data 2>&1 | head -120
echo '== df =='; df -k /userdata /userdisk /data 2>&1 | head -10
echo '== du top =='; du -sk /userdata/* /userdisk/* 2>/dev/null | sort -n | tail -40
echo DONE