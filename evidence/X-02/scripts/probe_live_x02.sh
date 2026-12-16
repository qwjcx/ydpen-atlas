echo '== date =='
date
echo '== uptime =='
cat /proc/uptime
echo '== id =='
id
echo '== ps =='
ps w | grep -E 'ota_mgr|ota_download|update_engine|runOtaMgr|guardian_run /usr/bin/runOtaMgr' | grep -v grep
echo '== ota_mgr pid =='
P=$(pidof ota_mgr 2>/dev/null | awk '{print $1}'); echo pid=$P
if [ -n "$P" ]; then grep -E '^(Name|Uid|Gid|Threads|VmRSS)' /proc/$P/status; echo '--fd--'; ls -l /proc/$P/fd; echo '--maps--'; grep -E 'ota_mgr|libdmgr|libydhal_ota|libydubus|libcurl|libcrypto|libcjson|ota_shm_data' /proc/$P/maps; echo '--env--'; tr '\0' '\n' < /proc/$P/environ | grep -E '^(SLOT|CHK_URL|PATH)='; echo '--cmdline--'; tr '\0' ' ' < /proc/$P/cmdline; echo; fi
echo '== binaries =='
ls -l /usr/bin/ota_mgr /usr/bin/ota_download /usr/bin/update_engine /usr/lib/libydhal_ota.so /usr/lib/libdmgr.so.1 /usr/lib/libydubus_sender.so /usr/lib/libydubus_center.so
echo '== state files =='
ls -l /userdata/cfg/ota_shm_data /userdata/cfg/ota_finish /userdisk/update_ota.img /tmp/UpdateInfo /tmp/ota_boot /tmp/ota_filelock /tmp/foo.lock /tmp/client.crt /tmp/install.img /dev/shm/ota_mgr0 2>&1
echo '== dirs =='
ls -ld /tmp /userdata /userdata/cfg /userdata/applog /userdisk 2>&1
echo '== tmp ota items =='
ls -la /tmp | grep -E 'ota|UpdateInfo|install|foo|client'
echo '== cfg listing =='
ls -la /userdata/cfg | head -30
echo '== applog ota =='
ls -l /userdata/applog/ota.log 2>&1
echo '== ota_shm first 32 =='
od -An -tx1 -N 32 /userdata/cfg/ota_shm_data 2>&1
echo '== UpdateInfo =='
cat /tmp/UpdateInfo 2>&1; echo
echo '== mounts =='
cat /proc/mounts | grep -E 'userdata|userdisk| /tmp '
echo '== cmdline =='
tr ' ' '\n' < /proc/cmdline | grep -E 'slot|root='
echo '== misc display =='
/usr/bin/update_engine --misc=display 2>&1 | head -45
echo '== end =='
exit 0
