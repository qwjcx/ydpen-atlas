# L5-22 新课标学习 — 证据包（Tier 1）

- 桶：L5-22 ｜ rubric A ｜ snapshot SNAP-2026-12-15 ｜ owner w7
- appid：8001732611320145 ｜ appName：新课标学习 ｜ 预设包版本：2.8.10
- 原料：rootfs_x 预设 `.amr`：`oem/secondary/etc/miniapp/resources/presetpkgs/8001732611320145.amr`
  - 11,758,561 B ｜ sha256 `de6a34e6556e4190882920644ac9e5d0cfb0494185e99ef53931b77acf41988a`
  - 与 `evidence/L4-06/amr_table.tsv`、`evidence/L4-06/amr_scan.json` 该 appid 条目一致。
- 原始二进制（.amr / 解包树 / .so）**不在本目录**；本目录只保留脚本、脱敏摘录与输出哈希。

## 文件与别名（E 编号见 manifest.json）

| 文件 | 说明 |
|---|---|
| `zip_inspect.py` / `zip_audit.txt` | ZIP 容器结构审计（成员 839、0 重复、全 deflate、日期 2026-04-22、无 zip64、无回退路径） |
| `analyze_app.py` | 静态解剖主脚本：manifest/cert 对账、QuickJS atom 表、依赖图、pages、UI 串、资源、关键词矩阵、钩子统计 |
| `app_audit.txt` | manifest 字段、cert 构成、目录/扩展名计数、两 .so hash |
| `stats.json` | 汇总数字（115 js.bin / 27,736 atom / 566 宽 atom / 768 边 / 32 页 等） |
| `atom_tables.json` | 115 个 js.bin 的 atom 表（24+ hex 与 20+ 混合字母数字已掩码为前 2 字符 + `****`） |
| `depgraph.json` | require 依赖图：115 节点 / 768 去重边 / 0 悬空；入度、出度、根 |
| `pages.json` | app.js.bin 的 32 项 pages 表与入口 js.bin 映射 |
| `ui_strings.json` | 宽 atom（UTF-16）UI 串：566 条 / 382 去重，按模块 |
| `img_audit.json` | images/assets 静态引用审计（663/696 被引、33 未引、0 缺文件） |
| `kw_matrix.txt` | 关键词 ↔ 模块命中矩阵 |
| `hooks.py` / `hook_matrix.json` | 生命周期钩子矩阵：模块级计数 + 32 个页面入口逐页钩子 |
| `elf_scan.py` / `elf_report.json` | 两个 .so 的 ELF64 头、NEEDED/SONAME、导出/导入符号（RPATH/RUNPATH 值不导出） |
| `so_strings.py` / `so_strings.txt` / `so_endpoints.json` | .so 可读串（构建路径行剔除）、端点/路径、keyid 名（值不导出） |
| `device_probe.sh` / `device_probe.txt` | 笔上只读探针脚本与摘录（安装态 manifest md5 与预设一致；libs 改名；data 目录结构/计数） |
| `make_manifest.py` / `manifest.json` | 本证据索引（E-<sha256[:12]>） |

## 复现（replay）

工具：CPython 3.12（纯标准库：zipfile/hashlib/struct/json/re），无第三方依赖。所有脚本用 `os.path.dirname(os.path.abspath(__file__))` 作为输出目录，包目录通过 argv 传入。

```sh
# 0) 准备一个仓库之外的工作目录，拉取 .amr 并解包
#    python zipfile 解包，或用 unzip -d <work>/unpacked
python zip_inspect.py <work>/8001732611320145.amr
python analyze_app.py <work>/unpacked
python elf_scan.py <work>/unpacked
python so_strings.py <work>/unpacked
python hooks.py
python make_manifest.py

# 设备只读探针（ssh stdin 脚本；<pen-ip> 为笔的地址；端口 2222）
ssh -p 2222 root@<pen-ip> 'sh -s' < device_probe.sh
```

输出哈希写在 `manifest.json` 每个条目的 `sha256`，可用 `python ../../tools/check_gate.py --hash` 复核。

## 脱敏

- 文档与脚本不含本机绝对路径（无盘符路径）、不含内网 IP、不含序列号、不含密钥/凭据值。
- atom 表：24+ hex、20+ 混合字母数字串掩码为前 2 字符 + `****`。
- .so：不导出 RPATH/RUNPATH 值；`so_strings.txt` 剔除含构建路径的行；`keyid=` 值掩码。
- 设备探针只读；数据目录只记目录名/文件计数，不导出 `<book-key>` 哈希目录与内容。
