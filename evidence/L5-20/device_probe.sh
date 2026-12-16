P=/userdisk/secondary/miniapp/data/mini_app/pkg/8001712908385557
echo ===TREE; ls -la $P 2>&1 | head -20
echo ===B; ls -la $P/b 2>&1 | head -12
echo ===COUNTS; find $P/b -type f 2>/dev/null | wc -l; find $P/b -maxdepth 1 -name '*.js.bin' | wc -l
echo ===LIBS; ls -l $P/b/libs 2>&1
echo ===MANIFEST; grep -o '"version":[^,]*' $P/b/manifest.json 2>/dev/null | head -2; grep -o '"appid":[^,]*' $P/b/manifest.json 2>/dev/null | head -2; grep -o '"appName":[^,]*' $P/b/manifest.json 2>/dev/null | head -2
echo ===CERTCOUNT; grep -o '"size":' $P/b/manifest.json 2>/dev/null | wc -l
echo ===MD5; md5sum $P/b/manifest.json $P/b/app.js.bin 2>&1
echo ===DU; du -sh $P $P/b $P/data 2>&1
echo ===DATA; ls -la $P/data 2>&1 | head -20
echo ===PS; ps 2>/dev/null | grep -E 'miniapp' | grep -v grep | head -5
echo ===MAPS; for pid in $(pidof miniapp 2>/dev/null); do echo pid=$pid; grep -c hiecho /proc/$pid/maps 2>&1; grep hiecho /proc/$pid/maps 2>&1 | awk '{print $6}' | sort -u | head -5; done
