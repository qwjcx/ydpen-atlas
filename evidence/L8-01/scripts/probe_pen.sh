#!/bin/sh
# L8-01 read-only live probe (pipe to: ssh ... root@<pen-ip> 'sh -s')
echo == identity ==
id
echo == time/uptime ==
date
cut -d' ' -f1 /proc/uptime
echo == kernel ==
uname -r
echo == miniapp process ==
for p in $(pidof miniapp); do echo PID=$p; grep -E '^(Name|Uid|Gid|CapEff|CapBnd|NoNewPrivs):' /proc/$p/status; done
echo == adbd process count ==
pidof adbd | wc -w
echo == mount lines ==
grep -E ' /(userdata|userdisk|tmp|run|dev/shm|oem|) ' /proc/mounts
echo == directory modes ==
stat -c '%a %u %g %n' / /userdata /userdisk /tmp /dev/shm /run /oem /etc/miniapp/jsapis /oem/secondary/etc/miniapp/jsapis /etc/miniapp/resources/cfg.json 2>&1
echo == app pkg count ==
ls /userdisk/secondary/miniapp/data/mini_app/pkg | wc -l
echo == sample app dir modes ==
for d in $(ls /userdisk/secondary/miniapp/data/mini_app/pkg | head -5); do stat -c '%a %u %g %n' /userdisk/secondary/miniapp/data/mini_app/pkg/$d /userdisk/secondary/miniapp/data/mini_app/pkg/$d/a /userdisk/secondary/miniapp/data/mini_app/pkg/$d/b /userdisk/secondary/miniapp/data/mini_app/pkg/$d/data 2>/dev/null; done
echo == non-root owned under pkg ==
find /userdisk/secondary/miniapp/data/mini_app/pkg -maxdepth 5 ! -uid 0 2>/dev/null | wc -l
echo == non-root owned under mini_app data ==
find /userdisk/secondary/miniapp/data -maxdepth 4 ! -uid 0 2>/dev/null | wc -l
echo "== world-writable counts (regular files/dirs, symlinks excluded) =="
echo -n 'usr: '; find /usr -xdev ! -type l -perm -0002 2>/dev/null | wc -l
echo -n 'etc: '; find /etc -xdev ! -type l -perm -0002 2>/dev/null | wc -l
echo -n 'rootfs: '; find / -xdev ! -type l -perm -0002 2>/dev/null | wc -l
echo -n 'userdisk-secondary: '; find /userdisk/secondary -xdev ! -type l -perm -0002 2>/dev/null | wc -l
echo -n 'userdata: '; find /userdata -xdev ! -type l -perm -0002 2>/dev/null | wc -l
echo -n 'userdisk-root: '; find /userdisk -maxdepth 1 -xdev ! -type l -perm -0002 2>/dev/null | wc -l; echo '  (project-period working files; not original firmware baseline)'
echo == rootfs world-writable entries ==
find / -xdev ! -type l -perm -0002 2>/dev/null | sort
echo == suid rootfs list ==
find / -xdev -perm -4000 2>/dev/null | sort
echo == suid counts ==
echo -n 'rootfs-suid: '; find / -xdev -perm -4000 2>/dev/null | wc -l
echo -n 'rootfs-sgid: '; find / -xdev -perm -2000 2>/dev/null | wc -l
echo -n 'userdisk-userdata-suid: '; find /userdisk /userdata -xdev -perm -4000 2>/dev/null | wc -l
echo -n 'userdisk-userdata-sgid: '; find /userdisk /userdata -xdev -perm -2000 2>/dev/null | wc -l
echo == jsapi dirs ==
ls -l /etc/miniapp/jsapis /oem/secondary/etc/miniapp/jsapis 2>&1 | head -20
echo == sockets ==
stat -c '%a %u %g %F %n' /var/run/miniapp-dbg.socket /dev/log /var/run/ubus/ubus.sock /run/dbus/system_bus_socket 2>&1
echo == cfg json debugger ==
grep -n -A4 '"debugger"' /etc/miniapp/resources/cfg.json 2>/dev/null
echo == sample pkg file modes ==
d=$(ls /userdisk/secondary/miniapp/data/mini_app/pkg | head -1); find /userdisk/secondary/miniapp/data/mini_app/pkg/$d -maxdepth 3 -type f 2>/dev/null | head -4 | while read f; do stat -c '%a %u %g %s %n' "$f"; done
echo == sample libs modes ==
find /userdisk/secondary/miniapp/data/mini_app/pkg -maxdepth 4 -name '*.so' 2>/dev/null | head -3 | while read f; do stat -c '%a %u %g %s %n' "$f"; done
echo == done ==
