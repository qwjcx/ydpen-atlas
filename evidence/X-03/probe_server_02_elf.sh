cd /home/ydpen/ydpen/data/rootfs_x || exit 1
echo '== readelf dynamic ResourceManager =='
readelf -d oem/YoudaoDictPen/output/ResourceManager | grep -E 'NEEDED|SONAME|RPATH|RUNPATH'
echo '== dynsym counts =='
for f in oem/YoudaoDictPen/output/ResourceManager oem/YoudaoDictPen/output/SoundPlayer oem/YoudaoDictPen/output/SoundRecord oem/YoudaoDictPen/output/libs/libyddal_common_resourcemanager.so; do echo "-- $f $(readelf -Ws $f 2>/dev/null | grep -c UND) und"; readelf -d $f | grep -c NEEDED; done
echo '== lib resourcemanager =='
ls -la oem/YoudaoDictPen/output/libs/libyddal_common_resourcemanager.so
sha256sum oem/YoudaoDictPen/output/libs/libyddal_common_resourcemanager.so
echo '== font list sizes =='
find oem/secondary/etc/miniapp/resources/fonts -type f -printf '%f\t%s\n' | sort
echo '== end =='