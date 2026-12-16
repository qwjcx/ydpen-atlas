#!/bin/sh
grep -i 'parentcontrol' /userdata/applog/YD_PEN_APP.log 2>/dev/null | cut -c1-170
echo '=== done ==='