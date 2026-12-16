# L6-01 · NMT-LLM — 证据包说明（Tier 1 公开脱敏摘录）

对象：`rootfs_x/oem/YoudaoDictPen/output/nmt/llmModel/`（3 个文件：model.cfg / model.npz / tokenizer.txt），以及其调用方/引擎库的静态字符串证据。快照：SNAP-2026-12-15。

## 1. 方法与来源

- 服务器解包树只读：`sha256sum`、`stat`、`readelf -d`、`strings`，以及 Python 3 标准库（`zipfile`、`struct`、`array`）解析 ZIP/NPY 头与样本值。运行时不需要 numpy。
- 笔上只读：`<pen-ip>` 上 `/oem/YoudaoDictPen/output/nmt/llmModel` 三文件的 `ls`、`cat`、`sha256sum`、`/proc/222/maps` grep、`find /userdata -maxdepth 7`。
- 基线交叉：`inventory.json`（4035 文件）与 `numbers.json` 的 `l3_04_engine_data_dir_files.nmt = 27`。
- 未拷贝模型权重、未加密/解密任何文件、未执行推理。输出中只有哈希、容器/张量头、计数、极小的数值样本与有限的词表行样本。

## 2. 脚本与复算

Python 脚本接受 rootfs 路径参数（或环境变量 `ROOTFS_X`），默认 `rootfs_x`：

```
python3 probe_llm_model.py "$ROOTFS_X"        # 3 文件 sha256、cfg、tokenizer 头部、NPZ 628 项头（并在 /tmp/l6_01_probe.json 落一份 JSON）
python3 probe_tokenizer_quant.py "$ROOTFS_X"  # tokenizer 分块结构、量化张量样本、layer 编号、ZIP CRC 校验
python3 probe_npz_headers_cats.py "$ROOTFS_X" # ZIP/NPY 头原文、u16/u32/i32 定标样本、按类别聚合字节与指数范围
python3 probe_npy_uniformity.py "$ROOTFS_X"   # 628 个成员的 NPY 魔数/version/header_len 全量复核
```

本目录的 `03_probe_result.json` 是 `probe_llm_model.py` 的 `/tmp/l6_01_probe.json` 全文；`04_*`/`05_*` 是另两个脚本的 stdout。
`probe_pen_userdata.sh`、`probe_pen_llmmodel.sh`、`probe_pen_hashnpz.sh` 通过 stdin 交给 `<pen-ip>` 的 `sh -s` 执行（只读）。
`07_pen_probe.txt` 是这三段只读探测的摘录。

## 3. 文件说明

| 文件 | 内容 |
|---|---|
| `01_inventory.json` | 目录 3 文件大小/sha256、inventory.json 与笔上哈希交叉、nmt 目录 27 文件分布、3 个相关库哈希 |
| `02_model_cfg.txt` | model.cfg 逐字全文（64 B）、键值表、缺失字段说明 |
| `03_probe_result.json` | NPZ 628 项全量解析（name/shape/dtype/elems/nbytes/zip 大小/crc/header 偏移）与汇总 |
| `03_npz_entries.tsv` | 628 项的 TSV 展开（idx/name/shape/dtype/elems/payload_bytes/zip_uncompressed/crc32） |
| `04_tokenizer_structure.json` | tokenizer.txt 行数、4 行头、108,968 词表块与 107,758 合并块的分块统计、边界行、重复计数 |
| `05_npz_container_and_quant.json` | ZIP 头 hex、NPY v1.0 头原文样本、u16/i32 定标样本、按张量类别聚合（数组数/字节/元素/指数范围） |
| `06_callchain_strings.txt` | base_nmt / qwen2translate / mini-llm 的大小 sha、NEEDED、路径与 prompt 字符串摘录 |
| `07_pen_probe.txt` | 笔上 /userdata 搜索（0 命中）、/oem/.../llmModel 三文件与哈希、/proc/222 映射 |
| `08_npy_header_uniformity.txt` | 628/628 成员为 NPY v1.0、header_len=118 的全量复核输出 |
| `probe_*.py` `probe_*.sh` | 上文复算脚本 |

## 4. 脱敏说明

- 不含模型权重本体、原始固件、完整词表或完整合并表；词表只摘首尾各 5 行与 3 个特殊 token。
- 构建机绝对路径已从字符串摘录中过滤；不记录主机地址、密钥路径或任何凭据。
- 重放命令中的主机/端口/密钥路径以占位符表示：`<rootfs_x>`、`<pen-ip>`、`<key>`、`<port>`。

## 5. 深度边界

本包证据全部为 `recorded` 只读静态观察：没有加载/执行 libmini-llm 或 libqwen2translate 的任何函数，没有推理输入输出样例。量化语义（整数×2^exp、4-bit 解包顺序）由命名、dtype、计数与样本推得，未经反汇编或运行时验证。