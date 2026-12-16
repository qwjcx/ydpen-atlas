# L5-04 小语种翻译 · 证据包（Tier 1）

appid `8001657101235091`，appName「小语种翻译」v2.8.10，快照 `SNAP-2026-12-15`。
对应卡片：[docs/L5-04-小语种翻译.md](../../docs/L5-04-小语种翻译.md)。

## 原料
- 包：`rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001657101235091.amr`（2,588,213 B，sha256 `44978c783850f019ab57659e99452ddbc805ee8c575b638d08ec18773d0011d2`），即标准 ZIP（147 成员）。
- 原料未入库：分析时下载解包到 `_work/app/`，分析完成后已删除（Tier 0 私有原料，不入公开证据包）。
- 设备只读探针：`device_probe.txt`（recorded）+ `probe_pen*.sh`（命令）。

## 复现步骤
1. `.amr` 取回后改名/解压（Windows `tar -xf app.amr -C _work/app`，或 Python zipfile）：得到 `_work/app/{manifest.json,*.js.bin,images/,assets/,libs/arm64-orange/}`。
2. Python（标准库）：
   - `python atom_table.py _work/app atom_tables.json`
   - `python depgraph.py atom_tables.json depgraph.json`
   - `python elf_dump.py _work/app/libs/arm64-orange/libbusiness_translator.so _work/app/libs/arm64-orange/libjsapi_translator.so --json elf_report.json`
   - `python app_audit.py _work/app`
3. Node：`node js_report.js`（ui_strings.json / img_audit.json / vue_scope.json）、`node atoms_analyze.js`（kw_matrix.json）、`node api_usage.js`、`node jsapi_methods.js`、`node stats.js`、`node compare_inst.js`、`node compare_tail.js`、`node scan_strings.js`、`node scan_kw.js`、`node scan_cjk_sql.js`、`node business_strings.js`、`node endpoint_ctx.js`、`node sql_schema.js`、`node cred_scan.js`。
4. 脚本均以当前目录（evidence/L5-04）为工作目录、使用相对路径；`extract_scan.js` 另依赖 `../L4-06/amr_scan.json`。
5. 已安装 .so 对比（`inst_elf.json`）：设备侧 /userdisk/jsapi_dump 与 a/libs 的同名库为 `*_1100381711.so`，经 ssh cat 取回到 `_work/inst/` 后 `elf_dump.py` 解析；该目录亦已删除，仅留解析结果。

## 脱敏
- 构建期绝对路径（RPATH 等）已替换为 `<build-path-redacted>`；
- 设备 IP 以 `<pen-ip>` 指代；本机路径不出现在脚本文本（相对路径）；
- 未抄录用户数据内容（translator_history.json 只记结构）；未发现硬编码凭据。

## 文件索引
权威清单与 E 编号见 `manifest.json`。