# L5-31 下拉菜单（TopPanel，appid 8080222501178405）证据包

> rubric A · snapshot SNAP-2026-12-15 · 预设 .amr 2.8.10 静态解剖 + 设备只读探针 · 深度 II

## 原料与边界
- 预设包：`rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080222501178405.amr`（2,851,310 B，sha256 `2c70e934b2cdbd265b9beaf0f262a6a1996dc6db30bec643c078005cf302c277`），只读取回。
- Tier 0 原始物（.amr、解包树、.js.bin）不入本目录，存于仓库外 `vault_evidence_raw/L5-31/raw/`（不可变）。
- 本目录只有派生输出、脚本与设备只读探针记录。包内 **无 .so / 无 libs/**，因此无 ELF 报告；系统 JSAPI 归 L4-02。
- 方法：QuickJS 字节码头 atom 串表解析（不解析对象区、不反编译、不执行）；`*Token` 为订阅句柄变量名，不是凭据。

## 文件
| 文件 | 模式 | 说明 |
|---|---|---|
| app_audit.json | replay | ZIP/manifest/cert/成员/资源/atom 审计 + 86 组 appid→名称常量表 |
| depgraph.json | replay | require 依赖图：10 节点 / 20 边 / 3 根 / 0 悬空 |
| pages.json | replay | 2 条页面路由、入口模块、hooks/vue 原子、内联源文件、scope id、26 主题 |
| hooks.json | replay | 生命周期钩子、框架命令、Vue 钩子 → 模块矩阵 |
| bridge.json | replay | 16 个 JSAPI getter（13 核心类 + 3 应用 getter）、$service_proxy 14 服务、2 条 falcon:// 服务路由、32 个事件回调名、常量表计数 |
| ui_strings.json | replay | 4 个模块宽字符 atom（49 条） |
| stats.json | replay | 关键计数汇总 |
| atom_tables.json | replay | 10 个 .js.bin 的 QuickJS atom 表（3,159 atom，宽 49）；构建路径样 atom 已替换为 `<redacted-src-path>/<basename>` |
| installed_compare.json | replay | 设备只读探针 vs 预设包对账（257 文件、10/10 js.bin md5 一致、manifest 一致、无 libs、data/ 空） |
| device_probe.txt / device_probe.sh | recorded | 设备只读探针输出与脚本（2026-12-16T04:18:50Z；仅 ls/find/md5sum/stat/grep/pidof/du） |
| README.md / fetch_amr.sh / parse_atoms.py / analyze_app.py / compare_installed.py / make_manifest.py | replay | 复现脚本 |

## 复现
```
SERVER=<server-host> SSH_PORT=<port> SSH_KEY=<key-file> sh fetch_amr.sh
python3 parse_atoms.py        # 需要 vault_evidence_raw/L5-31/raw/pkg
python3 analyze_app.py        # 需要 atom_tables.json
python3 compare_installed.py  # 需要 device_probe.txt
python3 make_manifest.py      # 重建 manifest.json（E-<sha256[:12]>）
```
脚本路径均相对 `__dirname` 或环境变量；不含本机绝对路径、设备 SN、完整密钥或内网 IP。

## 脱敏
- 无凭据字面量：atom 扫描 0 个 key/secret/password 赋值或高熵 token（`*Token` 是订阅句柄变量名）。
- 构建路径样 atom（`../../...` 相对源码仓路径）已替换为 `<redacted-src-path>/<basename>`。
- 无完整 SN、无 IP、无用户内容（设备 data/ 只记 0 文件与 4096 B du 口径）。
- 本目录不含 .amr/.js.bin/.so/.png 等 Tier 0 原始二进制。
