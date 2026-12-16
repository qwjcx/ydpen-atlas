#!/bin/sh
# L0-08 read-only extra probe: phy caps, logs, tool versions
echo ==iw_phy==; iw phy0 info 2>&1 | grep -E '^\s*(Band |Frequencies: [0-9]+ MHz|HT20/|HT40|Capabilities:)' | head -20
echo ==hcitool_dev==; hcitool dev 2>&1
echo ==dmesg_count_busy==; dmesg | grep -c 'pwr_set_busy'
echo ==dmesg_wireless_head==; dmesg | grep -iE 'bes2600|WLAN_RFKILL|BT_RFKILL|bluetooth|hci' | grep -v 'pwr_set_busy' | head -20
echo ==applog==; ls -l /data/applog/wpa.log /data/applog/wifimgr.log /data/applog/btmgr.log 2>&1
echo ==wpa_log==; sed -E 's/ssid[^ ]*/ssid=<redacted>/Ig; s/ESSID[^ ]*/ESSID=<redacted>/Ig' /data/applog/wpa.log 2>&1 | head -20
echo ==recovery_log==; ls -l /userdata/syslog/recovery_wifi_bt.log 2>&1; cat /userdata/syslog/recovery_wifi_bt.log 2>&1
echo ==net_sysctl==; cat /proc/sys/net/ipv4/ip_forward 2>&1; cat /sys/class/net/wlan0/carrier 2>&1
echo ==tool_versions==
wpa_supplicant -v 2>&1 | head -1
hostapd -v 2>&1 | head -1
dnsmasq --version 2>&1 | head -1
dhcpcd --version 2>&1 | head -1
bluealsa --version 2>&1 | head -1
/usr/libexec/bluetooth/bluetoothd -v 2>&1 | head -1
btmgmt --version 2>&1 | head -1
hciattach 2>&1 | head -2
echo ==end==