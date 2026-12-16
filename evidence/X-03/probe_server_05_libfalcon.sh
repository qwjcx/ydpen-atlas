cd /home/ydpen/ydpen/data/rootfs_x || exit 1
echo '== libfalcon font/resource strings =='
strings -n 5 usr/lib/libfalcon.so | grep -E 'fonts\.xml|resources/fonts|\.font_cache|font_cache|FontManager|fontFamily|font-family' | sort -u | head -50
echo '== libfalcon local_packages context =='
strings -n 5 usr/lib/libfalcon.so | grep -E 'local_packages|PrimaryStartup|SecondaryStartup' | sort -u | head -30
echo '== end =='