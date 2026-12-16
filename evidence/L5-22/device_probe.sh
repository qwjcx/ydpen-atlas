#!/bin/sh
# L5-22 设备只读探针（在笔上通过 `ssh ... root@<pen-ip> 'sh -s' < device_probe.sh` 执行）
# 只读：ls / find / head / md5sum / stat，不写设备、不读取用户内容。
P=/userdisk/secondary/miniapp/data/mini_app/pkg/8001732611320145
echo '== installed package tree =='
ls -la $P 2>&1 | head -20
B=$P/b
echo '== b/ dirs =='
ls -d $B/*/ 2>&1
echo '== counts =='
echo js_bin=$(ls $B/*.js.bin 2>/dev/null | wc -l) providers=$(ls $B/providers 2>/dev/null | wc -l) images=$(ls $B/images 2>/dev/null | wc -l) assets=$(ls $B/assets 2>/dev/null | wc -l)
echo '== native libs (renamed on install) =='
ls -la $B/libs 2>&1
echo '== manifest header =='
head -c 300 $B/manifest.json; echo
md5sum $B/manifest.json; stat -c '%s' $B/manifest.json
echo '== app data dir (names only, no content) =='
D=$P/data
find $D -maxdepth 2 -type d 2>/dev/null | sed 's#/[0-9A-F]\{32\}#/<book-key>#g' | head -20
echo data_files=$(find $D -type f 2>/dev/null | wc -l)
du -sk $D 2>/dev/null | awk '{print "data_kb="$1}'
