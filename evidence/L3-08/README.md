# L3-08 检索文本 · 证据包说明（Tier 1）

- 桶：L3-08「检索文本」，rubric B（库/API），depth II，snapshot **SNAP-2026-12-15**。
- 对象：system_a.img（erofs）解包树 rootfs_x 中与检索/词典/文本规范化/正则/拼音输入相关的库与数据文件。
- 原始物来源（均为 rootfs_x 相对路径）：
  - `oem/YoudaoDictPen/output/libs/libfuzzy_search.so`（130,032 B）
  - `oem/YoudaoDictPen/output/libs/libyddal_base_dict.so`（71,576 B）
  - `oem/YoudaoDictPen/output/libs/libopencc.so`（219,056 B）
  - `oem/YoudaoDictPen/output/libs/libpcre32.so.0.0.12`（165,816 B；`libpcre32.so.0` 与其同 sha256）
  - `oem/YoudaoDictPen/output/libs/libpcre32.so`（104,360 B，独立构建）
  - 数据：`etc/miniapp/resources/ime_res/lib64/dict_pinyin.dat`（1,071,858 B）、`etc/miniapp/resources/ime_res/lib/dict_pinyin.dat`（180,914 B）、`etc/miniapp/resources/icu/icudt56l.dat`（22,197,648 B）
- 二进制不入公开仓库：分析时从服务器解包树只读拉取到本机临时目录，仅保存脱敏文本产物与脚本。

## 1. 工具链与采集条件

- 本机：Windows + Python 3.14.6 + capstone 5.0.7（仅 `disasm_key.py` 需要，其余为纯标准库）。
- 服务器：解包树 rootfs_x，python3.12，只读 stdin 脚本（`ssh … python3 - < scripts/...py`）；脚本用环境变量 `ROOTFS` 指向解包树根（缺省 `rootfs_x`）。
- 设备只读探针（recorded，不是 SNAP 静态基线）：仅 `ls/stat/od/cat` 读取目录名、大小与 ≤120 B 文件头；未写设备、未执行目标库函数。
- `replay=true`：脚本 + 已保存输出可重放；其中 `out/*.callgraph.tsv`/`out/disasm_key.txt` 可用拉取的二进制重算；`live_*.txt` 为设备当时状态快照，只能 recorded 复核。

## 2. 复现步骤

```text
# 1) 从服务器只读拉取 5 个 ELF 到本机临时目录（scp），文件名与根路径一致
# 2) ELF 元数据 + dynsym + 调用图（每库 3 个产物 + summary.json）
python analyze_elf.py <libdir> out
# 3) 脱敏字符串（.rodata/.data.rel.ro/.comment/.data）
python extract_strings.py <libdir>/libfuzzy_search.so out/libfuzzy_search.so.strings.tsv   # 其余 4 库同理
# 4) 定点反汇编与字符串交叉引用（capstone）
python disasm_key.py <libdir> out/disasm_key.txt
# 5) 关键 API 符号表
python extract_api.py out
# 6) 服务器只读扫描（workdir 下设 ROOTFS=<rootfs_x 路径>）
python3 needed_all_server.py    > out/revdep_needed_all.txt   # 遍历 4035 文件/1063 ELF 的 DT_NEEDED + 未定义导入
python3 data_probe_server.py    > out/data_probe.txt         # 数据文件 sha256 与头 96 B
python3 pinyin_header_probe.py  > out/pinyin_header_probe.txt
python3 pinyin_layout_probe.py  > out/pinyin_layout_probe.txt
python3 dict_path_strings_server.py  > out/dict_path_strings.txt
python3 dict_path_strings2_server.py > out/dict_path_strings2.txt
# 7) 反向依赖汇总与交叉校验
python summarize_revdep.py out/revdep_needed_all.txt out/revdep_summary.tsv
python verify.py <libdir> <inventory.json 路径> out
# 8) 重新生成 manifest（内容寻址 E-<sha256[:12]>）
python build_manifest.py
```

## 3. 产物索引（文件名 → 内容）

