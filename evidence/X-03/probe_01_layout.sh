#!/bin/sh
echo '== uresource subdir stats =='
for d in /userdisk/uresource/*; do echo "$d $(find "$d" -type f | wc -l) $(du -sb "$d" | cut -f1)"; done
echo '== localsound dirs =='
find /userdisk/uresource/localsound -type d
echo '== localsound top files =='
ls -la /userdisk/uresource/localsound | head -30
echo '== localsound per subdir =='
for d in /userdisk/uresource/localsound/*; do [ -d "$d" ] && echo "$d $(find "$d" -type f | wc -l) $(du -sb "$d" | cut -f1)"; done
echo '== phonic files =='
find /userdisk/uresource/localsound -type f | grep -v '\.mp3$' | head -40
echo '== mp3 count/size =='
find /userdisk/uresource/localsound -name '*.mp3' | wc -l
find /userdisk/uresource/localsound -name '*.mp3' -exec du -cb {} + | tail -1
echo '== resource alt paths =='
ls -lad /userdisk/resource /userdisk/resource/ /userdata/resource 2>&1
echo '== oem output top =='
ls -la /oem/YoudaoDictPen/output | head -40
echo '== oem sizes =='
for d in /oem/YoudaoDictPen/output/*; do [ -d "$d" ] && [ ! -L "$d" ] && echo "$d $(find "$d" -type f 2>/dev/null | wc -l) $(du -sb "$d" 2>/dev/null | cut -f1)"; done
echo '== oem symlinks =='
find /oem -maxdepth 5 -type l -exec ls -la {} \; 2>/dev/null | head -30
echo '== fonts =='
ls -la /oem/secondary/etc/miniapp/resources/fonts | head -40
echo '== other oem resource dirs =='
ls -la /oem/secondary/etc/miniapp/resources/
echo '== tz / locale =='
ls -la /etc/localtime /etc/timezone /etc/TZ 2>&1; cat /etc/timezone 2>/dev/null; ls /usr/share/zoneinfo 2>/dev/null | head -5; ls /usr/share/locale 2>/dev/null | head
echo '== end =='