#!/bin/sh
ROOT=/home/ydpen/ydpen/data/rootfs_x
say(){ echo "== $1 =="; }
say 'business_core userdata strings'
strings -n 6 "$ROOT/oem/YoudaoDictPen/output/libs/libyddal_business_core.so" | grep -E '/userdata/|DictPenData|loginCookie|userAvatar|^userId|^userName|^userTag|^userGender|logSpyCache' | sort -u | head -100
say 'adapter record strings'
strings -n 6 "$ROOT/oem/YoudaoDictPen/output/libs/libyddal_adapter.so" | grep -E 'audioResultOutData|/userdisk/record|record/|\.wav|SoundRecord' | sort -u | head -60
say 'soundrecord record strings'
strings -n 6 "$ROOT/oem/YoudaoDictPen/output/libs/libyddal_common_soundrecord.so" | grep -E '/userdisk/record|/userdata/shm|\.wav|record/' | sort -u | head -60
say 'stitch DictPenData strings'
strings -n 6 "$ROOT/oem/YoudaoDictPen/output/libs/libYoudaoStitch.so" | grep -E 'DictPenData|/userdata/|CapData' | sort -u | head -40
say 'binaries DictPenData strings'
for b in CaptureFrame runCapFrame runDictPen; do echo "--$b--"; strings -n 6 "$ROOT/usr/bin/$b" | grep -E 'DictPenData|CapData|FailedOcr' | sort -u | head -20; done
say 'other record paths in libs'
for f in "$ROOT/oem/YoudaoDictPen/output/libs"/*.so*; do strings -n 6 "$f" 2>/dev/null | grep -E '/userdisk/record|/userdisk/Favorite|WordBook\.txt|logSpyCache' | sed "s#^#$(basename $f): #"; done | sort -u | head -60
echo DONE