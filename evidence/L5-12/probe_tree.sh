echo '## tree'
ls -ld /userdisk/secondary/miniapp/data/mini_app/pkg/8001673244388308 /userdisk/secondary/miniapp/data/mini_app/pkg/8001673244388308/a /userdisk/secondary/miniapp/data/mini_app/pkg/8001673244388308/data
echo '## du'
du -sk /userdisk/secondary/miniapp/data/mini_app/pkg/8001673244388308/a /userdisk/secondary/miniapp/data/mini_app/pkg/8001673244388308/data
echo '## data files'
find /userdisk/secondary/miniapp/data/mini_app/pkg/8001673244388308/data -maxdepth 2 | head -40
echo '## data counts'
find /userdisk/secondary/miniapp/data/mini_app/pkg/8001673244388308/data -type f | wc -l
find /userdisk/secondary/miniapp/data/mini_app/pkg/8001673244388308/data -name '*.db' -exec ls -la {} \;
echo '## userdisk database'
ls -la /userdisk/database 2>&1
echo '## miniapp procs'
ps w | grep -E 'miniapp' | grep -v grep
echo '## maps'
for p in $(pidof miniapp); do echo pid=$p; grep -i studygroup /proc/$p/maps | awk '{print $6}' | sort -u; done 2>&1
echo '## a tree top'
ls -la /userdisk/secondary/miniapp/data/mini_app/pkg/8001673244388308/a | wc -l
ls -la /userdisk/secondary/miniapp/data/mini_app/pkg/8001673244388308/a/libs
