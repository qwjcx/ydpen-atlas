# 词典笔全系统解剖 · 完成记录（TODO 终稿）

> 2026-12-16 收官：**100/100 桶 reviewed（depth 全 II）+ 7 篇跨层综合章 + 全景思维导图**；`check_gate --hash` PASS、numbers 1833 / 0 bad、conflicts 165 行 / 0 bad、redact 0 命中。

## 波次
- ✅ W0 6 桶（含 G6 试点）· W1 11 · W2 9 · W3 8 · W4 7 · W5 12 · W6 12 · W7 11（原 12，L5-26 拿掉）· W8 12 · W9 8 · W10 4 + 7 章 = **100 桶 + 7 章**
- ✅ 用户裁定：**L5-26 小P控制台 已拿掉**（101→100；`coverage.json` 的 `meta.excluded` 在册）
- ✅ W11 收官：evidence_index 重建（2,421 条 / 100 桶）· index.md 重建 · README / LICENSE / LICENSE-DOCS · SPEC v1.1 · redact_scan 正则版（无字面量密钥）· 全库终检

## 最终交付物
- **MINDMAP.html** — 超大整体思维导图（离线自包含、可折叠可搜索；底层 → 顶层）
- **MINDMAP.md** — 同内容 markmap 兼容大纲；数据 `report/mindmap-data.json`；生成器 `tools/gen_mindmap.py`
- 100 张部件卡（docs/）+ 7 篇跨层章（docs/cross/）· 台账 numbers/conflicts/glossary/coverage/evidence_index/inventory · 工具 tools/

## 最终数字
- 卡 100 · 章 7 · numbers 1833 · conflicts 165 · glossary 175 · evidence 2421 · 导图要点 318
- 导图分层：L0 10 / L1 5 / L2 7 / L3 9 / L4 7 / L5 38 / L6 8 / L7 5 / L8 5 / X 6（桶）+ C 7（章）

## 已知遗留（不阻塞交付）
- conflicts.md 余下 open 项：需动态验证或厂商确认（见各条 status/下一步）
- 全库深度 II：尚无 III 运行验证窗口（各卡 unknowns 已列明）
- report/ 为内部工作台账（含过程笔记），不随公开仓库发布（.gitignore）
- 设备上的项目期注入已还原（2026-12-16）：antishutdown_off.sh（守卫/标记/钩子） + mitm_off.sh（停 mitm、hosts 还原、CA 回 148）——见 report/w11-restore.md；sshd（/userdisk/ssh）保留供收尾访问
