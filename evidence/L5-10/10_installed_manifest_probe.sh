#!/bin/sh
# 只读探针 2：已安装 manifest.json（1280 B，cert 清单）与文件清单对照
APP=8001670668055425
P=/userdisk/secondary/miniapp/data/mini_app/pkg/$APP
echo '== installed manifest.json'
cat "$P/a/manifest.json"
echo '== installed a/ dir metadata'
ls -la "$P/a" 2>/dev/null
echo '== installed so soname/needed (via strings head)'
for f in "$P/a/libs/"*.so; do echo "-- $f"; ls -la "$f"; done
echo '== done'
