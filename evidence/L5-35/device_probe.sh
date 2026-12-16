#!/system/bin/sh
# L5-35 个人中心 (UserCenter appid=8080282263329158) 设备只读探针
# 用法: ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < device_probe.sh
APP=8080282263329158
PKG=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP
echo '== base =='; ls -la $PKG
echo '== counts =='; find $PKG/a -type f | wc -l; du -sk $PKG/a; du -sb $PKG/a 2>/dev/null
echo '== groups =='; for d in images assets libs services; do echo -n "$d "; find $PKG/a/$d -type f 2>/dev/null | wc -l; done
echo '== libs =='; ls -la $PKG/a/libs 2>/dev/null; md5sum $PKG/a/libs/* 2>/dev/null
echo '== manifest =='; sha256sum $PKG/a/manifest.json; head -c 160 $PKG/a/manifest.json; echo
echo '== data dir =='; ls -la $PKG/data
echo '== jsapi_dump =='; ls -la /userdisk/jsapi_dump/$APP* 2>/dev/null; md5sum /userdisk/jsapi_dump/$APP* 2>/dev/null
echo '== md5 all =='; cd $PKG/a && find . -type f | sort | while read f; do md5sum "$f"; done
echo '== proc =='; ps w 2>/dev/null | grep -iE 'miniapp' | grep -v grep | head -5
echo '== maps =='; pid=$(ps w 2>/dev/null | grep '/usr/bin/miniapp' | grep -v grep | head -1 | awk '{print $1}'); echo pid=$pid; grep -iE 'user_center|usercenter' /proc/$pid/maps 2>/dev/null | awk '{print $6}' | sort -u
echo '== logs =='; grep -l "$APP" /userdata/applog/*.log 2>/dev/null | head -10
echo '== log lines =='; grep -n "$APP" /userdata/applog/DictPen_*.log 2>/dev/null | head -8 | cut -c1-220
echo DONE