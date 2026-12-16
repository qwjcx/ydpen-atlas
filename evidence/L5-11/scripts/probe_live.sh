#!/bin/sh
echo '--- maps parentcontrol ---'
grep -c parentcontrol /proc/222/maps 2>&1
grep parentcontrol /proc/222/maps 2>/dev/null | awk '{print $NF}' | sort -u
echo '--- maps summary ---'
grep -c 'libquickjs' /proc/222/maps 2>/dev/null
echo '--- applog sizes ---'
ls -la /userdata/applog 2>/dev/null | head -12
echo '--- which sqlite3 ---'
which sqlite3 2>&1
echo '--- uptime/date ---'
date; uptime
echo done