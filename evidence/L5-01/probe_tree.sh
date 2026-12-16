# 只读探针：定位安装树并枚举结构（stdin -> ssh 'sh -s'）
echo '=== /userdata ==='
ls -la /userdata | head -40
echo '=== find appid dirs ==='
find /userdata /userdisk -maxdepth 6 -iname '*8001649731775833*' 2>/dev/null | head -20
P=/userdisk/secondary/miniapp/data/mini_app/pkg/8001649731775833
echo '=== pkg top ==='
ls -la $P
echo '=== a dirs ==='
find $P/a -maxdepth 2 -type d
echo '=== a file kinds ==='
find $P/a -type f | sed 's/.*\.//' | sort | uniq -c | sort -rn
echo '=== a count/bytes ==='
find $P/a -type f | wc -l
du -sb $P/a $P/data
echo '=== manifest head ==='
head -c 400 $P/a/manifest.json; echo
echo '=== data tree (dirs only) ==='
find $P/data -maxdepth 6 -type d | head -20
echo '=== data file kinds ==='
find $P/data -type f | sed 's/.*\.//' | sort | uniq -c
echo '=== md5 ==='
md5sum $P/a/manifest.json $P/a/libs/*.so
echo done
