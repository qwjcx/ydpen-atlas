#!/bin/sh
echo '== /userdisk top:'
ls /userdisk 2>/dev/null | head -40
echo '== /userdisk/resource:'
ls /userdisk/resource 2>/dev/null | head -30
echo '== /oem/YoudaoDictPen/output top (names only):'
ls /oem/YoudaoDictPen/output 2>/dev/null | head -60
echo DONE