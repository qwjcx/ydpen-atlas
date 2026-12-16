#!/bin/sh
echo '== host:' $(uname -m)
for d in /openccconfig /userdisk/openccconfig /oem/openccconfig /userdisk/resource/localdict /userdisk/resource/osconfig; do
  if [ -d "$d" ]; then echo "DIR $d"; ls -la "$d" 2>/dev/null | head -12; else echo "NODIR $d"; fi
done
for d in /userdisk/openccconfig/config /openccconfig/config; do
  if [ -d "$d" ]; then echo "CFG $d"; ls "$d" 2>/dev/null | head -30; fi
done
echo '== mount hints:'
grep -E ' /userdisk | /oem | / ' /proc/mounts 2>/dev/null | head -6
echo DONE