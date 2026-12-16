# L5-00 · 应用通用框架 — 证据包（Tier 1，公开脱敏）

快照 SNAP-2026-12-15 · rubric A · 深度 II。对象：38 个已安装小程序（`/userdisk/secondary/miniapp/data/mini_app/pkg/<appid>/<a|b>/`）的 `manifest.json` 与 `*.js.bin` 原子表；框架库/路由结论引用 L3-01、L3-02、L3-03、L4-01..07、L4-06、L4-07、L5-24。

## 1. 数据来源与口径

- 设备只读：`pen_stats.sh` 采集 38 个 app 的目录大小（`du -sk` KB）、活动目录 a/b 列表、libs 文件名（非 .so 名字经 `sanitize_stats.js` 替换为 `[redacted-non-so]`）、扩展名计数。
- `pen_bins.sh` 把 38 个 app 的 `manifest.json` 与 `*.js.bin` 以 tar 流导出到本地临时目录；本证据包**不收录**固件二进制/清单原件（Tier 0），只保留解析后的派生统计。
- 原子表解析：QuickJS 字节码头 = 版本字节(1) + leb128 原子数 + 原子串表（每项 `(len<<1)|is_wide`，UTF-8 或 UTF-16LE）。只读原子表，不解析对象区，不反编译。
- JSAPI 词表：core 16 类的成员名取自 `evidence/L4-01/core_members.tsv`（去 lifecycle），secondary 10 类取自 `evidence/L4-02/raw/libjsapi_export_methods_classified.json` 的 `jq_methods`；模块字面量取自 `evidence/L4-01/module_map.tsv` 与 L4-02 §3.2。
- 分类/系统标记：取自 `evidence/L4-06/local_packages_{primary,secondary,thirdparty}.json`（33/38 命中，5 个 app 不在 PackageList）。
- 深度 II：未执行字节码、未启动/切换小程序、未抓日志或网络；JSAPI 命中是**词法下界**，不是运行期调用。

## 2. 复现步骤（PowerShell 示例；占位符请替换）

```powershell
# 0) 进入本目录（evidence/L5-00）
# 1) 只读采集设备统计（ssh 命令经 stdin，勿内联管道/引号）
ssh -i <key> -p <pen-port> root@<pen-ip> 'sh -s' < pen_stats.sh > _tmp_pen_stats.txt
node sanitize_stats.js            # -> pen_stats.txt（脱敏版）
# 2) 导出并解包 js.bin + manifest 到临时目录 _tmp_bins
ssh -i <key> -p <pen-port> root@<pen-ip> 'sh -s' < pen_bins.sh > _tmp_bins.tar
New-Item -ItemType Directory _tmp_bins | Out-Null; tar -xf _tmp_bins.tar -C _tmp_bins
# 3) 派生
node analyze_apps.js ./_tmp_bins ./pen_stats.txt
node derive_jsapi.js
node derive_structure.js ./_tmp_bins
node derive_aggregates.js
node build_manifest.js
# 4) 清理 Tier 0 输入（不随证据包发布）
Remove-Item -Recurse -Force _tmp_bins, _tmp_bins.tar, _tmp_pen_stats.txt
```

预期值（可复算）：apps=38；js.bin=2164（其中 27 个在 services/ 或 providers/，分布在 20 个 app）；js.bin 字节 55,066,059；atoms 483,217（wide 11,147）；require 边 11,573；页面 526（36 个 app）；libjsapi 34 个 app；.so 65；`du -sk` 合计 1,354,224 KB；悬空 require 目标 0；拍照朗读 39 bin / 6965 atom / 147 边（与 numbers.json 一致）。

## 3. 产物清单

| 文件 | 说明 |
|---|---|
| pen_stats.sh / pen_bins.sh | 设备只读采集脚本（大小/扩展名/libs；js.bin+manifest 导出） |
| sanitize_stats.js / pen_stats.txt | 统计脱敏与脱敏后的原始统计文本 |
| analyze_apps.js | 主分析：manifest、原子表、require 图、页面、生命周期、JSAPI 命中、导航、库清单 |
| derive_jsapi.js | 类限定 JSAPI 使用面（模块字面量 / 唯一驼峰成员名） |
| derive_structure.js | 主题/Vue/webpack 等结构标记统计 |
| derive_aggregates.js | 汇总为 aggregates.json |
| build_manifest.js / manifest.json | 证据清单（E-<sha256[:12]>） |
| apps.json / apps_table.tsv | 38 app 逐项表（含 appid/名称/版本/分类/大小/js.bin/边/页面/.so） |
| framework_summary.json | 跨 app 总量 |
| jsapi_usage.json | 逐 app 词法命中 + 聚合（含原始口径） |
| jsapi_class_table.json | 26 个 JS*Proxy 类的类限定命中表 |
| depgraph_all.json | 逐 app 节点/边/入度/根/悬空 |
| pages.json | 逐 app 页面数组（app.js.bin 的 `pages/...` 原子）+ 入口 require |
| lifecycle.json | 逐 app 钩子/命令/Vue 标记模块计数 |
| nav.json | 逐 app `falcon://` 原子与目标（词法提取，含启发式） |
| structure_summary.json | 主题 atom、multi-instance、render/staticRenderFns、__file 等统计 |
| aggregates.json | 文档引用的聚合数字（edges/pages/lifecycle/nav/resources） |
| numbers_refs.json | 本卡引用的 numbers.json 键对账（一致/MISMATCH-Proposal） |

## 4. 方法限制与未知

- 词法命中含通用词歧义：`close/connect/disconnect/isConnected/open/stop/play/call` 等 24 个成员名跨类共享；`jsapi_class_table.json` 的「唯一驼峰成员名」口径把跨类共享名剔除。
- `nav.json` 的 target 由 `falcon://` 原子之后 1–2 个原子拼出，含 `$appid` 模板与少量非导航字面量；只作趋势计数。
- 页面清单取自 app.js.bin 的 `pages/*.{js,vue}` 原子；输入法（8001666679481944）的 app.js.bin 只 require `./app-*.js`、无 pages 数组；小P控制台（8001788800000012）无 .js.bin（含脚本/凭据类非 .so libs 文件，文件名不收录）。
- 未反编译、未运行、未抓 logcat/网络；生命周期时序与 native 桥实际触发均为【未知】。
- 脱敏：无本机绝对路径、设备 IP、SN、密钥值；CRT/KEY 文件名不收录，只留计数。
