#!/bin/sh
# Read-only live capture of autostart hooks (project-period) on the pen.
# Run: ssh -i <ssh-key> -p 2222 root@<pen-ip> 'sh -s' < scripts/collect_live_hooks.sh
echo '### UPTIME_BTIME'
date
date +%s
uname -r
cat /proc/uptime
grep btime /proc/stat
echo '### INITD_SHA256'
sha256sum /etc/init.d/S??* 2>/dev/null
echo '### HOOK_PROC_STARTTIME'
for p in $(ls /proc | grep -E '^[0-9]+$'); do
  [ -r /proc/$p/stat ] || continue
  cmd=$(tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null)
  case "$cmd" in
    *mitm*|*ssh_boot*|*sshd*|*antishutdown*|*skip_login*|*power_lost*|*input-event-daemon*|*guardian_run*ubusd*|*runDictPen*|*miniapp*)
      ticks=$(awk '{print $22}' /proc/$p/stat)
      echo "$p $ticks ${cmd}"
      ;;
  esac
done
echo '### HOOK_FILES'
for f in /userdata/rockchip-test/power_lost_test.sh /userdisk/skip_re/skip_login.sh /userdisk/ssh/ssh_boot.sh /userdisk/ssh/install_boot.sh /userdisk/antishutdown.sh /userdisk/antishutdown_off.sh /userdisk/mitm_boot.sh /userdisk/mitm_watchdog.sh; do
  echo "==== $f"
  if [ -f "$f" ]; then
    echo "bytes=$(wc -c < $f)"
    sha256sum "$f"
    cat "$f"
  else
    echo '(absent)'
  fi
done
echo '### DIRS'
ls -la /userdata/rockchip-test /userdisk/skip_re /userdisk/ssh 2>&1
echo '### MITM_BOOT_HEAD'
cat /userdisk/mitm_boot.sh 2>/dev/null | head -30
echo '### END'