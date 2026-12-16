grep -h '8001657101235091' /userdata/applog/YD_PEN_APP.log.2 /userdata/applog/YD_PEN_APP.log.8 /userdata/applog/YD_PEN_APP.log.1 2>/dev/null | head -12 | cut -c1-200
echo '== DictPen log =='
grep -h '8001657101235091' /userdata/applog/DictPen_20261216_020725.log 2>/dev/null | head -6 | cut -c1-200
echo '== jsapi_dump readme? =='
ls /userdisk/jsapi_dump | wc -l