# L5-02 播放器 · 证据包（Tier 1，公开脱敏）

- 桶：L5-02 · rubric A · 快照 SNAP-2026-12-15
- 对象：预置 amr 包 `8001650599023931.amr`（appName=播放器，version=2.8.10，appid=8001650599023931）
- 原始 .amr 属 Tier 0（固件内容），不随本证据包分发；只登记 sha256 与派生统计。

## 来源与哈希

| 对象 | 值 |
|---|---|
| 快照内路径（rootfs_x） | `oem/secondary/etc/miniapp/resources/presetpkgs/8001650599023931.amr` |
| .amr 字节 / sha256 | 9,480,123 B / 60714955d70a648b404863243a19e69936a187bf321c59c27c6d08d6ee60c697 |
| 解包后 | 388 成员 / 11,477,086 B（解压后），与 ZIP 成员名逐字一致 |
| manifest.json | 51,267 B / sha256 fd70dcb4b2815ac5e6e0ac9f1cb2fd958a9bc801396e2da078e1c0d544e11853 |

笔上已安装树（运行证据来源，只读探针）：`/userdisk/secondary/miniapp/data/mini_app/pkg/8001650599023931/b`，
已安装版本为 **2.8.11**（快照包为 2.8.10）；cert 387 条同名条目中 5 条内容不同。二者 API 面（JS atom 差 1 条日志、.so 导出/JS 方法集合完全相同）一致。
详见 `installed_vs_snapshot.txt` 与 `device_probe.txt`。

## 方法（replay，除注明 recorded 外）

1. 在服务器上以只读方式读取 .amr 字节（`ssh -i <key> -p 50964 <user>@<server> "sudo python3 -"`，脚本走 stdin），本地保存到 `_work/8001650599023931.amr` 并解包到 `_work/x/`（work 目录被 .gitignore/不入库，最终删除）。
2. `python atom_table.py <extracted_dir> atom_tables.json` —— 纯标准库解析每个 `*.js.bin` 头部的 QuickJS atom 表（含 services 子目录）。
3. `python depgraph.py atom_tables.json depgraph.json` —— 以 `./X.js`/`../X.js` atom 解析为 `X.js.bin` 的相对 require 边。
4. `python elf_dump.py <libjsapi.so> <libbusiness.so> --json elf_report.json` —— 纯标准库 ELF64 解析（dynsym / DT_NEEDED / JS*Proxy 方法 / 导入）。**RPATH 与构建路径已在后处理中剔除**（`rpath_count` 记为 14 段）。
5. `python kw_matrix.py` —— 关键词→模块矩阵；`python resource_audit.py` —— .vue 源文件名、data-v scopeId、图片引用对账。
6. `python app_audit.py <extracted_dir> <amr>` —— manifest/cert 对账脚本。
7. `python build_evidence.py` —— 生成 ui_strings.json / so_strings_scan.txt / so_strings_filtered.txt / stats.json。
8. 设备只读探针（**recorded**，非 replay）：本地 sh 脚本经 stdin 送入 `ssh -i <key> -p 2222 root@<pen-ip> "sh -s"`；结果摘录入 `device_probe.txt`。
9. 已安装 2.8.11 对照（**recorded**）：`base64` 读笔上 6 个文件 → 本地解码比较，结论入 `installed_vs_snapshot.txt`。

脚本均为参数化相对路径（解包目录作为 argv），不固化本机路径。运行环境：Windows Python 3.14（标准库）。

## 文件清单与证据 ID

见 `manifest.json`（编号 = 桶内短别名 `L5-02#n`，并登记 `E-<sha256[:12]>`）。

## 关键限制与脱敏

- 未执行 JS 字节码（QuickJS 字节码未反编译）：JS 侧的调用链/字段语义均由 **atom 共现** 推断，标注【推断】。
- .so 内字符串给出端点与库名；未抓包、未反汇编 .text → 端点调用时机/参数 schema 未取证（【未知】）。
- 脱敏：不抄录 .so 中形态疑似密钥的 2 个 16 字符串（位于 `mediaIdKey=` 邻近的短常量；值不写入任何文件）；不抄录设备日志的主机名后缀与本机绝对路径；构建机绝对路径统一记为 `<build-path>`。
- 端口 2222 只读探针仅做 ls/cat/md5sum/grep/tail/base64，未写设备。
