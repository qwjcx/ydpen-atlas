#!/bin/sh
# X-03 logs probe: read-only; lines carrying SN/MAC are dropped before output
echo '== ResourceManager.log =='
wc -c /data/applog/ResourceManager.log; tail -c 3000 /data/applog/ResourceManager.log | grep -v -E '(^|[^A-Za-z])(SN|MAC)[:=]'
echo '== SoundPlayer.log head =='
head -c 800 /data/applog/SoundPlayer.log | grep -v -E '(^|[^A-Za-z])(SN|MAC)[:=]'
echo '== SoundRecord.log head =='
head -c 800 /data/applog/SoundRecord.log | grep -v -E '(^|[^A-Za-z])(SN|MAC)[:=]'
echo '== end =='