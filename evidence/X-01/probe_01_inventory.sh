#!/system/bin/sh
# X-01 probe 01: layout inventory (read-only; no file contents beyond names/sizes)
echo '== sqlite3 =='; sqlite3 --version 2>&1 | head -2
echo '== userdata dirs (maxdepth 3) =='; find /userdata -maxdepth 3 -type d 2>/dev/null | sort | head -250
echo '== userdata top stats =='; for d in /userdata/* /userdata/.[!.]*; do [ -d "$d" ] || continue; n=$(find "$d" -type f 2>/dev/null | wc -l); b=$(du -sb "$d" 2>/dev/null | awk '{print $1}'); echo "$n $b $d"; done
echo '== userdisk top dirs stats =='; for d in /userdisk/*; do [ -d "$d" ] || continue; n=$(find "$d" -type f 2>/dev/null | wc -l); b=$(du -sb "$d" 2>/dev/null | awk '{print $1}'); echo "$n $b $d"; done | sort -k2 -n
echo '== shm dirs =='; ls -la /userdata/shm /dev/shm 2>&1 | head -80
echo '== db and shm files search =='; find /userdata /userdisk -xdev \( -name '*.db' -o -name '*.sqlite' -o -name '*.sqlite3' -o -name '*.db-wal' -o -name '*.db-shm' -o -name '*.db-journal' -o -name '*.shm' -o -name '*-wal' -o -name '*-shm' \) 2>/dev/null | sort | head -400
echo '== cookie-ish names =='; find /userdata /userdisk -xdev \( -iname '*cookie*' -o -iname '*session*' -o -iname '*token*' \) 2>/dev/null | head -200
echo '== userdisk/database ls =='; ls -la /userdisk/database 2>&1 | head -100
echo '== record/Music/Favorite ls =='; ls -la /userdisk/record /userdisk/Music /userdisk/Favorite 2>&1 | head -120
echo '== userdisk/secondary depth2 dirs =='; find /userdisk/secondary -maxdepth 4 -type d 2>/dev/null | sort | head -80
echo '== userdisk/uresource depth2 dirs =='; find /userdisk/uresource -maxdepth 2 -type d 2>/dev/null | sort | head -100
echo '== userdisk/miniapp depth3 =='; find /userdisk/miniapp -maxdepth 3 2>/dev/null | sort | head -120
echo DONE