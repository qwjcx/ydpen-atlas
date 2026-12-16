echo '== llmModel on pen =='
ls -la /oem/YoudaoDictPen/output/nmt/llmModel 2>/dev/null
echo '== nmt on pen =='
ls -la /oem/YoudaoDictPen/output/nmt 2>/dev/null
echo '== cfg =='
cat /oem/YoudaoDictPen/output/nmt/llmModel/model.cfg 2>/dev/null
echo '== mount oem =='
mount | grep -E 'oem|/userdata' | head -8
echo '== sha =='
sha256sum /oem/YoudaoDictPen/output/nmt/llmModel/model.cfg /oem/YoudaoDictPen/output/nmt/llmModel/tokenizer.txt 2>/dev/null
echo done