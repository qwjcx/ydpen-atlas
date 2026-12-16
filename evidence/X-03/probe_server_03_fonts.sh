set -u
cd /home/ydpen/ydpen/data/rootfs_x || exit 1
echo '== grep fonts.xml/recording/local_packages =='
grep -r -a -l -E 'fonts\.xml|recording\.json|local_packages\.json|resources/fonts' usr/bin oem/YoudaoDictPen/output oem/secondary/etc/miniapp 2>/dev/null | head -20
echo '== grep init.d ResourceManager =='
grep -rn 'ResourceManager\|runResourceManager' etc/init.d usr/bin 2>/dev/null | grep -v '^Binary' | head -20
echo '== grep recording.json in libs =='
grep -r -a -l 'recording\.json' oem/YoudaoDictPen/output/libs etc/miniapp 2>/dev/null | head
echo '== fonts.xml =='
cat oem/secondary/etc/miniapp/resources/fonts/fonts.xml
echo '== license files head =='
head -8 oem/secondary/etc/miniapp/resources/fonts/LICENSE.txt; head -6 oem/secondary/etc/miniapp/resources/fonts/OFL.txt
echo '== local_packages stats =='
grep -c '"SystemApp"' oem/secondary/etc/miniapp/resources/local_packages.json; grep -c '"Path"' oem/secondary/etc/miniapp/resources/local_packages.json; head -8 oem/secondary/etc/miniapp/resources/local_packages.json
echo '== font_cache =='
cat usr/share/.font_cache; echo
echo '== end =='