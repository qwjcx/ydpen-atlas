# L3-09 /usr/lib 全清点 · 证据包说明

## 1. 目的与范围

本桶对快照 SNAP-2026-12-15 的 `usr/lib/` 做全量清点：inventory 中共 **2417 条目**（2040 文件 + 377 符号链接）。产出文件/链接/字节/权限/哈希全表、531 个 ELF 的元数据、Top 30、`lib*.so*` 版本族与前缀分组、SHA-256/同名去重、直系库的 DT_NEEDED 反向依赖，以及 5 个候选专桶线索。

范围口径：
- `usr/lib/`：`inventory.json` 中路径以 `usr/lib/` 开头的条目；不含 `usr/libexec/`。
- "直系"（direct）：路径深度为 `usr/lib/<name>`（仅 2 个斜杠）。
- inventory 不收目录与指向目录的软链；服务器 rootfs_x 另有 `usr/lib/terminfo`（目录软链），故服务器探针为 2418 条目（与 C-024 一致），本卡统计一律以 inventory 的 2417 条目为准。
- 不计 `usr/lib/` 之外的路径；跨目录同 SHA 对照使用全量 inventory 文件条目。

## 2. 输入与生成链

| 步 | 输入 | 脚本 | 输出 |
|---|---|---|---|
| 1 | rootfs_x 的 usr/lib | `scripts/probe_server_usrlib.py`（服务器只读，sudo python3，无写盘） | `raw_usr_lib_probe.tsv`（2418 行） |
| 2 | rootfs_x 的 usr/lib 之外 | `scripts/probe_server_revdeps.py`（只读，局部读取 ELF 动态段） | `raw_revdeps_probe.tsv`（492 个 ELF） |
| 3 | 5 个候选库 | `scripts/probe_server_candidate_exports.py`（只读） | `candidate_exports.tsv`（2075 行导出符号） |
| 3b | 7 个候选库 | `scripts/probe_server_candidate_strings.py`（只读，关键词筛选、去路径） | `candidate_strings.tsv`（280 行字符串样本） |
| 4 | `inventory.json` + 步 1/2/3b | `scripts/analyze_usr_lib.py`（本地） | 本目录下其余 TSV/JSON |
| 5 | 本目录全部文件 | `scripts/make_manifest.py` | `manifest.json` |

探针只把 `usr/lib/...` 相对路径、文件名、SONAME、NEEDED 名称、符号名写出；不写 RPATH/RUNPATH 值、不写构建路径、不写设备序列号或密钥。

## 3. 复算命令

本地（cwd = 仓库根，Python 3.14.6）：

```
python -X utf8 evidence/L3-09/scripts/analyze_usr_lib.py
python -X utf8 evidence/L3-09/scripts/make_manifest.py
```

服务器探针（Python 3.12.3；rootfs 根以参数传入，脚本不含主机路径）：

```
sudo -n python3 - <rootfs_x> < evidence/L3-09/scripts/probe_server_usrlib.py > raw_usr_lib_probe.tsv
sudo -n python3 - <rootfs_x> < evidence/L3-09/scripts/probe_server_revdeps.py > raw_revdeps_probe.tsv
sudo -n python3 - <rootfs_x> < evidence/L3-09/scripts/probe_server_candidate_exports.py > candidate_exports.tsv
```

预期：步 1 打印 `entries=2418`；步 2 打印 `elf_outside_usrlib=492`；步 3 五个库导出数分别为 241 / 31 / 35 / 393 / 1375；步 4 打印 `entries 2417 files 2040 links 377`、`families 253 prefix6 150`、`direct 616 direct_elf 241 elf_all 531`、`outside_elf 492`。所有输出为 LF、UTF-8 无 BOM。

## 4. 口径定义

- **ELF**：文件头 4 字节为 `\x7fELF` 且可解析；本桶 531 个全部是 64 位小端、`e_machine=183`（AArch64）、`e_type=0x3`（ET_DYN）。
- **非 ELF 分类**：`script`（`#!` 开头）、`text`（前 512 字节 ≥90% 可打印 ASCII）、`data`（其余）、`empty`（0 字节，本桶 0 个）。启发式，仅用于粗分。
- **字节**：只对普通文件求和 `st_size`（inventory `s`）；链接的 `s` 是目标字符串长度（合计 7672 B），不计入内容字节。
- **.so 版本族**：直系名匹配 `^(lib.+\.so)(?:\.(\d+(?:\.\d+)*))?$`，去掉版本后缀后的 `lib*.so` 为族名。`libstdc++.so.6.0.29-gdb.py` 与 `ld-linux-aarch64.so.1` 不入族。
- **前缀分组**：`lib*.so*` 文件名（含链接）前 6 个字符，例如 `libgst`、`libope`；粒度为展示口径，不替代版本族。
- **dynsym 计数**：`.dynsym` 表项总数、有名项（`st_name!=0`）、已定义且绑定为 GLOBAL/WEAK/UNIQUE 的有名项（本卡称"导出"）、未定义有名项（导入）。版本符号（`.gnu.version_r` 的 verneed 条数、`.gnu.version_d` 的 verdef 条数）单列。
- **反向依赖**：对 rootfs_x 中 `usr/lib/` 之外 492 个 ELF 读取 `.dynamic` 的 `DT_NEEDED` 名称，按名称匹配直系库 SONAME；不是运行态映射，也不含 dlopen。
- **重复 SHA**：`usr/lib/` 内不同路径文件哈希相同；可能为硬链接或复制件，inventory 不提供硬链接语义，无法区分。

## 5. 校验与限制

- inventory 的 2417 条目与服务器 rootfs_x 逐条比对：类型 0 不符、大小 0 不符、SHA-256 0 不符（2040/2040 重算一致）、链接目标 0 不符、权限（2040 文件）0 不符。详见 `crosscheck.json`。
- 服务器探针多出的 `usr/lib/terminfo` 为目录软链，inventory 按 C-024 不收。
- 权限仅代表 rootfs_x 解包树；按 C-018，SUID/SGID 在解包/清单口径可能丢失，本桶探针 SUID=0、SGID=0 **不能**推断 system_a.img 中也为 0。
- 动态依赖只覆盖 rootfs_x 中常规 ELF 的 DT_NEEDED；静态链接、dlopen/dlsym、脚本调用（perl/sh/python）与内核模块依赖不在内。
- 本桶不做逐库导出符号全表（仅 5 个候选库提供 2075 行导出全表）；其余库在 `elf_all.tsv` 给出计数。每个专桶仍须按 rubric B 补该库符号表与调用链。

## 6. 脱敏

- 文档与证据只保留仓库相对路径与 `usr/lib/...` 路径；无主机绝对路径、无服务器绝对路径、无设备 IP、无完整 SN、无密钥、无 RPATH/RUNPATH 原值、无构建路径。
- 原始未脱敏采集件不在本目录；探针原始输出只写入本目录登记的 TSV。
