#!/system/bin/sh
# X-01 probe 08: string context for cookie/user data paths (static strings only)
UC=/userdisk/secondary/miniapp/data/mini_app/pkg/8080282263329158/a/libs/libbusiness_user_center_990837814.so
echo '== user_center cookie/user paths =='
grep -a -o -E '[ -~]{0,70}(logincookie|loginCookie|DictPenData|userAvatarPath|userTag|mockLogin)[ -~]{0,70}' "$UC" 2>/dev/null | sort -u | head -40
echo '== lookup curPoemAudio paths =='
LK=/userdata/miniapp/data/mini_app/pkg/8080252464522508/b/libs/libbusiness_lookup_994887044.so
grep -a -o -E '[ -~]{0,70}(curPoemAudio|DictPenData|userTag)[ -~]{0,70}' "$LK" 2>/dev/null | sort -u | head -30
echo '== core loginCookie context =='
CORE=/oem/YoudaoDictPen/output/libs/libyddal_business_core.so
grep -a -o -E '[ -~]{0,70}(loginCookie|mockLogin|logincookie)[ -~]{0,70}' "$CORE" 2>/dev/null | sort -u | head -30
echo '== lookup app data listing =='
find /userdata/miniapp/data/mini_app/pkg/8080252464522508/data -maxdepth 4 2>/dev/null | sort | head -30
echo '== desktop app data listing =='
find /userdata/miniapp/data/mini_app/pkg/8080222437664451/data -maxdepth 4 2>/dev/null | sort | head -30
echo DONE