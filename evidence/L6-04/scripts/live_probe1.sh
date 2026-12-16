echo '== date'; date
echo '== tts.bin candidates'
for p in /userdisk/uresource/localdict/tts.bin /oem/YoudaoDictPen/output/localdict/tts.bin /userdata/uresource/localdict/tts.bin; do ls -lL "$p" 2>&1; done
echo '== localdict listing (head)'
ls -lL /userdisk/uresource/localdict 2>/dev/null | head -40
echo '== live tts dir'
ls -ld /oem/YoudaoDictPen/output/tts 2>&1
ls /oem/YoudaoDictPen/output/tts/Fontsyd/model 2>&1 | head -20
echo '== find tts named on userdisk/userdata (depth 6)'
find /userdisk /userdata -maxdepth 6 -iname '*tts*' 2>/dev/null | head -40
echo '== find Fontsyd'
find /userdisk /userdata -maxdepth 5 -iname '*Fontsyd*' 2>/dev/null | head -10
echo '== pkg dirs'
ls /userdisk/secondary/miniapp/data/mini_app/pkg 2>/dev/null | head -60
ls /userdata/secondary/miniapp/data/mini_app/pkg 2>/dev/null | head -60
echo '== sound processes'
ps w | grep -Ei 'SoundPlayer|SoundRecord|miniapp' | grep -v grep | head -20
echo '== who maps libytts'
for f in /proc/[0-9]*/maps; do grep -l libytts "$f" 2>/dev/null; done | head -10
echo '== done'