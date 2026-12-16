# evidence/L7-05 · 上报与埋点（Tier 1 公开脱敏证据包）

- 快照：SNAP-2026-12-15；原料为服务器 rootfs_x 解包树（只读 SSH）+ 既有卡片/证据（L7-01/L7-03/L7-04/L1-05/L4-01/L4-02/L5-00/L5-03/L5-11/L5-34/L5-38/L5-05）。
- 方法：Python 3.12.3 只读扫描（可打印 ASCII 串、关键词计数）；pyelftools 0.33 列符号；capstone 5.0.7 AArch64 反汇编（PLT/GOT 解析 BL 目标 + ADRP/ADD 字符串注解）。
- 工具版本：python 3.12.3 / capstone 5.0.7 / pyelftools 0.33（服务器侧）。
- 脚本（均在 scripts/，输入根由环境变量 ROOTFS_X 给出，输出目录由 OUT 给出；不在脚本内写任何本机/服务器绝对路径）：
  - scan_strings.py：全树关键词扫描（含 .amr 原始字节），输出 JSON；结果摘要见 02_scan_hits.txt
  - dump_filtered.py：对 6 个关键库导出含 log/report/upload 等关键词的唯一串 + 偏移
  - syms_log.py：.dynsym/.symtab 过滤符号表
  - disasm_log.py / disasm_annot.py：带 BL 目标与字符串注解的反汇编器
  - scan_report_urls.py：全树 URL 扫描（筛 report/log/upload/record 等）
  - build_evidence.py：把原始输出按脱敏表清洗为本目录 01–18 文件；敏感字面量清单由环境变量 REDACT_FILE 提供（不进公开仓库）
- 脱敏：凭据形态串（自定义密钥 scheme、32 位 hex/base62 形态、zip 口令、厂商口令串）一律置为 <REDACTED-CRED ...>；构建路径置 <BUILD_PATH>；SN 不落盘；不写笔的私网地址（以 <pen-ip> 代替）；未脱敏原始扫描输出（Tier 0）不入公开 evidence/。
- 局限：全部为静态证据（字符串、符号、反汇编、配置原文），未联网抓包、未在笔上运行上报；所有“时序”为按调用/字段重建的静态流程（【推断】处已在卡内标注）。
- 深度：II（rubric E 的字段表/签名步骤/时序/错误分支均有静态原文与反汇编，但无运行期抓包/服务端响应）。