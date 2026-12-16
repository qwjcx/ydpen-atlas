set -u
cd /home/ydpen/ydpen/data/rootfs_x || exit 1
echo '== grep resource loader refs =='
grep -r -a -l -E 'uresource|/localsound|localdict|localres|local_packages|resources/fonts' etc usr/bin usr/sbin oem/YoudaoDictPen/output/libs oem/YoudaoDictPen/output/configs oem/secondary/etc/miniapp 2>/dev/null | head -60
echo '== grep ResourceManager/SoundPlayer refs =='
grep -r -a -l -E 'ResourceManager|SoundPlayer|SoundRecord' etc usr/bin usr/sbin oem/secondary/etc oem/YoudaoDictPen/output/configs 2>/dev/null | head -40
echo '== ResourceManager strings filtered =='
strings -n 5 oem/YoudaoDictPen/output/ResourceManager 2>/dev/null | grep -E 'resource|uresource|local|font|sound|theme|download|update|http|/oem|/userdisk|\.dat|\.json|\.zip|\.tar' | head -80
echo '== sizes =='
ls -la oem/YoudaoDictPen/output/ResourceManager oem/YoudaoDictPen/output/SoundPlayer oem/YoudaoDictPen/output/SoundRecord
echo '== fonts manifest count =='
ls oem/secondary/etc/miniapp/resources/fonts | wc -l
echo '== local_packages head =='
head -c 1500 oem/secondary/etc/miniapp/resources/local_packages.json; echo
echo '== localres =='
ls -la oem/YoudaoDictPen/output/localres; head -c 600 oem/YoudaoDictPen/output/localres/recording.json; echo
echo '== configs =='
ls -la oem/YoudaoDictPen/output/configs; find oem/YoudaoDictPen/output/configs -type f | head -40
echo '== usr/lib resource-related libs =='
ls usr/lib | grep -E 'yddal|falcon|dict|sound|resource|tts|yd' | head -60
echo '== end =='