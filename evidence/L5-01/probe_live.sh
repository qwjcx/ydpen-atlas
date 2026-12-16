# 只读探针：进程/映射/固定路径/日志命中（stdin -> ssh 'sh -s'）
echo '=== /userdisk/database ==='
ls -la /userdisk/database | head -20
echo '=== /userdisk/resource ==='
ls -la /userdisk/resource 2>/dev/null | head
echo '=== ps miniapp ==='
ps | grep -i miniapp | grep -v grep | head
echo '=== maps cloudmusic count (miniapp pids) ==='
for d in /proc/[0-9]*; do if grep -qi miniapp $d/cmdline 2>/dev/null; then echo PID=${d#/proc/}; grep -c cloudmusic $d/maps; grep -c libfalcon $d/maps; grep -c libquickjs $d/maps; fi; done
echo '=== log hits ==='
for f in /userdata/applog/YD_PEN_APP.log /userdata/applog/YD_PEN_APP.log.7 /userdata/applog/YD_PEN_APP.log.8 /userdata/applog/YD_PEN_APP.log.9 /userdata/applog/DictPen_20261216_020725.log; do echo "-- $f $(stat -c %s $f 2>/dev/null)"; grep -i -c cloudmusic $f 2>/dev/null; done
echo '=== installed pkg count ==='
ls /userdisk/secondary/miniapp/data/mini_app/pkg | wc -l
echo done
