#!/bin/sh
echo '### PROC_NET_UNIX'
cat /proc/net/unix
echo '### PROC_NET_TCP'
cat /proc/net/tcp
echo '### PROC_NET_TCP6'
cat /proc/net/tcp6
echo '### PROC_NET_UDP'
cat /proc/net/udp
echo '### PROC_NET_UDP6'
cat /proc/net/udp6
echo '### NETSTAT_TOOLS'
which netstat ss lsof 2>&1
echo '--- netstat -ltnp'
netstat -ltnp 2>&1 | head -60
echo '--- netstat -lunp'
netstat -lunp 2>&1 | head -40
echo '--- netstat -lxnp'
netstat -lxnp 2>&1 | head -120
echo '### RUNTIME_DIRS'
ls -la /var/run /run /var/run/dbus /var/run/wpa_supplicant /tmp /dev/shm 2>&1 | head -120
echo '### END'