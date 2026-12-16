#!/bin/sh
echo '### INITD_LIST'
ls -l /etc/init.d
echo '### RC_LINKS'
ls -l /etc/rc*.d 2>&1 | head -60
echo '### INITTAB'
cat /etc/inittab 2>&1
for f in /etc/init.d/rcS /etc/init.d/rcK /etc/init.d/S01systeminit /etc/init.d/S22-app-launcher /etc/init.d/S50launcher /etc/init.d/S22syslogd /etc/init.d/S23klogd /etc/init.d/S41dhcpcd /etc/init.d/S49ntp /etc/init.d/S80dnsmasq /etc/init.d/S99crond /etc/init.d/S99input-event-daemon; do
  echo "===== $f"
  cat "$f" 2>&1
  echo
done
echo '### GREP_WHO_STARTS'
grep -rn -E 'guardian_run|dbus-daemon|rkaiq_3A_server|runDbus|ubusd|miniapp|wpa_supplicant|wifi-manager' /etc/init.d /etc/rc* /etc/profile /etc/profile.d /usr/bin/run* 2>/dev/null | grep -v -E '^/usr/bin/run[A-Z_a-z]*:[0-9]+:.*#' | head -120
echo '### END'