#!/bin/sh
ROOT="${ROOTFS:-rootfs_x}"
cd "$ROOT" || { echo NOCD; exit 1; }
echo "== host $(uname -a | cut -c1-60)"
echo "== find opencc/ocd2/pinyin/icu/fuzzy names"
find . \( -iname '*opencc*' -o -iname '*.ocd2' -o -iname '*pinyin*' -o -iname '*icudt*' -o -iname '*fuzzy*' -o -iname '*dict*.dat' -o -iname '*dict*.bin' \) -not -path './usr/lib/perl5/*' 2>/dev/null | head -60
for tok in libfuzzy_search.so libyddal_base_dict.so libopencc.so libpcre32.so; do
  echo "== revdep $tok"
  timeout 150 grep -rl -a -F -- "$tok" oem/YoudaoDictPen/output/libs usr/lib usr/bin usr/sbin usr/libexec etc/init.d 2>/dev/null | head -40
done
echo "== token fuzzy_search_init"
timeout 150 grep -rl -a -F -- 'fuzzy_search_init' oem/YoudaoDictPen/output/libs usr/lib usr/bin usr/sbin usr/libexec 2>/dev/null | head -40
echo "== token opencc_convert_utf8"
timeout 150 grep -rl -a -F -- 'opencc_convert_utf8' oem/YoudaoDictPen/output/libs usr/lib usr/bin usr/sbin usr/libexec 2>/dev/null | head -40
echo "== token pcre32_compile"
timeout 150 grep -rl -a -F -- 'pcre32_compile' oem/YoudaoDictPen/output/libs usr/lib usr/bin usr/sbin usr/libexec 2>/dev/null | head -40
echo DONE