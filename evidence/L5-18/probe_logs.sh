# Read-only probe (stdin -> ssh 'sh -s'): process maps + recorded log hits for the ai_camera native libs.
echo '=== ps miniapp ==='
ps | grep -i miniapp | grep -v grep | head
echo '=== maps ai_camera (pid 222 at probe time) ==='
grep -i ai_camera /proc/222/maps 2>/dev/null | head -20
echo '=== maps libfalcon / libquickjs counts ==='
grep -c libfalcon /proc/222/maps 2>/dev/null
grep -c libquickjs /proc/222/maps 2>/dev/null
echo '=== proc cmdline ==='
tr '\0' ' ' < /proc/222/cmdline 2>/dev/null; echo
echo '=== date ==='
date
echo '=== log hits: YD_PEN_APP.log.7 ==='
grep -i -n -e 'ai_camera' -e 'aicamera' /userdata/applog/YD_PEN_APP.log.7 2>/dev/null | head -30
echo '=== log hits: YD_PEN_APP.log.8 ==='
grep -i -n -e 'ai_camera' -e 'aicamera' /userdata/applog/YD_PEN_APP.log.8 2>/dev/null | head -20
echo '=== log hits: DictPen*.log ==='
grep -i -n -e 'ai_camera' -e 'aicamera' /userdata/applog/DictPen_*.log 2>/dev/null | head -10
echo done
