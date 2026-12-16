#!/bin/sh
echo '### PCBA'
get_pcba_version 2>&1
echo '### SYS_CONFIG'
sys_config wifi 2>&1; sys_config bt 2>&1; sys_config sku 2>&1
echo '### MODEL'
cat /proc/device-tree/model 2>&1; echo
echo '### CMDLINE'
cat /proc/cmdline
echo '### SOCKET_MODES'
ls -la /var/run/ubus /run/ubus /var/run/miniapp-dbg.socket /dev/log /var/run/dbus/system_bus_socket /var/run/wpa_supplicant 2>&1
echo '### END'