# L8-05 披露建议 · 证据包

> 桶：L8-05（rubric F，结论 / 优先级 / 建议 / 路线） · 快照：SNAP-2026-12-15 · 维护：w9
> 本目录是 Tier 1 公开脱敏证据包：只含脚本、派生统计与防御性建议；不含任何凭据值、设备序列号、私钥、内网 IP、本机绝对路径、原始固件或可直接利用步骤。

## 1. 用途与输入

- 输入（仓库相对路径）：`conflicts.md`（103 条 C 行，唯一冲突台账）、`docs/*.md`（88 张既有卡 + 本卡）、`numbers.json`、`coverage.json`、`report/w*-consolidation.md`。
- 本包把 103 条冲突逐行归入披露优先级（高 / 中 / 低 / 信息）、主题与建议编号，并给出内部一致的复算校验。
- 边界：不修改 `numbers.json` / `coverage.json` / `glossary.md` / `conflicts.md` / `SPEC.md` 或任何他桶文件；Tier 0 原始物不入库。

## 2. 文件清单

| 文件 | 说明 | 模式 |
|---|---|---|
| `scripts/classify_conflicts.py` | 解析 `conflicts.md` 并以显式分级表输出台账与统计；校验 103/103 全覆盖 | replay |
| `disclosure_ledger.tsv` | 103 行冲突分级台账（cid / 级别 / 主题 / 主桶 / 建议 / 路由 / 披露时机 / 短标签） | replay |
| `disclosure_ledger.json` | 同一台账的 JSON 版 + 分级/主题/路由计数 + 高等级主桶清单 | replay |
| `recommendations.tsv` | 20 条防御性建议（厂商 V-01..V-09、用户 U-01..U-06、披露 D-01..D-05）及验收与回指 | replay |
| `scripts/verify_pack.py` | 覆盖校验 + 计数一致性 + 引用完整性 + 脱敏自扫；写入 `verify_report.txt` | replay |
| `verify_report.txt` | 校验输出（确定性，无时间戳） | replay |
| `scripts/make_manifest.py` | 计算各产物 sha256 并生成 `manifest.json` | replay |
| `README.md` | 本说明 | replay |
| `manifest.json` | 桶内 E-ID 索引（E-<sha256[:12]>） | — |

## 3. 复算

在仓库根目录依次运行（仅需标准库 Python 3）：

1. `python evidence/L8-05/scripts/classify_conflicts.py`
2. `python evidence/L8-05/scripts/verify_pack.py`
3. `python evidence/L8-05/scripts/make_manifest.py`

说明：脚本通过 `__file__` 定位仓库根，不依赖绝对路径；输出为 UTF-8、LF 换行。

## 4. 分级口径与复算结果

| 级别 | 定义 | 行数 |
|---|---|---:|
| 高 | 凭据/固定签名密钥候选已可静态提取；或对用户影响大且修复路径明确 | 10 |
| 中 | 完整性、调试面、测试开关、日志/配置、权限面等防御性缺陷或待验证项 | 40 |
| 低 | 可用性/口径/工具误判等次要观察 | 13 |
| 信息 | 术语、勘误、旧路径/旧计数等仅内部修正、不进入外披露 | 40 |

- 合计 103（校验脚本断言等于 `conflicts.md` 的 C 行数）。
- 主题分布：凭据/签名材料 14、安装态完整性 32、引导/OTA 2、测试开关/网络 4、本地权限/工具 2、行为口径 9、信息 40。
- 高等级主桶（按证据列首个桶）：L5-14、L5-15、L5-18、L5-19、L5-20、L5-23、L5-25、L5-29、L5-38、L6-08（10 桶）。

## 5. 防御性与脱敏声明

- 全包不含任何凭据原值、前缀、掩码值、设备序列号、私钥、完整 URL 或内网 IP；只引用冲突编号、桶号、计数与形态描述。
- 仅做防御性分析与修复建议，不包含漏洞利用步骤、载荷或可执行攻击代码。
- 本卡写于同波次 L8-01..04 并行编写期间；分级以 `conflicts.md` 全账与既有 88 卡为锚，待四卡落盘后由 Lead/整合编辑复核编号与权重。
- 文档部分遵循项目 CC BY 4.0；脚本为原创，MIT。