| 文件 | 内容 |
|---|---|
| `analyze_elf.py` | 纯标准库 ELF 解析：节表/动态段/版本需求/dynsym/AArch64 BL+B 调用图 |
| `extract_strings.py` | 字符串抽取并脱敏（构建路径、16 位十六进制常量、主机路径、IP、SN 形串） |
| `disasm_key.py` | capstone 定点反汇编：`fuzzy_search_version`、XOR 解码、`readHeader`、OpenCC C API 入口、`pcre32_version` 等 + rodata 交叉引用 |
| `extract_api.py` | 从 dynsym 抽关键类/函数为 `out/api_symbols.tsv` |
| `summarize_revdep.py` | 把全树扫描输出汇总为 `out/revdep_summary.tsv` |
| `verify.py` | 5 个拉取文件 sha256/大小对 inventory 复核、消费者计数、numbers.json 相交键对照 |
| `out/<lib>.meta.json` | ELF 头/节表/NEEDED/SONAME/FLAGS_1/BIND_NOW/版本需求（RPATH 若存在则脱敏） |
| `out/<lib>.dynsym.tsv` | 全量有名 dynsym（idx/bind/type/vis/shndx/value/size/name） |
| `out/<lib>.callgraph.tsv` | 定义的函数符号内 BL/B 目标解析（含 PLT 映射到导入名） |
| `out/<lib>.strings.tsv` | 脱敏后的 .rodata 等可打印字符串（offset/VA/字符串） |
| `out/api_symbols.tsv` + `out/api_symbols_counts.json` | 5 库关键导出符号筛选表（178 行）与计数 |
| `out/disasm_key.txt` | 定点反汇编与 rodata 交叉引用（不含被脱敏的常量原文） |
| `out/revdep_needed_all.txt` / `out/revdep_summary.tsv` | 全树 4035 文件/1063 ELF 的 DT_NEEDED 与未定义导入扫描结果/汇总 |
| `out/data_probe.txt` | `dict_pinyin.dat`×2、`icudt56l.dat`、NMT tokenizer/jieba 字典的 sha256 与头 96 B |
| `out/pinyin_header_probe.txt` / `out/pinyin_layout_probe.txt` | 拼音词典头 128 B hexdump 与 8 字节记录假设检验 |
| `out/dict_path_strings.txt` / `out/dict_path_strings2.txt` | 业务层对词典/OpenCC/路径的字符串引用 |
| `out/live_dirs_probe*.txt` / `out/live_dict_header_probe*.txt` | 设备只读探测（目录名/大小/4 个 .dat 文件头） |
| `out/ime_strings_probe.txt` + `scripts/ime_strings_probe.py` | libfalcon 副本内 `dict_pinyin`/`ime_res`/`user_dict`/`icudt56l`/`fuzzy_search`/`opencc`/`pcre32` 字符串定位（仅命中 IME 两项） |
| `out/verify.json` | 哈希复核、消费者计数、numbers.json 相交键 |

## 4. 脱敏与限制

- 脱敏：3 处 `.cpp`/`darts.h` 构建路径替换为 `<build-path-redacted>`；`libyddal_base_dict.so` rodata 的 16 位十六进制常量替换为 `<redacted-16hex-token>`；主机路径替换为 `<host-path-redacted>`；未出现完整 SN、密钥、IP。
- 深度为 II：未在设备上加载/调用 `libfuzzy_search.so`、`libyddal_base_dict.so`、`libopencc.so`、`libpcre32.so` 的任何函数；运行期行为（排序稳定性、缓存文件读写、patch 合并）未实测。
- 词典数据在 `/userdisk/uresource/localdict`（system_a 快照之外）；仅用只读探针抽样 4 个文件头，未取全量字典、未解析完整记录格式。
- `libopencc.so` 内无版本字符串；OpenCC 实际版本与启用的 `s2t/t2s` 配置未知（配置目录 `/openccconfig` 在快照和设备探针中均未出现）。
- 设备只读探针日期为 2026-12-16（与快照同日窗口），仅作位置/文件头佐证，不改变静态基线口径。
