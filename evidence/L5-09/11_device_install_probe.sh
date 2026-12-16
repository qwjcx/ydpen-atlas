#!/bin/sh
# 只读探针 2：已安装树 a/ 与 data/（只取清单/哈希，不读用户内容）
P=/userdisk/secondary/miniapp/data/mini_app/pkg/8001667273038889
echo '== a tree'
ls -la "$P/a" | head -20
echo '== a file counts'
find "$P/a" -type f | wc -l
find "$P/a" -type f | sed 's/.*\.//' | sort | uniq -c | sort -rn | head -12
echo '== a top dirs'
find "$P/a" -maxdepth 2 -type d | head -20
echo '== a libs'
ls -la "$P/a/libs" 2>/dev/null; ls -la "$P/a/libs/arm64-orange" 2>/dev/null
echo '== hashes (installed vs preset amr expected)'
md5sum "$P/a/manifest.json" "$P/a/app.js.bin" "$P/a/app_icon.png" 2>/dev/null
find "$P/a" -type f -name '*.so' -exec md5sum {} \; 2>/dev/null
echo '== data tree'
ls -la "$P/data" | head -20; find "$P/data" -maxdepth 3 | head -30
echo '== data sizes'
du -sk "$P/a" "$P/data" 2>/dev/null
echo '== clouddisk paths'
ls -la /userdisk/resource/osconfig/database 2>/dev/null | head -20
ls -la /userdisk/miniapp/config 2>/dev/null | head -20
find /userdisk -maxdepth 6 \( -name 'clouddisk*.db' -o -name 'clouddiskTag.json' \) 2>/dev/null | head -10
echo '== pkgs state'
ls -la /userdisk/secondary/miniapp/data/mini_app | head; ls -la /userdisk/secondary/miniapp/data/mini_app/pkg | head -4
echo '== done'