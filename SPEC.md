# 词典笔全系统解剖 · 工作规范（SPEC v1.1）

> 本文件是全项目的唯一规范：深度标准、证据模型、角色、波次、闸门。
> 修订须记入 §12 修订记录。作者：CX · 大肥鱼。

## 1. 目标与产物

- 产物 A：**100 张部件卡**（94 父桶 + 6 横切桶，L0–L8 + X；原 101——L5-26 小P控制台 2026-12-16 按用户裁定剔除）
- 产物 B：**7 篇跨层综合章**（启动链到 UI｜扫描→OCR→翻译→TTS｜云端请求与签名生命周期｜更新与回滚｜数据与持久化｜安全边界｜构建溯源）
- 产物 C：总目录 index.md、numbers.json、glossary.md、conflicts.md、coverage.json、可复现工具 tools/
- 验收：M6 = 脱敏 0 命中 + 质检通过 + 用户验收

## 2. 深度标准（六类 rubric）

### 2.1 等级
- **II 静态解剖**：清单与哈希、边界与接口、结构与调用链、字段/schema 表、数字口径可复算、置信标注、evidence 索引。
- **III 运行证据**：在 II 之上，**关键主张逐项各有运行证据**（命令/日志/抓包/时序/状态机，带条件）；卡级深度取**关键项最低值**。不得以一条日志代表整卡。
- 无法做到的写「II + 为何不能 III」。深度由质检核对，作者不得自报。

### 2.2 六类 rubric（必交产物）
| 类 | 用于 | 必交产物 |
|---|---|---|
| A 应用/UI | L5 | 页面清单；依赖图重建（require 边数）；生命周期钩子；.so API 全表；native 桥；资源清单；渲染路径；跨应用导航 |
| B 库/API | L3、L4 | ELF 元数据与哈希；导出符号全表/分组全表；反向依赖；关键调用链；字符串证据；数据格式；版本差异 |
| C 驱动/硬件 | L0 | 设备树/节点映射；驱动模块与 sysfs 属性；实测输出（/proc /sys dmesg）；与上层 API 对应；能力边界 |
| D 模型/数据 | L6、X | 文件清单与哈希；格式头与结构；张量/字段规格；调用链；精度/量化；输入输出样例；版本/来源 |
| E 协议/云 | L7 | 端点表；字段级 schema（必填/可选）；签名算法（描述式，不含可用密钥）；时序；错误码；prod/test 差异；可复现或不可复现原因 |
| F 系统/服务/安全 | L1、L2、L8 | 启动/服务时序；依赖与 socket/容器；权限与身份；状态机；实测 ps/日志；复现命令 |

### 2.3 关键主张（按类）
- A：依赖图 / 生命周期钩子 / 页面路由 / native 桥调用点
- B：导出符号全表 / 反向依赖 / 关键调用链
- C：节点映射 / 驱动属性 / 实测输出 / 能力边界
- D：格式头 / 张量规格 / 调用链 / 输入输出样例
- E：字段表 / 签名步骤 / 时序 / 错误分支
- F：服务时序 / 依赖 / 权限 / 状态机

### 2.4 样板（及格线）
- sample-A（小P UI 节选）、sample-D（翻译模型规格）、sample-E（小P 签名节选）已有材料；
- sample-B、sample-C 在 W0 试点后归档（须质检确认）。

## 3. 证据体系（三层 + 内容寻址）

- **Tier 0 私有原始 vault**（不公开）：原始抓包、strings、截图、日志。
- **Tier 1 公开脱敏证据包**（进公开仓库）：命令 + 脚本 + 脱敏摘录 + 输出哈希 + 预期结果 + 重现说明。
- **Tier 2 公开卡片**：只引用 Tier 1 可解析的 ID；若必须引 Tier 0 → 标 `private-evidence` 并写明需授权。
- 证据 ID（唯一规范）：**`E-<sha256[:12]>`**；桶内短别名 `Lx-yy#n` 自动映射；backlinks 自动生成。
- 三段式：原始物（不可变，sha256）→ 加工（命令+脚本+输出；记 tool 版本、cwd、exit code、输入哈希、输出哈希）→ 结论（引 E 编号）。
- 标注 **replay**（可重复）vs **recorded**（可审计）。
- 目录：`evidence/store/<sha256>` + `evidence/<bucket>/manifest.json`（E 编号 → sha256 → 描述）。

