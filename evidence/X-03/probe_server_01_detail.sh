set -u
cd /home/ydpen/ydpen/data/rootfs_x || exit 1
echo '== tooling =='
which readelf file strings sha256sum 2>/dev/null
echo '== ResourceManager elf =='
file oem/YoudaoDictPen/output/ResourceManager oem/YoudaoDictPen/output/SoundPlayer oem/YoudaoDictPen/output/SoundRecord 2>/dev/null
sha256sum oem/YoudaoDictPen/output/ResourceManager oem/YoudaoDictPen/output/SoundPlayer oem/YoudaoDictPen/output/SoundRecord
echo '== ResourceManager key strings =='
strings -n 6 oem/YoudaoDictPen/output/ResourceManager | grep -E 'http|package|Package|resourceClass|resourcePath|resource|mount|remount|/userdisk|/oem|/data|/tmp|\.dat|\.zip|md5|md5|json|download|Download|sku|Sku|SKU' | sort -u | head -120
echo '== loader refs per binary =='
for f in oem/YoudaoDictPen/output/libs/libyddal_business_core.so oem/YoudaoDictPen/output/libs/libyddal_base_nmt.so oem/YoudaoDictPen/output/libs/libytts.so oem/YoudaoDictPen/output/libs/libyddal_business.so oem/YoudaoDictPen/output/libs/libyddal_common_resourcemanager.so usr/bin/rknn_server usr/bin/adbd usr/bin/factory_and_clear usr/bin/clear_userdisk usr/bin/ota_download usr/bin/runResourceManager usr/bin/runSoundPlayer usr/bin/runSoundRecord; do echo "== $f"; strings -n 4 "$f" 2>/dev/null | grep -E 'uresource|/localsound|localdict|localres|local_packages|resources/fonts|/oem/YoudaoDictPen/output|ResourceManager|\.mp3|/userdisk|\.dat' | sort -u | head -25; done
echo '== run* wrappers =='
for f in usr/bin/runResourceManager usr/bin/runSoundPlayer usr/bin/runSoundRecord; do echo "-- $f"; ls -la "$f"; head -c 800 "$f"; echo; done
echo '== init refs =='
grep -n -E 'ResourceManager|SoundPlayer|SoundRecord|uresource|localdict' etc/init.d/S01systeminit etc/init.d/S22-app-launcher 2>/dev/null | head -30
echo '== counts/sizes of resource dirs =='
for d in oem/YoudaoDictPen/output/asr oem/YoudaoDictPen/output/configs oem/YoudaoDictPen/output/libs oem/YoudaoDictPen/output/localres oem/YoudaoDictPen/output/nmt oem/YoudaoDictPen/output/ocr oem/YoudaoDictPen/output/tts oem/YoudaoDictPen/output/vhuman oem/secondary/etc/miniapp/resources/fonts oem/secondary/etc/miniapp/resources/presetpkgs; do echo "$d $(find "$d" -type f | wc -l) $(find "$d" -type f -printf '%s\n' 2>/dev/null | awk '{s+=$1} END{print s}') $(find "$d" -type l | wc -l)"; done
echo '== locale / tz =='
ls -ld usr/share/locale usr/share/zoneinfo 2>&1; find usr/share/locale -type f 2>/dev/null | wc -l; find usr/share/zoneinfo -type f 2>/dev/null | wc -l; ls -la etc/localtime etc/timezone 2>&1; cat etc/timezone 2>/dev/null; readlink etc/localtime
echo '== font_cache =='
ls -la usr/share/.font_cache 2>&1 | head
echo '== local_packages stats =='
grep -c '"id"' oem/secondary/etc/miniapp/resources/local_packages.json; tail -c 400 oem/secondary/etc/miniapp/resources/local_packages.json
echo '== end =='