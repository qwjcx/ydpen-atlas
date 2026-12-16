#!/bin/sh
# L5-21 read-only pen probe (no writes). Usage:
#   ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < device_probe.sh
APP=8001730445555047
BASE=/userdisk/secondary/miniapp/data/mini_app/pkg
P=$BASE/$APP
echo '== id =='
id
echo '== pkg dir =='
ls -d $P 2>/dev/null
echo '== tree top =='
ls -la $P
echo '== b files count =='
find $P/b -type f | wc -l
echo '== js.bin count =='
find $P/b -name '*.js.bin' | wc -l
echo '== du =='
du -sk $P
echo '== manifest md5 =='
md5sum $P/b/manifest.json
echo '== so =='
ls -l $P/b/libs/*.so
md5sum $P/b/libs/*.so
sha256sum $P/b/libs/*.so
echo '== data dir =='
ls -la $P/data
echo '== jsapi_dump =='
ls -l /userdisk/jsapi_dump/ | grep -i mathbook
echo '== miniapp maps =='
pid=$(pidof miniapp | awk '{print $1}')
echo pid=$pid
grep -c '' /proc/$pid/maps
grep -E 'mathbook' /proc/$pid/maps | awk '{print $6}' | sort -u | head
echo '== app log greps =='
grep -l 'mathbook\|math-book\|数学同步学' /userdisk/log/* /var/log/* 2>/dev/null | head
