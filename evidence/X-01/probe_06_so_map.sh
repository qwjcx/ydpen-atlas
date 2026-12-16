#!/system/bin/sh
# X-01 probe 06: map persistence path strings to installed app .so (read-only; path names only)
PAT='history\.db|parentcontrol\.db|studytimespan\.db|translator\.db|wordbook\.db|cloudmusic\.db|media_player\.db|clouddisk\.db|studygroup\.db|multidisciplinary\.db|dictation\.db|entrance-exam-sprint\.db|newtextbook\.db|textbook\.db|listening\.db|dicts\.db|chinese_book\.db|memwords\.db|XmDownload_v1\.db'
for f in $(find /userdisk/secondary/miniapp/data/mini_app/pkg /userdisk/miniapp/data/mini_app/pkg /userdata/miniapp/data/mini_app/pkg -type f -path '*/libs/*' -name '*.so*' 2>/dev/null); do h=$(grep -a -o -E "$PAT" "$f" 2>/dev/null | sort -u | tr '\n' ' '); [ -n "$h" ] && echo "$f : $h"; done | head -120
echo '== core/userdata strings in app libs =='
PAT2='loginCookie|DictPenData|userAvatarPath|curPoemAudio|FailedOcr_autoUpload|audioResultOutData|WordBook\.txt|logSpyCache|logincookie|userTag'
for f in $(find /userdisk/secondary/miniapp/data/mini_app/pkg /userdisk/miniapp/data/mini_app/pkg /userdata/miniapp/data/mini_app/pkg -type f -path '*/libs/*' -name '*.so*' 2>/dev/null); do h=$(grep -a -o -E "$PAT2" "$f" 2>/dev/null | sort -u | tr '\n' ' '); [ -n "$h" ] && echo "$f : $h"; done | head -120
echo '== two userdata app manifests =='
for d in /userdata/miniapp/data/mini_app/pkg/*; do echo "DIR $d"; grep -a -o -E '"appName":"[^"]*"|"version":"[^"]*"|"appid":"[^"]*"' "$d"/b/manifest.json 2>/dev/null | head -3; ls "$d"/data 2>/dev/null | head -10; done
echo '== /userdata miniapp pkg data stats =='
for d in /userdata/miniapp/data/mini_app/pkg/*; do echo "$(find "$d" -type f | wc -l) $(du -sb "$d" | awk '{print $1}') $d"; done
echo DONE