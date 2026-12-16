#!/system/bin/sh
# X-01 probe 04: format/metadata only; no user content or credential values are printed
echo '== db journal_mode =='
for f in /userdisk/database/*.db /userdisk/miniapp/data/mini_app/pkg/*/data/memwords.db /userdisk/miniapp/data/mini_app/pkg/*/data/download/*/*.db /userdisk/secondary/miniapp/data/mini_app/pkg/*/data/database/*.db /userdisk/secondary/miniapp/data/mini_app/pkg/*/data/*/database/*.db /userdisk/secondary/miniapp/data/mini_app/pkg/*/data/multidisciplinary.db; do [ -f "$f" ] || continue; printf '%s ' "$f"; sqlite3 -readonly "$f" 'PRAGMA journal_mode;' 2>/dev/null | tr -d '\n'; echo; done
echo '== loginCookie structure (values masked) =='
p=/userdata/cfg/loginCookie; ls -l "$p"; echo -n 'bytes='; wc -c < "$p"; echo -n 'lines='; wc -l < "$p"; echo -n 'semicolons='; tr -cd ';' < "$p" | wc -c; echo -n 'equals='; tr -cd '=' < "$p" | wc -c; echo 'pairs(key, value_len):'; tr ';' '\n' < "$p" | awk '{line=$0; sub(/\r$/,"",line); i=index(line,"="); if(i>0){k=substr(line,1,i-1); v=length(line)-i; gsub(/^[ \t]+|[ \t]+$/,"",k); if(k ~ /^[A-Za-z_][A-Za-z0-9_.-]*$/) print "  key="k" vlen="v; else print "  key=<masked> vlen="v} else if(length(line)>0) print "  non-kv len="length(line)}' | head -30
echo '== DictPenData details =='
ls -la /userdata/DictPenData 2>&1 | head -30
for d in /userdata/DictPenData/CapData /userdata/DictPenData/CapData/*; do [ -d "$d" ] || continue; echo "DIR $(find "$d" -type f | wc -l) $(du -sb "$d" | awk '{print $1}') $d"; done
echo -n 'CapData ext: '; find /userdata/DictPenData/CapData -type f | sed 's/.*\.//' | sort | uniq -c | tr '\n' ' '; echo
echo 'curPoemAudio.downloading head12:'; head -c 12 /userdata/DictPenData/curPoemAudio.downloading | od -An -tx1
echo 'avatar head4:'; head -c 4 /userdata/DictPenData/userAvatar_*.jpg | od -An -tx1
echo 'identity field sizes only:'; for f in /userdata/DictPenData/userId /userdata/DictPenData/userName /userdata/DictPenData/userTag /userdata/DictPenData/userGender /userdata/DictPenData/userAvatarPath; do printf '%s ' "$f"; wc -c < "$f"; done
echo '== cookie/credential path presence =='
for f in /userdata/DictPenData/logincookie /userdata/DictPenData/loginCookie /userdata/cfg/loginCookie /userdata/cfg/mockLogin /userdata/cfg/license; do if [ -e "$f" ]; then ls -ld "$f"; else echo "ABSENT $f"; fi; done
echo '== cfg modes/sizes =='; ls -la /userdata/cfg 2>&1 | head -30
echo '== ota_shm_data nonzero =='; printf 'size='; wc -c < /userdata/cfg/ota_shm_data; printf 'nonzero='; od -An -v -tu1 /userdata/cfg/ota_shm_data | awk '{for(i=1;i<=NF;i++) if($i!=0) n++} END{print n+0}'
echo '== WAV headers =='
for f in /userdisk/record/*.wav; do echo "FILE $f"; ls -l "$f"; echo -n 'SHA256 '; sha256sum "$f" | awk '{print $1}'; echo -n 'MD5 '; md5sum "$f" | awk '{print $1}'; echo 'HDR64:'; od -An -tx1 -N64 "$f" | head -4; done
echo '== miniapp caches/sharedprefs counts =='
for d in /userdata/miniapp/data/mini_app/cache /userdata/miniapp/data/mini_app/cache/lru /userdata/miniapp/data/mini_app/cache/persistent /userdata/miniapp/data/mini_app/sharedpreferences /userdata/miniapp/data/mini_app/sharedpreferences/* /userdata/miniapp/data/mini_app/pkg/* /userdata/miniapp/data/mini_app/pkg/*/* /userdata/miniapp/resources /userdisk/miniapp/cache /userdisk/miniapp/downloaded /userdisk/miniapp/recovery/data/mini_app/cache /userdisk/secondary/miniapp/data/mini_app/galgod /userdisk/secondary/miniapp/data/mini_app/pkg/8001689142645268/data /userdisk/secondary/miniapp/data/mini_app/pkg/8001707294117702/data /userdisk/secondary/miniapp/data/mini_app/pkg/8001732611320145/data /userdisk/secondary/miniapp/data/mini_app/pkg/8001677746544702/data; do [ -d "$d" ] || continue; echo "$(find "$d" -type f 2>/dev/null | wc -l) $(du -sb "$d" 2>/dev/null | awk '{print $1}') $d"; done
echo '== sharedpreferences ext =='; find /userdata/miniapp/data/mini_app/sharedpreferences -type f 2>/dev/null | sed 's/.*\.//' | sort | uniq -c | head -10; echo '--top files--'; find /userdata/miniapp/data/mini_app/sharedpreferences -type f 2>/dev/null | head -20
echo '== uresource per-dir ext =='; for d in /userdisk/uresource/localdict /userdisk/uresource/localsound; do echo "DIR $d"; find "$d" -type f | sed 's/.*\.//' | sort | uniq -c | sort -rn | head -10; done
echo '== logs line counts (current only) =='; for f in /userdata/applog/*.log /userdata/syslog/cron.log /userdata/syslog/messages /userdata/syslog/rk817_battery.log; do [ -f "$f" ] || continue; echo "$(wc -l < "$f") $(wc -c < "$f") $f"; done
echo '== migrate/config json keys =='; for f in /userdisk/miniapp/data/migrate.json /userdisk/miniapp/config/wordbookTag.json /userdisk/miniapp/config/textbookTag.json /userdisk/miniapp/recovery/resources/env.json; do [ -f "$f" ] || continue; echo "FILE $f $(wc -c < "$f")"; sed -E 's/:[^,}\]]*/:<v>/g; s/"[^"]*":/"<k>":/g' "$f" | head -c 300; echo; done
echo '== userdisk top full =='; ls -la /userdisk 2>&1
echo '== userdisk/miniapp files =='; find /userdisk/miniapp -maxdepth 4 -type f 2>/dev/null | sort | head -80
echo '== userdata top files =='; ls -la /userdata 2>&1 | head -30
echo '== dev/shm summary =='; ls -l /dev/shm | wc -l; ls -l /dev/shm | head -20
echo DONE