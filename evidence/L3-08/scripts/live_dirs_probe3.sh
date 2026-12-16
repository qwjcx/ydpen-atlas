#!/bin/sh
echo '== /userdisk/uresource:'
ls -la /userdisk/uresource 2>/dev/null | head -15
echo '== /userdisk/uresource/localdict:'
ls -la /userdisk/uresource/localdict 2>/dev/null | head -30
echo '== /oem/YoudaoDictPen/output/localdict ->' $(readlink /oem/YoudaoDictPen/output/localdict 2>/dev/null)
echo '== uresource/localdict depth2:'
find /userdisk/uresource/localdict -maxdepth 2 2>/dev/null | head -40
echo DONE