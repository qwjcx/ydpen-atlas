echo '== date'
date -u
echo '== uname'
uname -a
echo '== mounts'
cat /proc/mounts
echo '== df_h'
df -h
echo '== df_k'
df -k
echo '== swaps'
cat /proc/swaps
echo '== meminfo'
grep -E 'MemTotal|MemFree|MemAvailable|SwapTotal|SwapFree|Shmem' /proc/meminfo
echo '== swappiness'
cat /proc/sys/vm/swappiness
echo '== mountinfo'
cat /proc/self/mountinfo
echo '== links'
ls -ld /data /userdata /userdisk /linuxrc /media/sdcard0 /mnt /tmp /run /dev/shm /etc/hosts /etc/ssl/certs/ca-certificates.crt /etc/asound.conf /etc/input-event-daemon.conf 2>&1
echo '== readlink'
readlink /data; readlink -f /data; readlink /linuxrc
echo '== stat'
stat -c '%n|%F|%s|%a|%u:%g|dev=%D|ino=%i' / /userdata /userdisk /tmp /run /dev/shm /etc/hosts /etc/ssl/certs/ca-certificates.crt /etc/asound.conf /etc/input-event-daemon.conf /etc/asound.conf.VOrange-dvt /userdata/cfg/input-event-daemon.conf /userdisk/mitm_state/hosts.new /userdisk/mitm_ca/ca-bundle-merged.crt 2>&1
echo '== sha256'
sha256sum /etc/fstab /etc/fstab_userdisk /etc/hosts /etc/asound.conf /etc/input-event-daemon.conf /etc/asound.conf.VOrange-dvt /etc/ssl/certs/ca-certificates.crt /userdata/cfg/input-event-daemon.conf /userdisk/mitm_state/hosts.new /userdisk/mitm_ca/ca-bundle-merged.crt 2>&1
echo '== dirs_stat'
stat -c '%n|%F|%s|%a|%u:%g' /etc /etc/ssl /etc/ssl/certs /userdisk/mitm_ca /userdisk/mitm_state /userdata/cfg /userdisk/swap 2>&1
echo '== swapfile_stat'
stat -c '%n|%F|%s|%a|%u:%g|blocks=%b' /userdisk/swap/swap.file 2>&1
echo '== filesystems'
grep -E 'overlay|erofs|ext4|tmpfs|squashfs' /proc/filesystems
echo '== overlay_mounts_count'
grep -c ' overlay ' /proc/mounts
ls /system/lib/modules | grep -i overlay || echo no_overlay_ko
echo '== overlay_modules'
grep -c overlay /proc/modules
echo '== erofs_dmesg'
dmesg | grep -iE 'erofs|VFS: Mounted root|EXT4-fs.*mount' | head -30
echo '== procs'
ps -eo pid,args 2>/dev/null | grep -iE 'mitm_watchdog|mitm_server' | grep -v grep | head -10
echo '== scripts_hit'
find /userdisk /userdata -maxdepth 3 -name '*.sh' 2>/dev/null | while read f; do grep -Il -E 'hosts.new|ca-bundle-merged|mitm_ca|mitm_state' "$f" 2>/dev/null; done | head -20
echo '== eof'