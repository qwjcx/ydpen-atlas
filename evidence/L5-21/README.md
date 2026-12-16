# L5-21 数学同步学 · 证据包（Tier 1）

- 桶：L5-21 数学同步学（appid 8001730445555047，version 2.8.10，rubric A，owner w7）。
- 原料：rootfs_x 预设包 `oem/secondary/etc/miniapp/resources/presetpkgs/8001730445555047.amr`（ZIP；5,561,584 B；sha256 `29a67a23470eed89b2b01ac8e55883e42701b99468c14394e3cb5bbe169ab9e`；202 成员，ZIP 注释为空）。
- 解包仅在工作区外临时目录进行；本目录不保留 Tier 0 原始树/二进制（无 .amr、无 .so、无 .png、无 .js.bin）。

## 文件（别名 L5-21#n 与 E-id 见 manifest.json）

| # | 文件 | 说明 |
|---|---|---|
| 1 | app_audit.txt | manifest/cert/文件对账 |
| 2 | zip_audit.txt | ZIP 元数据 + L4-06 交叉校验（recorded） |
| 3 | atom_tables.json | 13 个 js.bin 的 QuickJS 原子表 |
| 4 | depgraph.json | 13 节点 / 29 条 require 边 |
| 5 | pages.json | 4 个页面的 path 与入口模块 |
| 6 | stats.json | 汇总口径 + 钩子分布 + vue 文件 + scope id |
| 7 | ui_strings.json | 宽字符 UI 文案（51/48） |
| 8 | img_audit.json | 图片引用账（180/180、5/5） |
| 9 | atom_urls.json | atom 内 URL / falcon 串 |
| 10 | kw_matrix.txt | 69 关键词 × 模块命中矩阵 |
| 11 | elf_report.json | 两个 .so 的 ELF64 元数据 / NEEDED / dynsym 全表 |
| 12 | jsapi_methods.json | JSMathBookProxy 方法表 + libbusiness 类方法表 |
| 13 | so_strings_filtered.txt | 脱敏精选 .rodata 字符串 |
| 14 | demangle_map.json | 244 个 _Z 符号 demangle 映射（recorded） |
| 15 | device_probe.txt | 笔上只读探针记录（recorded） |
| 16 | device_probe.sh | 只读探针脚本（ssh stdin） |
| 17 | analyze_app.py | 应用静态分析（stdlib） |
| 18 | elf_analyze.py | ELF 解析 + 方法表 + 脱敏 strings |
| 19 | kw_matrix.py | 关键词矩阵 |
| 20 | make_manifest.py | manifest 生成 |
| 21 | README.md | 本文件 |

## 重放

```
python3 analyze_app.py <解包目录> <输出目录>
python3 elf_analyze.py <解包目录>/libs/arm64-orange <输出目录>
python3 kw_matrix.py <输出目录>/atom_tables.json <输出目录>/kw_matrix.txt
python3 make_manifest.py
```

- analyze_app.py / elf_analyze.py / kw_matrix.py 只用 Python 标准库。
- elf_analyze.py 纯 Python 解析 ELF64；符号 demangle 优先用 PATH 中的 c++filt，否则复用同目录 demangle_map.json（recorded）。
- analyze_app.py 原子表解析：LEB128(version, count) 后逐条 (len<<1|wide) 读 UTF-8 / UTF-16LE；24+ 位纯 hex、20+ 位混合大小写数字 atom 掩码。

## 脱敏口径

- so 字符串只导出白名单类：URL、/math/sync/ 端点、参数名、错误串、JS API 名、模块名；构建机绝对路径与高熵/凭据候选整串剔除（仅计数）。
- 无设备 SN、无完整密钥/凭据值、无本机绝对路径、无内网 IP、无构建路径；设备 IP 以 `<pen-ip>` 记。
- `device_probe.txt` 为只读 ssh 输出记录（recorded）；无写操作。
