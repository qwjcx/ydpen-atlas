echo '== userdata =='
ls -la /userdata 2>/dev/null | head -40
echo '== uresource =='
ls -la /userdata/uresource 2>/dev/null | head -60
echo '== find llmModel/model.npz/tokenizer.txt =='
find /userdata -maxdepth 7 \( -name llmModel -o -name 'model.npz' -o -name 'tokenizer.txt' \) 2>/dev/null | head -40
echo '== find nmt dirs =='
find /userdata -maxdepth 7 -type d -name 'nmt' 2>/dev/null | head -10
echo '== oem nmt =='
ls -la /oem/YoudaoDictPen/output/nmt 2>/dev/null | head -20
echo '== proc maps libmini-llm =='
for p in /proc/[0-9]*; do if grep -q 'libmini-llm.so' $p/maps 2>/dev/null; then echo "$p $(cat $p/comm 2>/dev/null)"; fi; done
echo '== open fd model files =='
ls -l /proc/[0-9]*/fd/* 2>/dev/null | grep -E 'model\.npz|tokenizer\.txt|llmModel' | head -20
echo '== ro mounts =='
mount 2>/dev/null | grep -E ' /userdata| /userdisk| /oem| / ' | head -10