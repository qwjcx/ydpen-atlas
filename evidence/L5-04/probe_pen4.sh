echo '== history json shape (punctuation only) =='
tr -cd '{}[]:,' < /userdisk/secondary/miniapp/data/mini_app/pkg/8001657101235091/data/translator_history.json | head -c 100; echo
tr -cd '\"' < /userdisk/secondary/miniapp/data/mini_app/pkg/8001657101235091/data/translator_history.json | wc -c
echo '== logs mentioning appid =='
grep -rl '8001657101235091' /userdata/applog /userdata/syslog /var/log 2>/dev/null | head -10
echo '== log dirs =='
ls /userdata/miniapp 2>/dev/null; ls /userdisk/secondary/miniapp/data/mini_app 2>/dev/null
echo '== proc maps translator count =='
grep -c translator /proc/222/maps 2>/dev/null
echo '== device translator.db =='
ls -la /userdisk/database/translator.db* 2>/dev/null
echo '== app data dir =='
ls -la /userdata/miniapp 2>/dev/null | head -20