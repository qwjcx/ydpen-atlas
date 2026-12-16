#!/system/bin/sh
# X-01 probe 03: non-DB persistence layout (names/sizes only; no content)
echo '== userdata/cfg =='; ls -la /userdata/cfg 2>&1 | head -80
echo '== userdata/DictPenData top =='; ls -la /userdata/DictPenData 2>&1 | head -120
echo '== userdata/DictPenData subtrees =='; for d in /userdata/DictPenData/* /userdata/DictPenData/.[!.]*; do [ -d "$d" ] || continue; n=$(find "$d" -type f 2>/dev/null | wc -l); b=$(du -sb "$d" 2>/dev/null | awk '{print $1}'); echo "$n $b $d"; done; find /userdata/DictPenData -maxdepth 3 -type f 2>/dev/null | sort | head -140
echo '== userdata/miniapp dirs =='; find /userdata/miniapp -maxdepth 4 -type d 2>/dev/null | sort | head -120; echo '--top counts--'; for d in /userdata/miniapp/*; do [ -d "$d" ] || continue; echo "$(find "$d" -type f 2>/dev/null | wc -l) $(du -sb "$d" 2>/dev/null | awk '{print $1}') $d"; done
echo '== applog/syslog files =='; ls -la /userdata/applog 2>&1 | head -60; echo '--syslog--'; ls -la /userdata/syslog 2>&1 | head -80
echo '== other userdata =='; ls -la /userdata/recovery /userdata/rockchip-test /userdata/lib/bluetooth/* 2>&1 | head -60; ls -la /userdata/.activation /userdata/.disable_app_whitelist_clean 2>&1
echo '== userdisk/miniapp tree =='; find /userdisk/miniapp -maxdepth 4 -type d 2>/dev/null | sort | head -80; echo '--files maxdepth 3--'; find /userdisk/miniapp -maxdepth 3 -type f 2>/dev/null | sort | head -60
echo '== secondary top =='; ls -la /userdisk/secondary/miniapp/data/mini_app 2>&1 | head -40; find /userdisk/secondary/miniapp/data/mini_app -maxdepth 2 -type d 2>/dev/null | sort | head -40
echo '== app data dirs =='; for d in /userdisk/secondary/miniapp/data/mini_app/pkg/*/data /userdisk/miniapp/data/mini_app/pkg/*/data; do [ -d "$d" ] || continue; echo "$(find "$d" -type f 2>/dev/null | wc -l) $(du -sb "$d" 2>/dev/null | awk '{print $1}') $d"; done
echo '== cache dirs =='; find /userdisk/miniapp /userdisk/secondary/miniapp /userdata/miniapp /userdata/DictPenData -xdev -type d \( -name cache -o -name Cache -o -name lru -o -name tmp -o -name log -o -name logs \) 2>/dev/null | head -120
echo '== record files =='; ls -la /userdisk/record 2>&1
echo '== uresource stats =='; for d in /userdisk/uresource/*; do [ -d "$d" ] || continue; echo "$(find "$d" -type f 2>/dev/null | wc -l) $(du -sb "$d" 2>/dev/null | awk '{print $1}') $d"; done; for d in /userdisk/uresource/localdict /userdisk/uresource/localsound /userdisk/uresource/localsound/phonic; do echo "--$d--"; ls -la "$d" 2>&1 | head -25; done
echo '== uresource ext types =='; find /userdisk/uresource -type f 2>/dev/null | sed 's/.*\.//' | sort | uniq -c | sort -rn | head -20
echo '== dev/shm + sysv =='; ls -la /dev/shm 2>&1 | head -40; ipcs -m 2>&1 | head -20
echo '== top-level log files =='; ls -la /userdisk/*.log /userdata/*.log 2>&1 | head -40
echo DONE