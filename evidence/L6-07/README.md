# evidence/L6-07 · localdict (L6-07)

本目录是 \`docs/L6-07-localdict.md\` 的证据包（Tier 1 公开脱敏）。
快照 SNAP-2026-12-15 的 system_a(rootfs_x) 不包含 /userdisk；本桶主体数据位于设备
\`/userdisk/uresource/localdict\`，由 2026-12-16 的一次**只读设备探针**取得（ls / sha256sum / od），
未写设备、未加载或执行任何目标库函数。原始完整字典样本（.dat 全文件）属 Tier 0，仅保存在私有
raw vault，不进入本目录。

## 目录
- \`raw/ls_sha_2026-12-16.txt\` — \`ls -lan\` + \`sha256sum *\` 原始输出（117 文件）。
- \`raw/heads_256B_2026-12-16.txt\` — 每个文件前 256 B 的十六进制（\`od -An -v -tx1 -N256\`）。
- \`out/inventory.tsv\` — 由以上两项解析得到的 117 行清单（名字/字节/mtime/sha256/类别/头字段）。
- \`out/summary.json\` — 计数、常量、D 统计、verify 时间戳、条目列表。
- \`out/samples.json\` — 4 个全量样本（charV2-patch、ancientword-patch、phoneme-guide、spell）的
  完整解码校验摘要与 JSON schema 计数（不含完整词典正文）。
- \`out/disasm_base_dict_excerpt.txt\` — libyddal_base_dict.so 反汇编摘录（来自 L3-08 证据，XOR/readHeader）。
- \`out/probe_meta.txt\` — 探针条件与设备工具记录。
- \`scripts/\` — 采集与解析脚本（仅使用相对路径/__dirname，无本机盘符路径）。

## 复算
\`\`\`sh
# 1) 设备只读探针（把 <pen-ip> 与本机密钥替换为实际值；脚本经 stdin 送入，不把引号/管道塞进 ssh 参数）
ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < scripts/probe_ls_sha.sh > raw/ls_sha_2026-12-16.txt
ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < scripts/probe_heads.sh > raw/heads_256B_2026-12-16.txt

# 2) 清单/汇总
python3 scripts/analyze_inventory.py

# 3) 样本结构校验（Tier 0 样本不进仓库；从 raw vault 指定目录）
L6_07_SAMPLES=<tier-0-sample-dir> python3 scripts/decode_samples.py

# 4) 重新生成本 manifest（哈希）
python3 scripts/build_manifest.py
\`\`\`
\`scripts/probe_small_files.sh\` 是 8 个小样本的只读 od 转储脚本（输出 448 KB 全量十六进制，
属 Tier 0 原料，不在本目录保留）。
