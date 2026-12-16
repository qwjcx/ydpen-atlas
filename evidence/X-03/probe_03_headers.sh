#!/bin/sh
echo '== env =='
date -u '+%Y-%m-%dT%H:%M:%SZ'; uname -r
echo '== df =='
df -k /userdisk /userdata /
echo '== headers: voice dat (first 160B) =='
for f in /userdisk/uresource/localsound/*.dat; do echo "-- $(basename $f)"; od -An -tx1 -N 160 "$f" | tr -d ' \n'; echo; done
echo '== headers: mp3 samples =='
for f in /userdisk/uresource/localsound/charging.mp3 /userdisk/uresource/localsound/reading-question-right.mp3 /userdisk/uresource/localsound/reading-question-wrong.mp3 /userdisk/uresource/localsound/follow_guide_1.mp3 /userdisk/uresource/localsound/speech_no_result.mp3; do echo "-- $f"; od -A d -t x1z -N 64 "$f" | head -5; done
ls /userdisk/uresource/localsound/phonic | wc -l
f=$(ls /userdisk/uresource/localsound/phonic/*.mp3 | head -1); echo "-- $f"; od -A d -t x1z -N 64 "$f" | head -5
echo '== headers: pcm =='
od -A d -t x1z -N 64 /userdisk/uresource/localsound/5add8.pcm
echo '== localdict sample header =='
od -An -tx1 -N 96 /userdisk/uresource/localdict/dictpen-charV2-patchV2.dat | tr -d ' \n'; echo
echo '== test.json schema stats (no content) =='
wc -c /userdisk/uresource/localsound/test.json
grep -c '"score"' /userdisk/uresource/localsound/test.json
grep -c '"words"' /userdisk/uresource/localsound/test.json
grep -c '"trans"' /userdisk/uresource/localsound/test.json
grep -o '"text"' /userdisk/uresource/localsound/test.json | wc -l
head -c 1 /userdisk/uresource/localsound/test.json; echo; tail -c 1 /userdisk/uresource/localsound/test.json; echo
echo '== stale referenced paths =='
ls -la /userdisk/uresource/localsound/slideAudios /userdisk/uresource/localsound/slideAudios/scanAudio.mp3 2>&1
ls /userdisk/uresource/localsound/dictpen-us-voice.dat /userdisk/uresource/localdict/dictpen-us-voiceV2.dat 2>&1
ls -la /userdisk/resource /userdisk/uresource 2>&1 | head -5
echo '== processes =='
ps w | grep -E 'ResourceManager|SoundPlayer|SoundRecord' | grep -v grep
echo '== applog =='
ls -la /data/applog 2>&1 | grep -E 'ResourceManager|SoundPlayer|SoundRecord|total'
echo '== zoneinfo =='
find /usr/share/zoneinfo -type f | sort; ls -la /etc/localtime /etc/timezone
echo '== end =='