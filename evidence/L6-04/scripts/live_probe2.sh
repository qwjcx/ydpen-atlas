echo '== tts.bin stat/sha/hex'
ls -l /userdisk/uresource/localdict/tts.bin
sha256sum /userdisk/uresource/localdict/tts.bin
od -A d -t x1 -N 160 /userdisk/uresource/localdict/tts.bin
echo '== tts.bin ascii'
cat /userdisk/uresource/localdict/tts.bin; echo
echo '== SoundPlayer fds related to tts/model/frontend'
ls -l /proc/343/fd 2>/dev/null | grep -Ei 'tts|Fontsyd|rknn|frontend|conf' | head -20
echo '== SoundPlayer maps libytts/rknn'
grep -E 'libytts|librknnrt' /proc/343/maps | head -8
echo '== device conf.json sha'
sha256sum /oem/YoudaoDictPen/output/tts/Fontsyd/model/conf.json
echo '== device tts dir count'
find /oem/YoudaoDictPen/output/tts -type f | wc -l
echo '== prior deep_tts scripts (head)'
head -c 400 /userdata/local/tmp/deep_tts.sh 2>/dev/null; echo
head -c 400 /userdata/local/tmp/deep_tts2.sh 2>/dev/null; echo
echo '== done'