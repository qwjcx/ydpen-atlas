#!/bin/sh
# X-01 server_probe_01.sh: read-only scan of rootfs_x libs/binaries for persistence path strings
ROOT=/home/ydpen/ydpen/data/rootfs_x
PAT='loginCookie|mockLogin|logincookie|userAvatarPath|curPoemAudio|FailedOcr_autoUpload|audioResultOutData|fromHiEchoRecordContentStop|text_memory_app|follow_result|DictPenData|/userdata/shm/|ota_shm_data|/userdisk/database/'
{ find "$ROOT/oem/YoudaoDictPen/output/libs" "$ROOT/usr/lib" -maxdepth 2 -type f \( -name '*.so' -o -name '*.so.*' \) 2>/dev/null; find "$ROOT/usr/bin" "$ROOT/usr/sbin" -maxdepth 1 -type f -size +1k -size -30M 2>/dev/null; } | xargs -r grep -a -H -o -E "$PAT" 2>/dev/null | sed "s#$ROOT/##" | awk -F: '{k=$1; sub(/^[^:]*:/,""); h[k]=h[k]" "$0} END{for(k in h) print k":"h[k]}' | sort -u | head -120
echo DONE