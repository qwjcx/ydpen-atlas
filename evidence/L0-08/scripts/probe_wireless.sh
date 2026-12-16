#!/bin/sh
# L0-08 read-only runtime probe (no device writes, no service changes)
echo ==date==; date
echo ==uname==; uname -a | sed -E 's/^(Linux )[^ ]+/\1<host>/'
echo ==pcba==; /usr/bin/get_pcba_version 2>&1
echo ==ps==; ps -ef | grep -E 'wpa_supplicant|wifi-manager|bt-manager|bluetoothd|bluealsa|dnsmasq|dhcpcd|btmgmt|hciattach|rkbtsource|hal-|bluemoon|besphy|wpa_conf|rk_wifibt' | grep -v grep
echo ==lsmod==; lsmod | grep -E 'bes2600|bluetooth|hci_uart|rfkill|cfg80211|mac80211|rfcomm'
echo ==net==; ls /sys/class/net
echo ==dev==; ls -l /dev/bes2600 /dev/rfkill /dev/ttyS1 /dev/ttyUSB* /dev/cdc* 2>&1
echo ==rfkill==; for f in /sys/class/rfkill/*; do echo "$f name=$(cat $f/name 2>/dev/null) type=$(cat $f/type 2>/dev/null) state=$(cat $f/state 2>/dev/null)"; done
echo ==sdio==; for d in /sys/bus/sdio/devices/*; do echo "$d vendor=$(cat $d/vendor 2>/dev/null) device=$(cat $d/device 2>/dev/null) class=$(cat $d/class 2>/dev/null) driver=$(basename $(readlink $d/driver 2>/dev/null))"; done
echo ==bes_params==; ls /sys/module/bes2600/parameters 2>&1; for p in /sys/module/bes2600/parameters/*; do echo "$p=$(cat $p 2>/dev/null)"; done | head -40
echo ==chadev==; cat /proc/devices | grep -E 'bes2600|rfcomm|bluetooth'
echo ==wlan_addr==; cat /sys/class/net/wlan0/address 2>&1; cat /sys/class/net/wlan0/operstate 2>&1; cat /sys/class/net/wlan0/flags 2>&1; cat /sys/class/net/wlan0/tx_queue_len 2>&1
echo ==iwconfig==; iwconfig wlan0 2>&1 | sed -E 's/ESSID:.*/ESSID:"<redacted>"/; s/Access Point: [0-9A-Fa-f:]+/Access Point: <ap-bssid>/'
echo ==iw_info==; iw dev wlan0 info 2>&1 | sed -E 's/ssid .*/ssid <redacted>/'
echo ==iw_link==; iw dev wlan0 link 2>&1 | sed -E 's/Connected to [0-9a-fA-F:]+/Connected to <ap-bssid>/; s/SSID:.*/SSID: <redacted>/'
echo ==phy_bands==; iw phy0 info 2>&1 | grep -E '^\s*(Band |Frequencies: [0-9]+ MHz|HT20/|HT40|Capabilities:)' | head -20
echo ==ip_wlan0==; ip -o addr show wlan0 2>&1 | sed -E 's/(inet |brd )[0-9.]+/\1<redacted>/g'
echo ==hci==; ls /sys/class/bluetooth 2>&1; (hciconfig -a 2>&1 | head -30 || true)
echo ==btmgmt==; (btmgmt info 2>&1 | sed -E 's/(name YDPen:)MEB[0-9A-Za-z]+/\1MEB0.../' | head -15 || true)
echo ==bt_proc==; ls /proc/bluetooth 2>&1; ls /proc/bluetooth/sleep 2>&1
echo ==lte_dev==; ls /dev/ttyUSB* /dev/ttyACM* /dev/cdc-wdm* /dev/wwan* 2>&1; ls /sys/class/net 2>&1
echo ==lte_dmesg==; dmesg | grep -iE 'quectel|ttyUSB|lte|wwan|cdc-wdm|qmi|rndis' | head -20
echo ==usb==; for d in /sys/bus/usb/devices/*; do [ -f $d/idVendor ] && echo "$(basename $d) idVendor=$(cat $d/idVendor) idProduct=$(cat $d/idProduct) product=$(cat $d/product 2>/dev/null)"; done
echo ==hal_bins==; ls -l /usr/bin/hal-wifi /usr/bin/hal-bt /usr/bin/hal-lte /usr/bin/hal-quectel /usr/bin/bt-manager /usr/bin/wifi-manager /usr/bin/bt_init.sh /usr/bin/ssid_change 2>&1; sha256sum /usr/bin/hal-wifi /usr/bin/hal-bt /usr/bin/hal-lte /usr/bin/hal-quectel /usr/bin/hal-rtc 2>&1
echo ==dnsmasq_fd==; ls -l /proc/1158/fd 2>&1 | head -15
echo ==wpa_cfg==; ls -l /userdata/cfg/wpa_supplicant.conf /userdata/cfg/wpa_supplicant.conf.bak /etc/wpa_supplicant.conf 2>&1; grep -cE '^(ctrl_interface|ap_scan|update_config|network)' /userdata/cfg/wpa_supplicant.conf 2>&1
echo ==data_cfg==; ls -l /data/cfg 2>&1 | grep -iE 'bes|wifi|bt'
echo ==firmware==; ls -l /usr/lib/firmware/bes* /usr/lib/firmware/best* /data/cfg/bes* 2>&1
echo ==service_files==; ls -l /etc/init.d/S40* /etc/init.d/S41* /etc/init.d/S80* 2>&1
echo ==end==