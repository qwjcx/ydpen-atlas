# L3-03 · libyddal / libydhal 平台层 证据包

快照：SNAP-2026-12-15。对象：rootfs 中的 16 个 `libyddal_*.so`（`oem/YoudaoDictPen/output/libs/`）与 5 个 `libydhal_*.so`（`usr/lib/`），共 21 个 ELF64 AArch64 共享库（8,102,088 字节）。

## 来源与边界

- 静态基线：服务器 `rootfs_x`（`system_a` erofs 解包树），经 `tar` 只读取回 21 个 .so 到本地临时 `_work/`；21/21 的 sha256 与 `inventory.json` 记录一致（`elf_meta.json`）。
- 原始固件二进制不进入公开证据包（`in_repo: false`）；本目录只保留脚本、派生表与脱敏摘录。
- 反向依赖扫描：服务器 `python3` 遍历 `rootfs_x` 4035 个普通文件，解析 1063 个 ELF64 的 PT_DYNAMIC → DT_NEEDED，筛出引用 `libyddal*`/`libydhal*` 的 61 个 ELF（含 17 个被扫对象自身，44 个外部消费者）。未覆盖 `dlopen` 动态加载与 32 位/非 ELF 文件。

## 复现步骤（cwd = 本证据目录）

1. 从 `rootfs_x` 取回 21 个 .so 到 `_work/`（16 个来自 `oem/YoudaoDictPen/output/libs/`，5 个来自 `usr/lib/`）。
2. `python elf_audit.py` → `elf_meta.json`、`exports_all.tsv`、`imports_all.tsv`、`sym_edges.json`、`sym_edges.tsv`。
3. `python extract_strings.py` → `strings_counts.tsv`、`strings_topics.json`、`strings_*.txt`（构建路径已替换为 `<build-path-redacted>`）。
4. 在服务器运行 `python3 - < server_revdep_scan.py > revdeps_rootfs.tsv`。
5. `python summarize.py` → `lib_table.tsv`、`dep_graph.json`、`namespaces.tsv`。
6. `python api_inventory.py` → `api_classes.tsv`、`hal_exports.tsv`、`api_inventory.txt`。
7. `python chain_stats.py` → `chain_excerpt.txt`。
8. 额外取回 `libydubus_sender.so`、`libydubus_center.so`、`libubus.so` 到 `_work/` 后 `python probe_ydubus.py` → `ydubus_shim.txt`；完成后删除。
9. `python build_markers.py` → `build_markers.txt`。
10. `python build_manifest.py` → `manifest.json`。

## 工具链

- 本地：Python 3.14.6（Windows），仅标准库（struct/hashlib/json/csv/re）。
- 服务器扫描：Python 3.12.3。
- 所有脚本退出码 0；`_work/` 中的固件二进制在收尾时删除。

## 口径与限制

- `exports_named` = `.dynsym` 中 `st_shndx!=0` 的有名符号（FUNC+OBJECT+其他，含 WEAK）；`imports_named` = `st_shndx==0` 的有名未定义符号（含 WEAK）。
- C++ 名仅为轻量 Itanium 还原（命名空间/类/成员前缀），模板实参未完整展开；原始修饰名见 `exports_all.tsv`。
- `{S}` 分组来自 Itanium 替换（S_）压缩名，非独立命名空间，统计时不计入 API 类。
- 符号级边 `sym_edges.*` = 消费者未定义符号 ∩ 其他 20 库已定义符号；这是下界（经 dlopen/dlsym 的调用不计）。
- DT_NEEDED 为链接期直接依赖（共 468 条，其中 21 库内部边 128 条）；包含链接行带出的冗余依赖，不等同于实际符号使用。
- 仅静态解剖：未在设备上运行/调用任何 API，深度 II。
