#!/bin/sh
echo '### SYSLOG_CONF'
cat /etc/syslog.conf 2>&1
echo '### USERS'
grep -E '^(root|dbus|dhcpcd|nobody)' /etc/passwd 2>&1
echo '### GROUPS'
grep -E '^(root|dbus|dhcpcd)' /etc/group 2>&1
echo '### DHCPCD_CONF_NO_SECRET'
grep -vE '^\s*(#|$)' /etc/dhcpcd.conf 2>&1 | head -40
echo '### DNSMASQ_CONF'
grep -vE '^\s*(#|$)' /etc/dnsmasq.conf 2>&1 | head -40
echo '### WPAS_CONF_KEYS_ONLY'
grep -E '^(ctrl_interface|update_config|country|network|ssid|key_mgmt|scan_ssid)=' /etc/wpa_supplicant.conf 2>&1 | sed -E 's/^(ssid|psk|password)=.*/\1=<redacted>/' | head -30; echo '---user copy keys'; grep -E '^(ctrl_interface|update_config)=' /userdata/cfg/wpa_supplicant.conf 2>&1 | head
echo '### APP_CRASH_STATE'
ls -l /tmp/app_crash_time /tmp/app_crash_count 2>&1; cat /tmp/app_crash_time 2>&1; echo; cat /tmp/app_crash_count 2>&1
echo '### RUN_TMP_FLAGS'
ls -la /tmp/MiniappCreateFinishFlag /tmp/.rkaiq_3A /tmp/aiq0.lock /tmp/aiq1.lock /tmp/SecondaryStartupFlag /tmp/SecondaryStartupReady 2>&1
echo '### GREP_RESPAWN_MESSAGES'
grep -a -c 'Success for waitting' /userdata/syslog/messages 2>&1; grep -a -c 'will start' /userdata/syslog/messages 2>&1
echo '### GREP_CONSOLE_LOGS'
ls -la /dev/console /var/log 2>&1 | head -30
echo '### GUARDIAN_ENV'
tr '\0' '\n' < /proc/136/environ 2>&1 | grep -E '^(PATH|PWD|HOME)=' 
echo '### SHELL'
ls -l /bin/sh; ls -l /usr/bin/miniapp
echo '### END'