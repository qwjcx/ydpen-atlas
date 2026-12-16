# L5-11 家长管控（appid 8001671616562847）证据包

- 快照：SNAP-2026-12-15；本包为 Tier 1 公开脱敏证据（派生统计 + 脚本 + 脱敏摘录）。
- 原料：rootfs_x 预设 `.amr`（`oem/secondary/etc/miniapp/resources/presetpkgs/8001671616562847.amr`，167,823 B / sha256 `344f2fa4be919415ea758a334dda4ed1417ef8c995c2cf612d7933c5da85c56f`）与笔上已安装树（只读：`/userdisk/secondary/miniapp/data/mini_app/pkg/8001671616562847/b/`）。
- 原始 `.amr` / 解出的 `.js.bin`、`.so` 属 Tier 0 固件内容，不随本包发布；`raw/` 为本地临时目录（已删）。

## 1. 文件

| 文件 | 说明 |
|---|---|
| `atom_tables.json` | 4 个 js.bin 的 QuickJS 原子表（50/56/64/209，合计 379，宽字符 0） |
| `depgraph.json` | require 图：4 节点 / 0 边 / 4 根 / 0 悬空；app.js 的 pages 与 services 注册 |
| `elf_report.json` | 两个 .so 的 ELF64 全量解析（段、DT_NEEDED、dynsym 全表、导入、JS*Proxy 类）；构建 RPATH 已替换为 `<build-path-redacted>` |
| `so_symbols.json` | 导出符号按类/命名空间分组（YDALAPI::YParentControlPrivate 40 / YParentControlModule 23 / YPARENTCONTROLCOMMON 6 / YAWebSocketEngine 5 等） |
| `jsapi_class_symbols.json` | JSParentControlProxy 的 26 个类符号（构造/析构 + 12 JS 方法 + 7 信号处理器 + 2 生命周期） |
| `so_strings.json` | 两个 .so 的可读 ASCII 串（≥4）；构建路径剔除；`key=` 值 3 条脱敏为 `key=<redacted>` |
| `so_literals.txt` | 精选字面量（URL/API/DDL/日志/字段名） |
| `app_audit.json` | .amr 哈希、manifest 字段、cert 6 条逐条重算、盘上 b/ 树 md5/size 对账 |
| `app_stats.json` | 本桶计数汇总（数字口径来源） |
| `cross_app_usage.json` | 同批已有卡的桶的 atom_tables 中 parentcontrol 词法命中（读时点） |
| `device_*.txt` | 笔上只读探针输出（安装树、md5、maps、DB schema/pragma、行数、日志摘录已脱敏） |
| `scripts/` | 解析/统计脚本与只读探针脚本（均为相对路径/`__dirname`，无盘符、无 IP） |

## 2. 复现

前置：Node.js ≥ 20（用了 `BigInt` read 方法与 `node:crypto`）；笔的 SSH 访问经跳板/本地会话提供（本包脚本不含 IP/密钥路径）。

```sh
# 1) 取预设 .amr（从 rootfs_x 快照或服务器解包树，只读）
mkdir -p evidence/L5-11/raw/extracted
scp -P <port> -i <keyfile> <user>@<server>:<rootfs_x>/oem/secondary/etc/miniapp/resources/presetpkgs/8001671616562847.amr evidence/L5-11/raw/8001671616562847.amr
tar -xf evidence/L5-11/raw/8001671616562847.amr -C evidence/L5-11/raw/extracted
# 2) 派生
node evidence/L5-11/scripts/parse_atoms.js
node evidence/L5-11/scripts/depgraph.js
node evidence/L5-11/scripts/elf_dump.js
node evidence/L5-11/scripts/symbols_scan.js
node evidence/L5-11/scripts/api_table.js
node evidence/L5-11/scripts/strings_scan.js
node evidence/L5-11/scripts/literals_curated.js
# 3) 设备只读探针（输出到 device_*.txt；device_installed.txt 供 build_audit.js 读取）
ssh -i <keyfile> -p <port> root@<pen-ip> 'sh -s' < evidence/L5-11/scripts/probe_pen.sh > evidence/L5-11/device_tree.txt
ssh -i <keyfile> -p <port> root@<pen-ip> 'sh -s' < evidence/L5-11/scripts/probe_md5.sh > evidence/L5-11/device_installed.txt
ssh -i <keyfile> -p <port> root@<pen-ip> 'sh -s' < evidence/L5-11/scripts/probe_live.sh > evidence/L5-11/device_live.txt
ssh -i <keyfile> -p <port> root@<pen-ip> 'sh -s' < evidence/L5-11/scripts/probe_dbschema.sh > evidence/L5-11/device_dbschema.txt
ssh -i <keyfile> -p <port> root@<pen-ip> 'sh -s' < evidence/L5-11/scripts/probe_dbcounts.sh > evidence/L5-11/device_dbcounts.txt
ssh -i <keyfile> -p <port> root@<pen-ip> 'sh -s' < evidence/L5-11/scripts/probe_logs.sh > evidence/L5-11/device_logs_raw.txt
# device_logs_raw.txt 需把设备名前缀替换为 <device>（见 README §3）
# 4) 汇总
node evidence/L5-11/scripts/build_audit.js
node evidence/L5-11/scripts/build_stats.js
node evidence/L5-11/scripts/cross_app_usage.js
node evidence/L5-11/scripts/build_manifest.js
```

## 3. 脱敏

- 文档/证据不含本机绝对路径、不含 `<pen-ip>`、不含完整设备名/序列号；设备日志中的主机名前缀统一替换为 `<device>`，用户标识前缀替换为 `<redacted-user-prefix>`。
- `.so` 的 DT_RPATH 含构建机绝对路径，在 elf_report.json 中已替换为 `<build-path-redacted>`，原始串不入公开证据。
- libbusiness 内 3 条 `key=<40+字符>` 签名盐值串仅在本地脱敏为 `key=<redacted>`；不提供任何可用密钥或签名实现。
- 设备数据库只取 schema/pragma/行数，不取行内容；不采用户内容。

## 4. 局限

- 深度 II：未打开/切换小程序，未抓包，未反编译 QuickJS 字节码；服务命令与事件的语义由 atom 共现 + native 字符串/符号 + 既有运行日志佐证。
- 运行态摘录（device_live.txt / device_dbcounts.txt / device_logs.txt）为 2026-12-16 07:23 CST 前后的只读时点与既有日志（recorded），非受控实验。
- 已安装 `b/` 目录中两个 `.so` 为摊平改名后的 `lib*_parentcontrol_1708211392.so`，尺寸/md5 与 .amr cert 不同；成因沿用 L4-06 processArchLibs 推断，后缀生成式未证。