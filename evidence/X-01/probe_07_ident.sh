#!/system/bin/sh
# X-01 probe 07: package identities (manifests), config hashes, app data file shapes
echo '== userdata app manifests =='
for d in /userdata/miniapp/data/mini_app/pkg/8080222437664451 /userdata/miniapp/data/mini_app/pkg/8080252464522508; do echo "DIR $d"; for slot in a b; do if [ -f "$d/$slot/manifest.json" ]; then echo "slot=$slot"; grep -a -o -E '"appName"[[:space:]]*:[[:space:]]*"[^"]*"|"version"[[:space:]]*:[[:space:]]*"[^"]*"|"appid"[[:space:]]*:[[:space:]]*"[^"]*"' "$d/$slot/manifest.json" | head -3; fi; done; echo '--data files--'; find "$d/data" -type f 2>/dev/null | head -20 | while read f; do echo "$(wc -c < "$f") $f"; done; echo '--data ext--'; find "$d/data" -type f 2>/dev/null | sed 's/.*\.//' | sort | uniq -c | head; done
echo '== non-sensitive cfg hashes =='
for f in /userdata/cfg/.alarm /userdata/cfg/bes2600_dpd_time /userdata/cfg/bes2600_factory.txt /userdata/cfg/debug.cfg /userdata/cfg/input-event-daemon.conf /userdata/cfg/ota_shm_data; do [ -f "$f" ] || continue; echo "$(sha256sum "$f" | awk '{print $1}') $(wc -c < "$f") $f"; done
echo '== sensitive cfg hashes withheld (list only) =='; for f in /userdata/cfg/loginCookie /userdata/cfg/license /userdata/cfg/wpa_supplicant.conf /userdata/cfg/wpa_supplicant.conf.bak /userdata/cfg/system_info.bin /userdata/cfg/bes2600_dpd.bin /userdata/cfg/bes2600_dpd_golden.bin; do [ -e "$f" ] && echo "NOT_HASHED $(wc -c < "$f") $f"; done
echo '== key tiny config hashes =='
for f in /userdisk/miniapp/data/migrate.json /userdisk/miniapp/config/wordbookTag.json /userdisk/miniapp/config/textbookTag.json /userdisk/miniapp/recovery/resources/env.json; do [ -f "$f" ] || continue; echo "$(sha256sum "$f" | awk '{print $1}') $(wc -c < "$f") $f"; done
echo '== miniapp config keys (values masked) =='
for f in /userdisk/miniapp/data/migrate.json /userdisk/miniapp/config/wordbookTag.json /userdisk/miniapp/config/textbookTag.json /userdisk/miniapp/recovery/resources/env.json; do [ -f "$f" ] || continue; echo -n "$(basename $f): "; sed -E 's/"[^"]+"[[:space:]]*:[[:space:]]*"[^"]*"/"<k>":"<v>"/g; s/"[^"]+"[[:space:]]*:[[:space:]]*(true|false|[0-9]+)/"<k>":<v>/g' "$f" | head -c 200; echo; done
echo '== other file type headers (no content) =='
for f in /userdata/cfg/debug.cfg /userdata/cfg/input-event-daemon.conf /userdata/cfg/ota_shm_data; do echo -n "$f HDR16 "; head -c 16 "$f" | od -An -tx1 | tr -d '\n'; echo; done
echo '== record dir all =='; ls -la /userdisk/record
echo '== localdict verify sample =='; ls /userdisk/uresource/localdict/*.verify 2>/dev/null | head -3 | while read f; do echo "$(wc -c < "$f") $f"; done
echo DONE