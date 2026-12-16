#!/bin/sh
# L4-07 live confirmation of ubus socket path state. Read-only.
echo "### NOW"
date
echo "### UBUS_SOCK_STATE"
ls -la /run/ubus 2>&1
ls -la /var/run/ubus/ 2>&1
stat /var/run/ubus/ubus.sock 2>&1
echo "### UBUS_LIST"
ubus list 2>&1 | head -10
echo "### UBUSD_FDS"
ls -l /proc/146/fd 2>&1 | head -25
echo "### PID_297"
cat /proc/297/comm 2>&1
echo "### USERDATA_SHM"
ls -la /userdata/shm 2>&1
echo "### SYSCONFIG"
cat /proc/351/comm 2>&1
echo "### END"
# end
