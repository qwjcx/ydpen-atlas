#!/bin/sh
echo "== sha =="
sha256sum /usr/lib/libquickjs.so 2>/dev/null
ls -l /usr/lib/libquickjs.so 2>/dev/null
echo "== copies =="
find /usr /oem /etc /data -name '*quickjs*' 2>/dev/null | head -30
echo "== jsbin =="
find /usr /oem /etc -name '*.js.bin' 2>/dev/null | head -30
echo "== maps =="
grep -l libquickjs.so /proc/[0-9]*/maps 2>/dev/null | head -20
echo "== version =="
cat /proc/version 2>/dev/null | cut -c1-80
echo "== uptime =="
cat /proc/uptime 2>/dev/null
