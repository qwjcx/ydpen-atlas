grep -h 'getUseOcrAppIds' /userdata/applog/YD_PEN_APP.log.8 2>/dev/null | head -2 | grep -o '8001657101235091[^,]*' | head -3
echo '== count lines mentioning translator in logs =='
grep -l 'JSTranslatorProxy\|translator' /userdata/applog/*.log /userdata/applog/*.log.1 2>/dev/null | head -5
echo '== app log ring =='
ls -la /userdata/applog/YD_PEN_APP.log* 2>/dev/null | head