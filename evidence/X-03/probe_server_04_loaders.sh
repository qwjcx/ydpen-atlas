cd /home/ydpen/ydpen/data/rootfs_x || exit 1
echo '== files =='
ls -la usr/bin/miniapp usr/lib/libfalcon.so 2>&1
echo '== grep local_packages/fonts.xml/recording.json =='
for pat in 'local_packages' 'fonts\.xml' 'recording\.json' 'resources/fonts' 'font_cache'; do echo "-- $pat"; grep -r -a -l -E "$pat" usr/bin usr/lib oem/YoudaoDictPen/output/libs oem/YoudaoDictPen/output/configs etc/miniapp etc/init.d 2>/dev/null | head -12; done
echo '== local_packages loader lines =='
grep -r -a -o -E '.{0,40}local_packages.{0,40}' usr/bin/miniapp usr/lib/*.so oem/YoudaoDictPen/output/libs/*.so 2>/dev/null | head -12
echo '== save fonts.xml =='
cat oem/secondary/etc/miniapp/resources/fonts/fonts.xml | head -c 200; echo
echo '== end =='