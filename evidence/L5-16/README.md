# evidence/L5-16 — 查词问答 (appid 8001684209830578, UniversalScan)

> Tier 1 公开脱敏证据包。原始 `.amr` 与已安装树二进制属 Tier 0（不入库）；本目录只放脚本、脱敏摘录与哈希。
> 卡片：[docs/L5-16-查词问答.md](../../docs/L5-16-查词问答.md)。E 编号 → 文件见 `manifest.json`（桶内别名 `L5-16#n`）。

## 1. 原料与快照口径

- 包：`oem/secondary/etc/miniapp/resources/presetpkgs/8001684209830578.amr`（快照 rootfs_x 解包树，SNAP-2026-12-15）。
- 大小 3,907,732 B；sha256 `c1b78bd77f9c0a41fce441520f24bbbfadcea095846438e4510bc8ae25d329f9`（与 `inventory.json` 一致）；md5 `d73a4f42d27af75bc4090c3faba48df1`。
- ZIP 成员 45，解压合计 4,418,342 B；manifest appName=查词问答、version=2.8.10、appid=8001684209830578。
- 设备侧只读观察（recorded）：`/userdisk/secondary/miniapp/data/mini_app/pkg/8001684209830578/b/`（安装槽 b）+ 空 `data/`；`/userdisk/jsapi_dump/8001684209830578__libjsapi_universal_scan_1244313591.so`。

## 2. 复现步骤（在仓库根目录之外准备临时解包目录即可）

脚本全部只读、只接受命令行传入路径，不硬编码本机路径。以 Python 3.12（stdlib only）为例：

```sh
# 0) 把 .amr 解到临时目录 X（ZIP 容器）
python -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" <amr> X
python evidence/L5-16/app_audit.py X > evidence/L5-16/app_audit.txt
python evidence/L5-16/atom_tables.py X evidence/L5-16/atom_tables.json
python evidence/L5-16/depgraph.py evidence/L5-16/atom_tables.json evidence/L5-16/depgraph.json
python evidence/L5-16/constants.py evidence/L5-16/atom_tables.json evidence/L5-16/constants.json
python evidence/L5-16/img_audit.py X evidence/L5-16/atom_tables.json evidence/L5-16/img_audit.json
python evidence/L5-16/stats_atoms.py evidence/L5-16/atom_tables.json evidence/L5-16/
# 1) ELF：amr 内 2 个 .so + 设备已安装 2 个 .so
python evidence/L5-16/elf_dump.py X/libs/arm64-orange/libjsapi_universal_scan.so X/libs/arm64-orange/libbusiness_universal_scan.so \
    <inst>/libjsapi_universal_scan_1244313591.so <inst>/libbusiness_universal_scan_1244313591.so --json evidence/L5-16/elf_report.json
python evidence/L5-16/so_strings_extract.py X/libs/arm64-orange/libjsapi_universal_scan.so X/libs/arm64-orange/libbusiness_universal_scan.so
python evidence/L5-16/compare_installed_libs.py evidence/L5-16/elf_report.json <amr_so_dir> <inst_so_dir>
# 2) 汇总
python evidence/L5-16/measure.py <amr> X evidence/L5-16/atom_tables.json evidence/L5-16/depgraph.json evidence/L5-16/elf_report.json evidence/L5-16/stats.json
python evidence/L5-16/make_manifest.py evidence/L5-16
```

- 设备侧探针 `device_probe.sh` 通过 `ssh <pen> 'sh -s' < device_probe.sh` 只读执行（输出存 `device_probe.txt`，mode=recorded）。
- `snapshot_probe.txt` 为服务器解包树只读观测记录（`ls`/`sha256sum`/`local_packages.json` 摘录，mode=recorded）。

## 3. 脚本与产物清单

| 脚本 | 产物 | 作用 |
|---|---|---|
| app_audit.py | app_audit.txt | manifest 字段、cert 43 条逐条 size+md5 重算、成员分组与逐文件 md5 |
| atom_tables.py | atom_tables.json | 12 个 js.bin 的 QuickJS 字节码 atom 表（L5-16#1） |
| depgraph.py | depgraph.json | require 边重建：12 节点 / 22 边 / 18 未解析串 |
| constants.py | constants.json | Constant 模块 87 对 (appid, name) |
| img_audit.py | img_audit.json | images/ 29 个图片文件与 JS 字面引用对账 |
| stats_atoms.py | hooks_matrix.txt / vue_stats.txt / native_methods_matrix.txt / events_matrix.txt | 钩子、SFC、scopeId、原生方法→模块矩阵 |
| elf_dump.py | elf_report.json | 4 个 ELF 的 section/dynsym/NEEDED/JS 类方法全表（RPATH 只记条数，不抄值） |
| so_strings_extract.py | so_strings_evidence.txt | .rodata 字符串分类摘录（已脱敏） |
| compare_installed_libs.py | device_libs_compare.txt | amr .so vs 笔上 .so 的节级/符号级对比 |
| measure.py | stats.json | 计数与哈希汇总 |
| make_manifest.py | manifest.json | 计算 sha256 → E-<sha256[:12]> 与桶内别名 |

## 4. 脱敏（本包做了什么）

- `so_strings_evidence.txt` 里，`.rodata` 中出现的**构建机 RPATH 与源文件绝对路径**统一替换为 `<build-path-redacted>`（不抄原值）。
- `.so` 中 3 条**凭据形态**字符串（长度 13 / 13 / 21，均为 ULDS 四类字符混合）只登记：偏移、长度、字符类、加盐指纹 `sha256('ydpen-atlas-L5-16' + 值)[:12]`，**不抄值**。
- 文档与证据不含完整设备 SN、不含用户内容、不含私钥/证书文件、不含内网 IP；URL 内无设备 SN 字面量。
- 设备侧记录只含 `/userdisk/...`、`/oem/...` 级路径与哈希，不含本机路径。
- `elf_report.json` 的 dynsym 只含符号名；SONAME/NEEDED 为库名；RPATH 仅记 `rpath_or_runpath_entries=1`。

## 5. 限制（为何深度为 II）

- 未运行小程序：无页面切换时序、无日志/抓包、无 native 调用记录；"`queryScanTypeResult` 何时被调" 一类问题只有 atom 共现级推断。
- QuickJS 字节码未反编译（无同版本反编译器）；JS 调用方向/参数语义为 atom 共现+命名推断。
- `atom_tables.json` 之外的字节码常量（数字、布尔、立即数）未解析。
- 设备侧只读；未安装、未启动、未改动设备状态。

## 6. 副作用

- 无：全部只读（本地解包到临时目录；ssh 只做 ls/md5sum/sha256sum/head/grep/ps）。
