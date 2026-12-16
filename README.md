# 词典笔全系统解剖（ydpen-atlas）

> 对一台有道词典笔 **X7（Rockchip RK3562）** 从 SoC 到云端做一次全栈静态解剖：**100 张部件卡 + 7 篇跨层综合章 + 一张自下而上的全景思维导图**。每条断言都带【确证】/【推断】/【未知】与可复算的证据锚（E-ID）。

## 一眼看全（先看这个）

- **[MINDMAP.html](MINDMAP.html)** — 离线自包含、可折叠可搜索的**超大整体思维导图**（底层 → 顶层，100 桶 + 7 章 + 317 条要点）
- **[MINDMAP.md](MINDMAP.md)** — 同内容的 markmap 兼容大纲
- **[index.md](index.md)** — 全书总目录（按层列全部卡片与跨层章）
- 跨层综合章：[docs/cross/](docs/cross/)（启动链到 UI｜扫描→OCR→翻译→TTS｜云端请求与签名生命周期｜更新与回滚｜数据与持久化｜安全边界｜构建与溯源）

## 规模（随仓库自带的台账可复算）

| 项 | 数 | 台账 |
|---|---:|---|
| 部件卡（L0–L8 + X） | 100（depth 全 II） | coverage.json |
| 跨层综合章 | 7 | docs/cross/ |
| 数字台账 | 1833 键 | numbers.json |
| 冲突台账 | 165 条 | conflicts.md |
| 术语 | 175 条 | glossary.md |
| 证据条目（Tier 1 文本/JSON/脚本） | 2421 条 / 100 桶 | evidence_index.json |
| 导图要点 | 317 条 | MINDMAP.md |

设备侧：RK3562（4×Cortex-A53）· 1 GiB 内存 · eMMC 29.125 GiB · 480×960 屏 · 双摄（SC2356 扫描头 + gc05a2 拍照）· 固件 2.8.11 · 快照 `SNAP-2026-12-15`。

## 目录结构

| 路径 | 内容 |
|---|---|
| `docs/` | 100 张部件卡（L0 硬件 10 · L1 引导内核 5 · L2 系统运行 7 · L3 系统库 9 · L4 运行时与 API 7 · L5 应用 38 · L6 模型与数据 8 · L7 云端与协议 5 · L8 安全 5 · X 横切 6） |
| `docs/cross/` | 7 篇跨层综合章 |
| `evidence/` | 各桶证据包（manifest.json + 派生文本/JSON/脚本；Tier 1 脱敏） |
| `MINDMAP.html` · `MINDMAP.md` | 全景思维导图（`tools/gen_mindmap.py` 生成） |
| `numbers.json` | 单一数字口径（value/source/method/snapshot/status/note） |
| `conflicts.md` | 冲突台账（open / closed，允许未决） |
| `glossary.md` | 术语唯一写法 |
| `coverage.json` | 桶表（100 桶，含 wave/status/depth/appid）与波次记录 |
| `evidence_index.json` | 2421 条 E-ID 全局索引（`tools/evidence_index.py`） |
| `inventory.json` | 根文件系统全量清单（4,035 文件 + 1,114 链接） |
| `tools/` | 复算/质检工具（见下） |
| `SPEC.md` | 工作规范：深度 rubric / 证据模型 / 13 字段 front-matter / 闸门 / 脱敏红线 |

## 复算与质检（只需要 Python 3.10+ 标准库）

```bash
python tools/check_gate.py --hash   # 结构闸门 + front-matter 13 字段 + E-ID 解析 + 每桶 manifest sha256 复算
python tools/numbers_check.py       # numbers.json 结构/重复检查
python tools/conflicts_lint.py      # conflicts.md 8 列 lint
python tools/coverage_report.py     # 100 桶状态统计
python tools/redact_scan.py         # docs+evidence 敏感模式扫描（正则，无字面量密钥）
python tools/evidence_index.py      # 重建 evidence_index.json
python tools/gen_mindmap.py         # 重建 MINDMAP.md / MINDMAP.html / report/mindmap-data.json
python tools/gen_index.py          # 重建 index.md 总目录
```

## 读法建议

1. 打开 `MINDMAP.html` 搜一个词（如 `localdict`、`签名`、`RKNN`、`9307`）看它在整台机器里的位置；
2. 沿 `L0 → L8 → X` 挑感兴趣的层，读对应 `docs/<ID>-*.md` 的 §0/§1；
3. 想看“一条链怎么走通”，读 `docs/cross/C1…C7`（端到端 7 条主线）；
4. 要引用数字去 `numbers.json` 查 source/method；有分歧去 `conflicts.md` 看双方主张与状态。

## 方法与边界（重要）

- **深度一律 II（静态解剖 + 只读探针）**：全部为离线派生（解包、atom/ELF/字符串解析、反汇编要点）与设备/服务器只读采样；**未做**运行注入、未改设备、未抓包（个别运行证据来自旧调查回填并已标注）。
- **只发布 Tier 1**：不含固件/模型/`*.amr`/`.so` 本体；证据里只有派生文本/JSON/脚本。凭据一律掩码占位（`[REDACTED-CRED]`），不提供可用值。
- **安全面为防御性分析**：`L8-*` 与 `C6` 只描述结构、风险与修复/披露建议（见 `docs/L8-05-披露建议.md`），不含可直接利用的载荷或步骤。
- **发现凭据类问题请走负责任披露**；本项目仅为研究/教学目的，商标与版权归原权利人。
- 快照 `SNAP-2026-12-15`；设备为自定义研究环境，含项目期注入（如防关机守卫、mitm 开关等），各卡已把“原厂面”与“项目期注入”分开标注。
- 已剔除：`L5-26 小P控制台`（自装研究件，不属于原厂面；见 `coverage.json` 的 `meta.excluded`）。

## 许可

- 代码（`tools/`）：**MIT**，见 [LICENSE](LICENSE)
- 文档与图表（`docs/`、`docs/cross/`、`MINDMAP.*`、`README.md`、`index.md`、`SPEC.md`、`glossary.md`、`conflicts.md` 等）：**CC BY 4.0**，见 [LICENSE-DOCS](LICENSE-DOCS)
- 证据摘录（`evidence/`）：随文档 CC BY 4.0；原始固件/模型/`.amr`/`.so` 不随仓库分发。

## 作者

CX · 大肥鱼 · 2026-12
