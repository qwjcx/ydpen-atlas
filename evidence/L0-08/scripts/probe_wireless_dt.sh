#!/bin/sh
# L0-08 read-only DT / service probe
echo ==dt_names==; for n in wireless-wlan wireless-bluetooth; do echo "$n compatible=$(tr -d '\000' < /proc/device-tree/$n/compatible 2>/dev/null) status=$(tr -d '\000' < /proc/device-tree/$n/status 2>/dev/null) pinctrl-names=$(tr -d '\000' < /proc/device-tree/$n/pinctrl-names 2>/dev/null) clock-names=$(tr -d '\000' < /proc/device-tree/$n/clock-names 2>/dev/null)"; done
echo ==dt_wlan_strings==; for f in wifi_chip_type compatible status pinctrl-names name; do echo "wireless-wlan/$f=$(tr -d '\000' < /proc/device-tree/wireless-wlan/$f 2>/dev/null)"; done
echo ==dt_bt_strings==; for f in compatible status pinctrl-names clock-names name; do echo "wireless-bluetooth/$f=$(tr -d '\000' < /proc/device-tree/wireless-bluetooth/$f 2>/dev/null)"; done
echo ==dt_wlan_hex==; for f in WIFI,host_wake_irq WIFI,host_wakeup_wifi WIFI,poweren_gpio pinctrl-0; do printf 'wireless-wlan/%s=' "$f"; od -An -tx1 /proc/device-tree/wireless-wlan/$f | tr -d ' \n'; echo; done
echo ==dt_bt_hex==; for f in BT,reset_gpio uart_rts_gpios clocks pinctrl-0 pinctrl-1; do printf 'wireless-bluetooth/%s=' "$f"; od -An -tx1 /proc/device-tree/wireless-bluetooth/$f | tr -d ' \n'; echo; done
echo ==sdio_drv==; ls /sys/bus/sdio/drivers 2>&1; cat /sys/bus/sdio/devices/mmc1:0001:1/uevent 2>&1
echo ==tty_drv==; ls -l /sys/class/tty/ttyS1/device/driver 2>&1; cat /sys/class/tty/ttyS1/uartclk 2>/dev/null
echo ==bes_holders==; ls /sys/module/bes2600/holders 2>&1
echo ==syscfg==; sys_config wifi 2>&1; sys_config bt 2>&1
echo ==cmdlines==; tr '\000' ' ' < /proc/545/cmdline 2>&1; echo; tr '\000' ' ' < /proc/1158/cmdline 2>&1; echo; tr '\000' ' ' < /proc/1641/cmdline 2>&1; echo
echo ==udp_ports_hex==; cat /proc/net/udp 2>/dev/null | awk 'NR>1 {print $2}' | head -10
echo ==dbus_ubus==; ls -l /var/run/dbus/system_bus_socket 2>&1; ps -ef | grep -E 'dbus-daemon|ubusd' | grep -v grep | head -6
echo ==ubus_list==; (ubus list 2>&1 | head -40 || true)
echo ==symlinks==; ls -ld /data 2>&1; readlink -f /data 2>&1
echo ==end==