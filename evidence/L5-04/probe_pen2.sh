D=/userdisk/secondary/miniapp/data/mini_app/pkg/8001657101235091
echo '== tree =='
ls -la $D; echo '-- b --'; ls -la $D/b | head -40; echo '-- b/libs --'; find $D/b/libs -type f -exec ls -la {} \; 2>/dev/null
echo '-- b/libs recursive --'; ls -laR $D/b/libs 2>/dev/null | head -40
echo '-- data --'; ls -laR $D/data 2>/dev/null | head -60
echo '== counts =='
find $D -type f | wc -l
find $D/b -type f | wc -l
echo '== so sha =='
find $D -name '*.so' -exec sha256sum {} \; 2>/dev/null
find $D -name 'manifest.json' -exec sha256sum {} \; -exec wc -c {} \;
echo '== jsapi_dump =='
ls -la /userdisk/jsapi_dump 2>/dev/null | head -30
ls -la /userdisk/jsapi_dump/8001657101235091__libjsapi_translator_1100381711.so 2>/dev/null
sha256sum /userdisk/jsapi_dump/8001657101235091__libjsapi_translator_1100381711.so 2>/dev/null
echo '== proc maps =='
grep -E 'translator|miniapp|falcon|quickjs' /proc/222/maps 2>/dev/null | awk '{print $6}' | sort -u | head -20
echo '== proc cmdline =='
tr '\0' ' ' < /proc/222/cmdline; echo