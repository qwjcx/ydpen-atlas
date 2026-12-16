# evidence/L5-29 — 英语写作（appid 8080212680903142）证据包

rubric A（应用/UI）· 快照 SNAP-2026-12-15 · Tier 1 公开脱敏 · 生成 2026-12-16（W7）

## 1. 原料与边界

- 主原料：服务器只读解包树里的**预设 amr 包** `rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080212680903142.amr`
  —— **4,856,735 B**，sha256 `27476935f40726c23cc4b66e880fbd850f7fcc362ae1184720075b18c55accff`（与 L4-06 amr_table.tsv 一致）。
- 该 amr 为 ZIP 容器：**158 成员 / 未压缩 5,791,447 B / 压缩 4,829,005 B** = 6 个 `*.js.bin`（530,801 B）+ 149 个 `*.png`（`images/` 141 + `assets/images/app_icon/` 7 + 根图标 1）+ `manifest.json` + 2 个 `libs/arm64-orange/*.so`（606,016 B）。
- 原始 amr、解包树（`raw/pkg`）与 .so 的原始可读串**属 Tier 0 固件原料，不随公开证据包发布**；保存在仓库外的私有 vault
  `vault_evidence_raw/L5-29/raw/`。本目录只保留派生输出（脚本经 `fetch_amr.sh` 可取回原料；输出只落 vault）。
- 设备只读探针（recorded，2026-12-16T02:00:45Z）：`/userdisk/secondary/miniapp/data/mini_app/pkg/8080212680903142/` 下有
  `a/`（158 文件 / 6,183,903 B，manifest version 2.8.10 / appName 英语写作 / otaVersion 4.8.6）与 `data/`（0 文件 / 12,288 B，两个 32-hex 空目录）。
  已安装 2 个 .so 被改名并以 `_233655534` 结尾且体积不同于预设包（`libbusiness_article_233655534.so` 706,768 B；`libjsapi_article_233655534.so` 230,264 B）；
  `miniapp` 进程 pid 260。探针只 ls/find/md5sum/sha256sum/stat/grep/pidof，**未写设备、未打开小程序、未抓包**。
- 静态方法：QuickJS 字节码 **atom 表**解析（不反编译对象区，不执行字节码）、ZIP 清单、`manifest.cert` 逐条 size+md5 复算、资源引用对账、
  ELF64 头/section/DT_NEEDED/dynsym/dynstr 与可读串（不反汇编）。

## 2. 复现步骤

```
# 1) 取回预设 amr 并解包到私有 raw/pkg（只读取服务器解包树；host 用环境变量给，留空则用占位符）
#    默认输出目录：<本目录>/../../../vault_evidence_raw/L5-29/raw（仓库外，Tier 0 不入库）
SERVER=<server-host> SSH_PORT=<port> SSH_KEY=<key-file> sh fetch_amr.sh

# 2) 解析 6 个 js.bin 的 QuickJS atom 表（3451 atom，宽字符 83）
python3 parse_atoms.py            # -> atom_tables.json

# 3) 两个 .so 的 ELF 解析 + 脱敏可读串 + 端点/字段（构建路径行剔除、凭据仅留长度）
python3 elf_scan.py               # -> elf_report.json, so_strings.txt, so_endpoints.json

# 4) 包审计 / 依赖图 / 页面 / 钩子 / native 桥 / UI 宽串 / 统计
python3 analyze_app.py            # -> app_audit.json, depgraph.json, pages.json, hooks.json,
                                  #    bridge.json, ui_strings.json, stats.json

# 5) manifest（E-<sha256[:12]>）
python3 make_manifest.py          # -> manifest.json

# 设备只读探针（可选重放；脚本只在设备上跑只读命令）：
#   ssh -i <key> -p <port> root@<pen-ip> "sh -s" < device_probe.sh
```