## 4. 卡片 front-matter（冻结）
```yaml
---
id: L0-05
layer: L0
title: 摄像头B·拍照
rubric: C
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 硬件面
owner: pilot
reviewer:
evidence: evidence/L0-05/manifest.json
unknowns: []
updated_at: 2026-12-15
---
```
必填：id, layer, title, rubric, depth, status, snapshot, scope, owner, reviewer, evidence, unknowns, updated_at。
- 跨层综合章（产物 B，docs/cross/*.md）不走桶卡闸门（check_gate 只扫 docs/ 顶层）；其 front-matter：id（C1…C7）/ type: chapter / layer: cross / title / rubric: 跨层 / depth: II / status: draft / snapshot / scope / owner: w10 / reviewer: "" / unknowns（非空）/ updated_at。（2026-12-16 补记）

## 5. 单一事实源（4 源）
| 文件 | 内容 | 写权限 |
|---|---|---|
| numbers.json | 数字口径 {value,source,snapshot,method} | 整合编辑 |
| glossary.md | 术语唯一写法 | 整合编辑 |
| conflicts.md | 冲突台账（允许 open） | 整合编辑 |
| coverage.json | 100 桶状态 | 整合编辑 |

- 提案：分析员在卡内写 `Proposal: number/term …`；每波结束统一合并（批量 SLA）。
- 冲突字段：cid | 类型(数值/作用域/术语/过期/工具错) | 双方主张 | 证据 | owner | status(open/裁定) | 下一步。
- 裁决：静态盘点以哈希固定的二进制为准；运行时行为以记录条件的抓包/实验为准；服务端内部无证据标未知。**允许 open**，闸门只查已登记且有处置。

## 6. 闸门与例行
| 闸 | 检查 | owner |
|---|---|---|
| G1 | front-matter schema；evidence 引用可解析；sha256 存在；无孤儿证据 | 证据管理员 |
| G2 | 卡内数字 token ↔ numbers.json：值不一致→退回；无来源→退回补口径；复算失败→记 conflict(工具错)+退回 | 整合编辑 |
| G3 | 按事实块（每个带 [Ex] 的断言块）检查置信标注；unknowns 字段存在（可写未发现+覆盖说明） | 质检 |
| G4 | 未登记冲突 0；交叉引用双向（自动 backlinks）；alias 有效 | 整合编辑 |
| G5 | 脱敏扫描（文档+evidence 索引+截图元数据+git 历史）0 命中；命中→轮换凭据→重写历史→重扫 | 证据管理员 |
| G6 | 全量自动 + 风险分层抽样：每波抽 A 2 张、B–F 每类 1 张；**某类不足 2 个则全抽**；W0 全抽 6 张；每张核 3 个关键主张，须 100% 可回原 | 质检 |

7 步例行（每波）：1 coverage_report → 2 G1 → 3 numbers_check → 4 conflicts_lint → 5 links_check → 6 redact_scan → 7 sample_review。

## 7. 采集规约
- **两轨**：静态基线快照（一次性，之后离线）+ 实验窗口（台账驱动，按需连线）。
- P0.5 预检：adb/ssh、root、分区、挂载、可用空间、dd 可用性、传输测速。
- 快照清单：分区表、boot_a/b、recovery、dtbo/vbmeta（若有）、system_a（2.5G）、system_b（空间允许）、内核/cmdline/modules、device-tree、dmesg、getprop、/proc /sys /dev 摘要、tar 全系统（排除 /proc /sys /dev /tmp /run /mnt /media /userdisk /userdata）。
- 传输：分块（512MB）+ 每块 sha256 + 失败重传 + 整体 sha256 + 恢复抽检 3 块；存 PC + 服务器双备份。
- 一致性说明：运行中 tar 非原子，快照以静态分区镜像为准。
- 隐私：X-01 只采**结构/schema/布局**，**不采用户内容**；/userdata /userdisk 只采清单+大小+schema 样例（脱敏）+空表结构。
- 未采原料 → 该桶必须写 unknown；不得既设桶又当有数据。

## 8. 角色与 16 槽（不含 Lead）
分析组 12 ｜ 返工/机动 1 ｜ 证据/采集管理员 1 ｜ 整合编辑 1 ｜ 质检 1 = 16
- 每波 ≤12 个分析任务；单桶返工 ≤3 次；第 3 次仍不过 → 强制重审（拆桶/缩范围/换上下文/Lead 接管/按 II 收口）。
- AB 角：证据管理员↔质检互备；整合编辑↔Lead 互备。

## 9. 波次（100 桶 + 7 章）
| 波 | 内容 | 数 |
|---|---|---|
| W0 | 试点 6：L0-04(C) L3-01(B) L5-24(A) L6-05(D) L7-02(E) L2-04(F) | 6 |
| W1 | L0 余 9 + L1-01,02 | 11 |
| W2 | L1-03,04,05 + L2 余 6 | 9 |
| W3 | L3 余 8 | 8 |
| W4 | L4 全 7 | 7 |
| W5 | L5 10 + L6 2 | 12 |
| W6 | L5 10 + L6 2 | 12 |
| W7 | L5 9 + L6 2 | 11 |
| W8 | L5 8 + L6 1 + L7 3 | 12 |
| W9 | L7 1 + L8 5 + X 2 | 8 |
| W10 | X 4 + 跨层综合章 7 | 11 |
| W11 | 整理 + 质检 + 发布 | — |

里程碑：M0 规范｜M0.5 预检+最小采样｜M0.6 W0 试点通过+容量表｜M1 全量快照+erofs 解包+inventory+桶表冻结 v1｜M2 W1–W4（35 桶）｜M3 L5｜M4 L6+L7｜M5 L8+跨层章+质检｜M6 发布。

## 10. 脱敏与发布红线
- 私有 vault 与公开文档分离；收集即隔离敏感值；文档**连前缀都不留**（标签+长度+盐化指纹）。
- 禁词：本机路径、设备序列号、完整密钥、私钥、CA 文件名、/data1/hardware 构建路径。
- 扫描覆盖：文档 + evidence 索引 + 截图元数据 + git 历史。
- 许可证只覆盖原创代码与文档（代码 MIT / 文档 CC BY 4.0）；不覆盖第三方固件/模型/资源。
- 公开仓库不含固件镜像、模型权重、原始抓包、可执行签名实现。

## 11. 服务器规约（2 核 / 1.85GB 可用 / 15GB 盘）
- 账号：ydpen（非 root，sudo NOPASSWD）；目录 <server-root>/{data,work,docs}
- 集中预计算一次成型（precompute.py）→ 每桶文本切片 → 分析员只读文本。
- 重任务队列：flock 串行 + nice + 内存上限 + 超时 + 输出上限；同时只跑 1 个重任务；capstone 分块。
- 默认不编译 QuickJS（无明确问题时）。
- 记录工具版本（服务器 Python 3.12 为准）与 cwd；路径用仓库相对路径或 artifact ID。

## 12. 修订记录
- v1（2026-12-15，开工）：初版；落实 v6 方案全部要点；作者 CX·大肥鱼。
- v1.1（2026-12-16，收官）：100 桶 reviewed（L5-26 小P控制台按用户裁定剔除，101→100）；7 篇跨层章入 docs/cross/；X-04 勘误（全树 ELF 1,068→1,069 / 279,460,604→279,901,124 B）；tools/redact_scan.py 改为无字面量正则版；补跨层章 schema 说明；新增 tools/gen_mindmap.py、tools/gen_index.py。
