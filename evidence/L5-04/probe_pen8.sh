ls /userdisk/uresource 2>/dev/null | head
ls /userdisk/uresource/localdict 2>/dev/null | grep -Ei 'longchao|jc|cj|patch|ja|ko' | head -30
echo '== sizes =='
ls -la /userdisk/uresource/localdict 2>/dev/null | grep -Ei 'longchao|jc-dict|cj-dict|patchV2' | head -20
echo '== oem nmt on pen =='
ls -la /oem/YoudaoDictPen/output/nmt 2>/dev/null | head
ls /oem/YoudaoDictPen/output/nmt/transformer_c2e 2>/dev/null | head -8
echo '== nmt libs on pen =='
ls -la /oem/YoudaoDictPen/output/libs 2>/dev/null | grep -E 'mini-nmt|qwen2translate|mini-llm|base_nmt' 