工具：Python 3 标准库（zipfile/json/re/struct/hashlib）。无第三方依赖，无编译/反编译。脚本内路径一律用 `__dirname` / 环境变量（`RAW`、`AMR`）。

## 3. 输出文件

| 别名 | 文件 | 模式 | 说明 |
|---|---|---|---|
| L5-29#1 | app_audit.json | replay | 包/ZIP/manifest/cert/成员/资源/atom 汇总（158 成员、156 cert 全匹配、149 PNG 全被引用） |
| L5-29#2 | depgraph.json | replay | require 图：6 节点 / 4 边 / 4 根 / 0 悬空 |
| L5-29#3 | pages.json | replay | 3 页面路由、入口模块、每页 hooks/vue 原子/内联源文件/scope id、17 主题列表、图标映射 |
| L5-29#4 | hooks.json | replay | 生命周期钩子与框架命令/Vue 钩子 → 模块矩阵 |
| L5-29#5 | bridge.json | replay | native JSAPI（article/Article）方法/信号 ↔ JS atom 调用点；getter、camera、nav、日志事件、业务类表 |
| L5-29#6 | ui_strings.json | replay | 6 模块宽字符 atom（83 条） |
| L5-29#7 | stats.json | replay | 关键计数（供卡片数字引用） |
| L5-29#8 | atom_tables.json | replay | 6 个 js.bin 的 QuickJS atom 表（3451 atom / 83 宽；无凭据 atom） |
| L5-29#9 | elf_report.json | replay | 两个 .so 的 ELF64 解析：头/section/DT_NEEDED/DT_SONAME/dynsym 导出导入全表/类族分组/JSAPI 表（RPATH 值剔除） |
| L5-29#10 | so_strings.txt | replay | 两个 .so 的脱敏可读串（仅业务相关；凭据/构建路径已剔除） |
| L5-29#11 | so_endpoints.json | replay | 端点主机/路径、参数键、字段名（`key=***`/`keyid=***`） |
| L5-29#12 | device_probe.txt | recorded | 设备只读探针原始输出（已省 host/user/key；无 SN） |
| L5-29#13 | README.md | replay | 本文件 |
| L5-29#14 | fetch_amr.sh | replay | 只读取回预设 amr 并解包到 vault raw（占位符 host/port/key） |
| L5-29#15 | parse_atoms.py | replay | QuickJS atom 表解析 |
| L5-29#16 | analyze_app.py | replay | 包审计/依赖图/页面/钩子/桥/UI 串/统计脚本 |
| L5-29#17 | elf_scan.py | replay | ELF 解析 + 字符串脱敏 + 端点抽取脚本 |
| L5-29#18 | device_probe.sh | recorded | 设备只读探针脚本（在设备端执行；命令仅读） |
| L5-29#19 | make_manifest.py | replay | 本 manifest 生成脚本（E-<sha256[:12]>） |

## 4. 脱敏

- `.so` 字符串：绝对构建路径行整行剔除；RPATH/RUNPATH 值不落盘；凭据样字面量仅记长度（libbusiness_article.so 3 个：1 个 `key=` 形式 31 字节 + 2 个高熵串 32/16 字节；libjsapi_article.so 1 个 16 字节高熵串），值不写入任何文件。
- `so_endpoints.json`：`key=***`、`keyid=***`，无完整 key 值。
- 设备探针只读元数据；不读用户内容；无完整设备 SN；`data/` 只记 0 文件与字节数。
- 所有证据文件与脚本不使用本机绝对路径、内网 IP、构建路径或 key 前缀；脚本用 `__dirname` / 环境变量。

## 5. 边界

- 深度 **II**：全部为离线静态派生 + 设备只读元数据探针；未打开应用、未切换页面、未抓包、未反编译对象区，故无受控运行证据。
- 未在本桶展开安装期 .so 改名/改写规则（`_233655534` 后缀、体积增大）；沿用 L4-06 / L5-18 的安装期口径，标【未知】。
