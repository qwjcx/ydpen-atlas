---
id: L6-01
layer: L6
title: NMT-LLM
rubric: D
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 模型与数据 · oem/YoudaoDictPen/output/nmt/llmModel 三件套（model.cfg/model.npz/tokenizer.txt）的静态解剖与调用链
owner: w5
reviewer: ""
evidence: evidence/L6-01/manifest.json
unknowns:
  - "深度为 II：未调用 libmini-llm / libqwen2translate 任何 API，未执行推理，无真实文本输入输出样例"
  - "量化数值语义（u16/i32 定点×2^exp、4-bit 解包顺序、qzeros 零点公式）仅由命名、dtype、计数与样本推断，未经反汇编或运行时验证"
  - "model.cfg 无层数/隐藏维/头数/每头维/版本字段；架构维数由张量形状反推，head 数与 head_dim 未确证"
  - "tokenizer.txt 为私有扁平文本格式；4 行头各字段语义（430 3 / 3 3 0 / 特殊 id 行）未确证，具体由哪个 Tokenizer 子类加载未反汇编验证"
  - "模型基础来源/版本/训练与量化工具链未见任何元数据；仅由 Qwen2Translate、<|im_start|>/<|im_end|>、头部原 Qwen2 特殊 id 推为 Qwen2 系"
  - "未做文本→token 或 logits 数值复算；词表 id 与嵌入行 108,968 的对齐、151645/151643 两个越界特殊 id 的实际用途未知"
  - "model.cfg 的 num-threads=8 是否被 libmini-llm 实际读取并设置线程池未运行验证"
  - "libqwen2translate/libyddal_base_nmt 中 model.dat、version/patch 字符串与 llmModel 的关系未确证（llmModel 内无 model.dat/版本文件）"
updated_at: 2026-12-15
---

# L6-01 · NMT-LLM（rubric D 模型/数据）

> 对象：`oem/YoudaoDictPen/output/nmt/llmModel/` 三件套（`model.cfg` 64 B、`model.npz` 273,048,446 B、`tokenizer.txt` 2,029,087 B，合计 275,077,597 B）。数据源：服务器 `rootfs_x` 解包树只读 + 笔上 `/oem/.../llmModel` 只读哈希交叉 + `inventory.json`。证据入口 `evidence/L6-01/manifest.json`。【确证】（E-4f06a8d3e07c、E-870b6cd45ac8、E-af5e5720f746）
> 深度说明：本卡为 **II（静态解剖）**。未加载库执行推理，无运行时输入输出样例；rubric D 的「输入输出样例」在本卡只给结构样本（词表边界、张量头与数值首项），真实 prompt→译文样例标【未知】。按 SPEC §2.1 不取 III。【确证】

## 0. 一页结论

1. **三件套与哈希**：`nmt/llmModel/` 实测仅 3 个文件；`model.cfg` 64 B、`model.npz` 273,048,446 B、`tokenizer.txt` 2,029,087 B。三者的 sha256 与 `inventory.json` 记录一致；笔上 `/oem/YoudaoDictPen/output/nmt/llmModel/` 同三文件逐一 sha256 一致（model.npz 亦在笔上实算）。笔上 `/userdata` 深度 7 搜索 `llmModel`/`model.npz`/`tokenizer.txt` 0 命中；服务器 data 目录只有 `rootfs_x`，无第二份模型树。【确证】（E-4f06a8d3e07c、E-870b6cd45ac8）
2. **容器**：`model.npz` 是 **ZIP（stored，compress_type=0）**，含 **628 个 `.npy`**；每个 NPY 为 v1.0（魔数 `93 4e 55 4d 50 59 01 00`，`header_len=118`，总前导 128 B，`fortran_order=False`）。ZIP 解压总量 272,921,516 B = 628×128 B 头 (80,384 B) + 载荷 272,841,132 B；文件比解压总量多 126,930 B（ZIP 目录/头开销）。`ZipFile.testzip()` 返回 None（全部 CRC 通过）。【确证】（E-281bdcae94cb、E-af5e5720f746）
3. **结构**：**24 个 decoder 层**（`model.layers.0..23` 连续）+ 顶层嵌入/最终 norm/rope_theta；**hidden=1024**、**vocab=108,968**、**FFN intermediate=2816**、注意力 Q/K/V/O 四个投影均为 1024×1024（Q/K/V 输出同宽）。每层 26 个数组（q/k/v 各 4 + o 3 + gate/up/down 各 3 + 2 个 norm），共 24×26+4=628 个数组。【确证（形状/计数）；架构语义为推断】（E-af5e5720f746、E-bc5065619db6）
4. **量化**：线性层全部为 AWQ 风格 4-bit——168 个 `qweight`（u8 0.5 B/权重，共 154,140,672 B ↔ 逻辑权重 308,281,344）+ 168 个 `qzeros`（u8，4-bit 打包）+ 168 个 `scales`（u16 定点，名称后缀 `per_tensor_quant_exp=-N`）；分组大小：q/k/v/gate/up/down 为 128，**o_proj 为 64**。嵌入为 int8 108,968×1024 + 每 token int8 指数（-11..-8）；q/k/v bias 与 norm 为 int32 定点（指数写在张量名里）；`rope_theta=1,000,000`（u32）。【确证（dtype/形状/字节/计数）；定点与 4-bit 语义为推断】（E-281bdcae94cb、E-af5e5720f746）
5. **参数量**：numbers.json `model_params_qwen=420,000,000` 的 seed 公式 `24×(4×1024²+3×1024×2816)+108968×1024` 精确等于权重侧逻辑参数 **419,864,576**；本卡把全部 628 个张量的标量项也计入后为 **420,097,449**（多出 232,873 = bias 73,728 + layernorm 50,176 + 嵌入 per-token 指数 108,968 + rope_theta 1）。不改 numbers.json，见 §10 Proposal。【确证（复算）】
6. **分词器**：`tokenizer.txt` 为 UTF-8/LF，共 **216,730 行** = 4 行文件头 + **108,968 行词表**（全唯一、无空白，GPT-2 byte-level 风格，含 `Ġ` 等）+ **107,758 行合并规则**（每行恰好一个空格分两段，全唯一；首行是 `#version: 0.2`）。词表最后三项为 `<|endoftext|>`、`<|im_start|>`、`<|im_end|>`，块内下标 108,965/108,966/108,967，与头部第 3 行前三个 id 相同；头部还含原始 Qwen2 的 151645/151643 两个特殊 id（推断 Qwen2 系，来源版本未知）。【确证（结构/计数/行样本）；Qwen2 系来源为推断】（E-2298b9a77df2）
7. **调用链**：`libyddal_base_nmt.so`（153,512 B）字符串含 `/oem/YoudaoDictPen/output/nmt/`、`/llmModel/`、`<|im_end|>`、`<|im_start|>assistant`、`e2c`、`c2e`、`=localAiTrans=...`，NEEDED `libqwen2translate.so` 与 `libmini-llm.so`；`libqwen2translate.so` NEEDED `libmini-llm.so`；`libmini-llm.so` 的字符串含 `/model.cfg`、`model-path`、`model.layers.`、`model.norm.weight`、`SimpleConfig has no entry`，公开 API 含 `MiniLLM::MiniLLM(string const&)`、`MiniLLM::run(string, bool, callback)`。据此拼出 `base_nmt → qwen2translate → mini-llm → llmModel/{model.cfg→model.npz, tokenizer.txt}`；运行态本次只读采样见 `/proc/222`（miniapp）映射 `libmini-llm.so`。【确证（字符串/NEEDED）；运行时绑定为推断】（E-9d1be2bbbd1d、E-870b6cd45ac8；L3-04：E-6cf24ca13d93、E-68310903294f、E-336ba9b56381）
8. **与 L3-04 的关系**：L3-04 只解剖了 `libmini-llm.so`（530,352 B，sha256 `4560701c…`）与 `libqwen2translate.so`（383,064 B，sha256 `9775a594…`）两个引擎库，并明确把模型格式留归 L6 桶；本卡补齐它们消费的数据：`nmt/llmModel` 三件套。`libyddal_base_nmt.so` 不在 L3-04 的 8 库内，本卡新增其哈希与路径/提示词字符串证据。【确证】（E-4f06a8d3e07c、E-9d1be2bbbd1d；L3-04 E-5172d5af18f3、E-b4ba9c1d5fa0）

## 1. 文件清单与哈希

### 1.1 目录盘点（口径）

- `oem/YoudaoDictPen/output/nmt/` 下实测 3 个子目录：`llmModel/`（3 文件）、`transformer_c2e/`（21 文件）、`transformer_e2c/`（3 文件），合计 27 个常规文件。【确证】（E-4f06a8d3e07c）
- 与 numbers.json `l3_04_engine_data_dir_files.nmt = 27` 复算一致（3+21+3=27）；`transformer_*` 属 L6-02（Transformer NMT）桶，本卡不展开。【确证】（E-4f06a8d3e07c）
- 服务器采集 data 目录只含 `rootfs_x` 等采集物，无独立 `servers/` 模型副本；`rootfs_x` 内 `find -maxdepth 9` 对 `llmModel`、`model.npz`、`tokenizer.txt` 各只有本目录这一处命中。【确证】（E-4f06a8d3e07c）
- 笔上：`/oem/YoudaoDictPen/output/nmt/llmModel` 存在同三件套；`find /userdata -maxdepth 7` 对三名称均 0 命中；`/proc/*/fd/*` 在采样时刻无 `model.npz`/`tokenizer.txt` 打开项。【确证（采样时刻）】（E-870b6cd45ac8）

### 1.2 三件套（整表【确证】，E-4f06a8d3e07c；逐文件哈希为服务器 `sha256sum`，笔上三文件实算一致）

| 文件（相对 `rootfs_x/oem/YoudaoDictPen/output/nmt/llmModel/`） | 字节 | sha256 | 类型 |
|---|---:|---|---|
| `model.cfg` | 64 | `72d64a4075952c0b49c5e2f6cee0bc27dfd86f4dd04215ba2c52aa8d88eed6a1` | UTF-8/ASCII 文本，LF，3 行 |
| `model.npz` | 273,048,446 | `4aebd2fbbb7808afea6acfdd495f842a9d42d4b93fd11afebfeb56c2e901bafb` | ZIP（stored）628 项 NPY，见 §2.2 |
| `tokenizer.txt` | 2,029,087 | `b709b23575b3ade39f7cd9e5b02c9d45ccd79882495ac1a3b555e2adec9598f1` | UTF-8 文本，LF，216,730 行 |

- 三文件合计 275,077,597 B。【确证】（E-4f06a8d3e07c）
- `inventory.json` 中三路径的 `s` 与 `h` 与上表逐一相等；`inventory.json` 的 nmt 目录另有 `transformer_e2c/model.dat` 1,555,880 B 等，均不属 llmModel。【确证】（E-4f06a8d3e07c）

### 1.3 相关库（整表【确证】，E-9d1be2bbbd1d、E-4f06a8d3e07c；与 L3-04 对照）

| 库（相对 `rootfs_x/oem/YoudaoDictPen/output/libs/`） | 字节 | sha256 | 关系 |
|---|---:|---|---|
| `libyddal_base_nmt.so` | 153,512 | `9bbc147ccc7f11d99e2d0d28871d4794c4d16b6c439649f839c057f57993c9b3` | 调用方：NMT / localAiTrans 业务；NEEDED `libqwen2translate.so`、`libmini-llm.so`、`libmini-nmt.so` |
| `libqwen2translate.so` | 383,064 | `9775a5942e2e9d50dcdd5b46382f46c70487f9f9081013c430706e71c998dcce` | Qwen2 翻译前端（与 L3-04 同哈希）；NEEDED `libmini-llm.so` |
| `libmini-llm.so` | 530,352 | `4560701c18a0c17907f1e49283ad1d37d7e2d188ad12f7aa2ecaae5d85d73bd2` | 模型运行时（与 L3-04 同哈希）；NEEDED 仅 `libstdc++/libm/libgcc_s/libc/ld-linux`（无 `librknnrt.so`） |

- `libmini-llm.so` 无 NPU 运行时依赖，按 NEEDED 判断其计算在 CPU 上完成（【推断】，未实测）。【推断】

## 2. 格式头与容器结构

### 2.1 `model.cfg`（逐字全文，【确证】，E-6a2f8d3bb979）

```text
model-path=model.npz
tokenizer-path=tokenizer.txt
num-threads=8
```

- 64 B = 21 + 29 + 14 B（三行含 LF）；无 BOM；无注释；无 `version`、层数、维度、头数、量化参数或特殊 id 字段。【确证】（E-6a2f8d3bb979）
- `model-path`、`tokenizer-path`、`num-threads` 三个键。`libmini-llm.so` 字符串含 `model-path`、`SimpleConfig has no entry`、`/model.cfg` 与符号 `SimpleConfig::loadFile`（L3-04 E-e5bc77b02373、E-9346625a582a），键名与之吻合 ⇒ 该 cfg 由 libmini-llm 的 SimpleConfig 读取【推断】；`num-threads=8` 是否实际设置线程池未验证【未知】。

### 2.2 `model.npz` 容器（整节【确证】除标注外，E-281bdcae94cb、E-af5e5720f746）

- 文件头 96 B hex 起始 `504b030414000000000000002100...`：ZIP local file header，`PK\x03\x04`；`create_system=3`（Unix）、`create_version=20`、`extract_version=20`（ZIP 2.0）、`flag_bits=0`、`compress_type=0`（全部 stored），条目时间 `1980-01-01 00:00:00`，ZIP comment 为空。
- 628 个成员全部为 `.npy`；`sum(file_size)=272,921,516` = `sum(compress_size)`；文件大小 273,048,446，差 126,930 B 为 ZIP 头/中央目录开销。
- 每个成员开头均为 NPY v1.0：`93 4e 55 4d 50 59 01 00`，`HEADER_LEN=118`，总前导 `10+118=128 B`（全部 628 项 `header_off=128`）；`fortran_order=False`；载荷字节数 = `zip_uncompressed − 128` 与 `prod(shape)×itemsize` 逐项相等。
- `ZipFile.testzip()` 返回 `None`（CRC 全部通过）。另对全部 628 个成员读前 12 B 复核：`magic=934e554d5059 version=1.0 header_len=118` 628/628（`08_npy_header_uniformity.txt`，E-0d1e37067e13）。【确证】
- 三个头原文样本（E-281bdcae94cb）：
  - `model.embed_tokens.weight.npy`：`{'descr': '|i1', 'fortran_order': False, 'shape': (108968, 1024), }`
  - `model.layers.0.self_attn.q_proj.qweight.npy`：`{'descr': '|u1', 'fortran_order': False, 'shape': (16, 8, 2, 128, 16), }`
  - `model.norm.weight.per_tensor_quant_exp=-27.npy`：`{'descr': '<i4', 'fortran_order': False, 'shape': (1024,), }`
  - `rope_theta.npy`：`{'descr': '<u4', 'fortran_order': False, 'shape': (1,), }`
- 文件名为 `np.savez`/`np.savez_compressed` 系默认命名（name + `.npy`）且 ZIP 为 stored，与 Python `np.savez` 默认行为一致【推断】（依据：ZIP stored + 1980 时间戳 + NPY v1.0；未读取生成工具）。

### 2.3 `tokenizer.txt`（分块结构，整表【确证】除标注外，E-2298b9a77df2）

- 2,029,087 B；UTF-8 解码成功；无 BOM；LF=216,730、CRLF=0。`split('\n')` 后 216,731 段（末尾空段），即 216,730 行。

| 行号（0 起） | 内容（示例/规则） | 口径 |
|---|---|---|
| 0 | `430 3` | 2 个整数；字段语义【未知】 |
| 1 | `3 3 0` | 3 个整数；字段语义【未知】 |
| 2 | `108965 108966 108967 108967 151645 151643 `（尾部空格） | 6 个整数：前 3 个等于词表块内 `<|endoftext|>`/`<|im_start|>`/`<|im_end|>` 的下标；第 4 个重复 108967；后 2 个为原 Qwen2 特殊 id 量级【推断】 |
| 3 | `108968 107758` | 与后文两块行数逐一相等（词表 108,968 行、合并 107,758 行）【确证】 |
| 4..108971 | 108,968 行词表 | 全唯一；含空格/制表符的行 0；长度 1..128；GPT-2 byte-level 记号（如 `ĠArcher`）【确证】 |
| 108972..216729 | 107,758 行合并 | 每行恰含 1 个空格、恰 2 段；全唯一；长度 3..129；首行 `#version: 0.2` |

- 词表块首 5 行：`ĠArcher`、`Ġgb`、`Ġprejudices`、`åįĹçľģ`、`ç¯±`；块末 5 行：`Ġtransmitter`、`.broadcast`、`<|endoftext|>`、`<|im_start|>`、`<|im_end|>`。
- 合并块首 5 行：`#version: 0.2`、`Ġ Ġ`、`ĠĠ ĠĠ`、`i n`、`Ġ t`；末 5 行：`Æ Ī`、`ãĦ ĵ`、`ãĦ §`、`âĢ ´`、`â¼ Ń`。
- `#version: 0.2` 是 HuggingFace tokenizers BPE `merges.txt` 的版本头写法 ⇒ 该行更可能是格式版本标记而非一条 BPE 合并（则真实合并规则为 107,757 条）【推断】；文件整体=「4 行自定义头 + 词表（行序即 id）+ 合并表」，与 HF BPE 的 vocab+merges 序列化相近，但不是 `tokenizer.json`【推断】。
- `libmini-llm.so` 同时导出 `Tiktoken`、`BertTokenizer`、`HuggingfaceTokenizer` 与 `prepost::Tokenizer::createTokenizer`（L3-04 E-f6cb4f435c18）；`tokenizer.txt` 具体由哪一个类/分支加载【未知】。

## 3. 张量规格（rubric D 核心）

### 3.1 类别聚合（整表【确证】，E-281bdcae94cb、E-af5e5720f746；`03_npz_entries.tsv` 为 628 行全表）

| 类别（张量名模式） | 数组数 | dtype | 原始 NPY shape（每类共同形态） | 载荷字节 | 元素数 |
|---|---:|---|---|---:|---:|
| `model.embed_tokens.weight.npy` | 1 | `\|i1` | `[108968,1024]` | 111,583,232 | 111,583,232 |
| `model.embed_tokens.weight.per_token_quant_exp.npy` | 1 | `\|i1` | `[108968]` | 108,968 | 108,968 |
| `*.self_attn.{q,k,v}_proj.qweight.npy` | 72（3×24） | `\|u1` | `[16,8,2,128,16]` | 每项 524,288 | 每项 524,288 B |
| `*.self_attn.o_proj.qweight.npy` | 24 | `\|u1` | `[16,32,64,16]` | 每项 524,288 | 每项 524,288 B |
| `*.mlp.{gate,up}_proj.qweight.npy` | 48（2×24） | `\|u1` | `[22,8,4,128,16]` | 每项 1,441,792 | 每项 1,441,792 B |
| `*.mlp.down_proj.qweight.npy` | 24 | `\|u1` | `[22,32,128,16]` | 每项 1,441,792 | 每项 1,441,792 B |
| `*.self_attn.{q,k,v}_proj.qzeros.npy` | 72 | `\|u1` | `[16,8,2,16]` | 每项 4,096 | 每项 4,096 B |
| `*.self_attn.o_proj.qzeros.npy` | 24 | `\|u1` | `[16,32,16]` | 每项 8,192 | 每项 8,192 B |
| `*.mlp.{gate,up}_proj.qzeros.npy` | 48 | `\|u1` | `[22,8,4,16]` | 每项 11,264 | 每项 11,264 B |
| `*.mlp.down_proj.qzeros.npy` | 24 | `\|u1` | `[22,32,16]` | 每项 11,264 | 每项 11,264 B |
| `*.self_attn.{q,k,v}_proj.scales…` | 72 | `<u2` | `[16,8,64]` | 每项 16,384 | 每项 8,192 |
| `*.self_attn.o_proj.scales…` | 24 | `<u2` | `[16,1024]` | 每项 32,768 | 每项 16,384 |
| `*.mlp.{gate,up}_proj.scales…` | 48 | `<u2` | `[22,8,128]` | 每项 45,056 | 每项 22,528 |
| `*.mlp.down_proj.scales…` | 24 | `<u2` | `[22,1024]` | 每项 45,056 | 每项 22,528 |
| `*.self_attn.{q,k,v}_proj.bias…` | 72 | `<i4` | `[16,64]` | 每项 4,096 | 每项 1,024 |
| `*.input_layernorm.weight…` + `*.post_attention_layernorm.weight…` | 48 | `<i4` | `[1024]` | 每项 4,096 | 每项 1,024 |
| `model.norm.weight…` | 1 | `<i4` | `[1024]` | 4,096 | 1,024 |
| `rope_theta.npy` | 1 | `<u4` | `[1]` | 4 | 1 |
| **合计** | **628** | — | — | **272,841,132** | **269,864,361** |

类别小计：qweight 168 项 / 154,140,672 B；qzeros 168 项 / 1,302,528 B；scales 168 项 / 5,210,112 B；int32 定点（bias+norm）121 项 / 495,616 B；int8 嵌入与指数 2 项 / 111,692,200 B；rope 1 项 / 4 B。【确证】（E-281bdcae94cb）

### 3.2 命名与架构反推

- 每层张量名 26 个：`input_layernorm`(1) + `self_attn.{q,k,v}.{qweight,qzeros,scales,bias}`(12) + `self_attn.o_proj.{qweight,qzeros,scales}`(3) + `mlp.{gate,up,down}_proj.{qweight,qzeros,scales}`(9) + `post_attention_layernorm`(1)。24×26=624，加 4 个顶层数组（embed weight、embed 指数、model.norm、rope_theta）=628。【确证】（E-bc5065619db6）
- Layer 编号 0..23 连续无缺（24 层）【确证】；层数、hidden、intermediate、vocab 均未写在 `model.cfg`，下列架构值由形状与字节计数反推【推断】，但数值本身可由下表复算【确证】：

| 组件 | 逻辑矩阵（反推） | 逻辑权重数 | 依据 |
|---|---|---:|---|
| `q_proj`/`k_proj`/`v_proj`/`o_proj` | 各 1024×1024 | 各 1,048,576 | qweight 524,288 B×2（4-bit）；bias 1,024；Q/K/V 同宽 ⇒ 非 GQA【推断】 |
| `mlp.gate_proj`/`up_proj` | 各 1024×2816 | 各 2,883,584 | qweight 1,441,792 B×2；2816=2,883,584/1024 |
| `mlp.down_proj` | 2816×1024 | 2,883,584 | 同上 |
| 每层合计 | — | 12,845,056 | 4×1,048,576 + 3×2,883,584 |
| 24 层合计 | — | 308,281,344 | 12,845,056×24 |
| `embed_tokens` | 108,968×1024（int8） | 111,583,232 | 嵌入数组元素数；与词表行数 108,968 相等 |
| **权重侧逻辑参数合计** | — | **419,864,576** | 与 numbers.json `model_params_qwen` 的 source 公式逐项相等 |
| 辅助标量 | bias 73,728 + layernorm 50,176 + 嵌入 per-token 指数 108,968 + rope_theta 1 | 232,873 | 121 个 int32 数组×1,024 + 108,968 + 1 |
| **全部张量标量合计** | — | **420,097,449** | 419,864,576 + 232,873 |

- 隐藏维 1,024 有三处独立一致：嵌入列数、全部 layernorm 长度、q/k/v/o bias 长度（q/k/v 各 [16,64]=1,024）。【确证】
- 中间维 2,816 由 gate/up 的 qweight 逻辑权重 2,883,584 ÷ 1,024 与 scales/zeros 分组数 22,528 互证（2,883,584÷128=22,528）。【确证（计数）/推断（语义）】
- head 数与 head_dim 无 cfg 字段；bias 存储形状 `[16,64]` 与 16×64=1,024 相容，但未反汇编核实，不写成结论。【未知】
- `libmini-llm.so` 含 `invalid GQA configuration` 字符串，说明运行时支持 GQA 配置校验；但本模型 k/v 的 qweight/qzeros/scales 元素数与 q_proj 完全相同 ⇒ K/V 输出维=1,024（与 Q 同宽，MHA），GQA 未启用。【确证（计数）/推断（结论）】
- `rope_theta.npy` 为 u4 标量 1,000,000 ⇒ 推断 RoPE base=1e6；实际旋转实现未见。【确证（值）/推断（用途）】
- 张量名后缀 `per_tensor_quant_exp=-N` 直接写在 NPZ 成员名里；所有 scales/norm/bias 名称均带该后缀，其取值在 §4 汇总。【确证】（E-281bdcae94cb）

## 4. 精度与量化

### 4.1 4-bit AWQ 权重（【确证】计数/字节；【推断】位语义）

- 168 个 qweight 均为 `|u1`，字节数恰为对应逻辑矩阵元素数的一半：q_proj `[1024×1024]` ↔ 524,288 B；gate_proj `[1024×2816]` ↔ 1,441,792 B。⇒ 每字节打包 2 个 4-bit 权重。【确证（算术）】
- `libmini-llm.so` 的导出符号含 `youdao::mini_llm::layer::AWQFullyConnect`（L3-04 E-9346625a582a / strings E-e5bc77b02373），张量命名 `qweight`/`qzeros`/`scales` 与 AutoAWQ 约定一致 ⇒ 判为 AWQ 4-bit 量化【推断】；位排列/交错顺序未反汇编（NPY 5D shape 如 `[16,8,2,128,16]` 的内层布局含义【未知】）。
- `qzeros` 为 `|u1`，字节数×2 恰等于分组数：q_proj 4,096 B→8,192 组；o_proj 8,192 B→16,384 组；gate_proj 11,264 B→22,528 组。层 0 `q_proj.qzeros` 前 16 B hex=`787b9a78767987678878777777878788`，拆 nibble 全部 0..15（多在 7–10）⇒ 推断为 4-bit 零点打包（非值本身）。【确证（字节/计数/hex）】

### 4.2 分组大小（由 zeros/scales 计数反推，【确证（算术）】+【推断】）

| 投影 | 逻辑权重 | qzeros×2（组数） | scales 元素数 | 分组大小 |
|---|---:|---:|---:|---:|
| q/k/v_proj（每层各 1） | 1,048,576 | 8,192 | 8,192 | **128** |
| o_proj（每层） | 1,048,576 | 16,384 | 16,384 | **64** |
| gate/up_proj（每层各 1） | 2,883,584 | 22,528 | 22,528 | **128** |
| down_proj（每层） | 2,883,584 | 22,528 | 22,528 | **128** |

- 即 o_proj 的分组大小与其余投影不同（64 vs 128），不是全模型统一 group_size。【确证（按计数复算）；【推断】其含义为 AWQ 分组】

### 4.3 scales / bias / norm 的定点与指数（【确证】dtype、名称后缀、样本原值；【推断】换算）

- 168 个 `scales` 的 dtype 是 `<u2`（无符号 16 位整数，不是 `<f2`），名称带 `per_tensor_quant_exp=-N`；全部系数指数范围 **-24..-14**（取值集合 -24,-23,-22,-21,-20,-19,-18,-17,-16,-14）。【确证】（E-281bdcae94cb）
- 用 IEEE half 解释层 0 q_proj scales 得到负值（min -6.875）等不合理结果；按 `raw_u16 × 2^exp` 解释（exp=-20）得 raw 485..50,912 → **0.000463..0.0486** 全正，与量化 scale 量级相符 ⇒ 采信定点解释【推断，未经 kernel 反汇编】。样本：层 0 q_proj scales 前 8 个 raw=[2470,2980,2956,2116,1984,2100,1587,2198] → ×2^-20 = [0.0023556,0.0028419,0.0028191,0.0020180,0.0018921,0.0020027,0.0015135,0.0020962]；k_proj 指数 -16（raw 157..44,544 → 0.00240..0.6797）；gate_proj 指数 -20（raw 3,542..59,456 → 0.00338..0.0567）。【确证（raw/指数）；推断（换算）】
- 72 个 q/k/v `bias` 为 `<i4`，指数范围 **-34..-24**；49 个 layernorm（48 个层内 + `model.norm`）为 `<i4`，指数范围 **-33..-27**。【确证】（E-281bdcae94cb）
- 例：`model.norm.weight.per_tensor_quant_exp=-27` raw 范围 126,080..1,317,011,456 → ×2^-27 = 0.000939..9.8125，前 8 值 [4.8125,5.40625,6.5625,5.15625,5.0,5.25,5.28125,5.3125]；层 0 `input_layernorm.weight.per_tensor_quant_exp=-33` raw 前 4 [399,507,456,568,852,480,544,210,944,472,907,776] → ×2^-33 = [0.04651,0.06622,0.06335,0.05505]，min/max 0.04266..0.18066、均值 0.05653 ⇒ 形态合理（全正、量级近 1 以下）。【确证（raw）；推断（换算）】
- 换算规则总结（推断）：量化整数数组的物理值 = 整数 × 2^(名称中 `per_tensor_quant_exp`)。未验证反量化在 kernel 中的具体算子/舍入方式。【推断/未知】

### 4.4 嵌入 int8 + per-token 指数（【确证】dtype/范围；【推断】换算）

- `model.embed_tokens.weight` `|i1` 共 111,583,232 个值，全量 min=-128、max=127；前 12 个 [-7,7,-21,-20,-59,-66,1,2,-3,-26,-2,49]；前 100 万采样均值 0.175544。【确证】（E-2298b9a77df2 中 embed 样本；全量 min/max 由 E-2298b9a77df2 输出）
- `per_token_quant_exp` `|i1` 共 108,968 个值，全量 min=-11、max=-8；前 12 个均为 -10。按「value = int8 × 2^exp」推断单权重绝对值上界 127×2^-8≈0.496（最大指数 -8）。【确证（范围/前值）；推断（换算）】

## 5. 调用链（模型数据如何被消费）

### 5.1 证据链（整节【确证】为字符串/NEEDED 静态事实；箭头拼接为【推断】）

1. **调用方** `libyddal_base_nmt.so`：字符串含 `/oem/YoudaoDictPen/output/nmt/` 与 `/llmModel/`（两个独立片段，可为基路径拼接）、`APP_ROOT_PATH`、`loadNmtPatch`、`=nmt=updatePatch=`、`=localAiTrans=init=before=`、`=localAiTrans=init=after`、`=localAiTrans=qwen=run before=newScan=prompt=`、`=aiTrans=localAiTrans=`、`e2c`、`c2e`、`<|im_end|>`、`<|im_start|>assistant`；NEEDED 含 `libqwen2translate.so`、`libmini-llm.so`、`libmini-nmt.so`（另有资源/网络等 25 个）。【确证】（E-9d1be2bbbd1d）
2. **前端** `libqwen2translate.so`：NEEDED `libmini-llm.so`；导出 `Qwen2Translate::Qwen2Translate(string const&, string const&)`、`Qwen2Translate::Session::Session(Qwen2Translate const&, Session::Direction, string const&, callback)`、`Session::interrupt()`；`getPrompt` 静态常量 `ass_head`/`c2e_cmd`/`e2c_cmd`；L3-04 记录其直接导入 6 个 `libmini-llm.so` 符号（MiniLLM 构造/析构、`MiniLLM::run`、MiniLLMSession 移动构造/析构/interrupt）。【确证】（L3-04 E-6cf24ca13d93、E-b4ba9c1d5fa0、E-68310903294f）
3. **运行时** `libmini-llm.so`：导出 `MiniLLM::MiniLLM(string const&)` 0x47d20、`MiniLLM::run(string const&, bool, callback)` 0x47d80、`GPTModel::GPTModel(string const&, unsigned long)` 0x31070、`Session::forward(...)`；字符串 `/model.cfg`、`SimpleConfig has no entry`、`model-path`、`model.layers.`、`model.norm.weight`、`invalid GQA configuration`、`invalid vocab size`、`stop at predict stage`；符号 `SimpleConfig::loadFile`、`GenericQuantTensor<float/int/short/signed char>`、`TransformersWeights`、`AWQFullyConnect`、`SelfAttLayers::KVCache`、`MLPGLULayers`、`ThreadPool`、`prepost::Tokenizer::createTokenizer`、`Tiktoken`、`BertTokenizer`、`HuggingfaceTokenizer`。【确证】（L3-04 E-f6cb4f435c18、E-9346625a582a、E-e5bc77b02373；E-9d1be2bbbd1d）
4. **数据落点**：`model.cfg` 的 `model-path=model.npz`、`tokenizer-path=tokenizer.txt` 直接给出文件名；NPZ 内名称前缀 `model.layers.`、`model.norm.weight` 与 `libmini-llm.so` 字符串逐字一致；`<|im_start|>`、`<|im_end|>` 与 `tokenizer.txt` 词表末尾特殊 token 一致、也出现在 `libyddal_base_nmt.so` 的 prompt 片段中。【确证（字符串一致）】
5. **拼接结论【推断】**：`libyddal_base_nmt.so`（YAsyncLocalTranslator/localAiTrans）拼出 `/oem/YoudaoDictPen/output/nmt/llmModel/` → 构造 `Qwen2Translate`（传模型目录与方向 c2e/e2c）→ `libmini-llm.so` 读取 `model.cfg` → `SimpleConfig` 解析 `model-path`/`tokenizer-path` → `GPTModel` 读取 `model.npz` 628 个张量 → `MiniLLM::run(text, bool, callback)` 做 CPU 推理。未执行任何函数，因此「哪一层负责读取 cfg」「num-threads 是否生效」「tokenizer 由哪个子类加载」未验证。【未知】
6. **运行态旁证**：本次笔上只读采样 `/proc/*/maps` grep `libmini-llm.so` 仅 `/proc/222`（comm=miniapp）命中；L3-04 较早采样显示 miniapp（pid 222）同时映射 `libmini-nmt`、`libqwen2translate`、`libmini-llm`。仅证明被加载，不证明本次推理调用。【确证（采样）】（E-870b6cd45ac8；L3-04 E-336ba9b56381）
7. **未决边界**：`libqwen2translate.so` 字符串含 `model.dat`、`version = `、`patch version = `、`fail to get version data`（L3-04 E-fef0cff7251c），但 `llmModel/` 无 `model.dat` 或版本文件；这些串对应 NMT patch/版本路径还是 llmModel 另有所指【未知】。`libyddal_base_nmt.so` 的 `loadNmtPatch` 只证明有补丁加载逻辑，未证明会改 llmModel。【未知】

## 6. 输入输出样例

- **运行时样例（prompt→译文）**：未执行推理，**无**【未知】。本卡深度因此保持 II。
- **分词器结构样本（【确证】，E-2298b9a77df2）**：
  - 词表首 5 项：`ĠArcher`、`Ġgb`、`Ġprejudices`、`åįĹçľģ`、`ç¯±`；末 5 项：`Ġtransmitter`、`.broadcast`、`<|endoftext|>`、`<|im_start|>`、`<|im_end|>`。
  - 合并部首 5 行：`#version: 0.2`、`Ġ Ġ`、`ĠĠ ĠĠ`、`i n`、`Ġ t`；末 2 行：`âĢ ´`、`â¼ Ń`。
  - 说明：`Ġ`、`ģ` 等是 GPT-2 byte-level BPE 的可打印映射，不是原文乱码；本卡只摘首尾各 5 行，未收录完整词表/合并表。【确证】
- **张量结构样本（【确证】原值；换算【推断】）**：
  - `embed_tokens.weight` 前 12 个 int8：`[-7, 7, -21, -20, -59, -66, 1, 2, -3, -26, -2, 49]`。
  - `q_proj.qweight`（层 0）前 16 B hex：`9d8c6b4c8355419d6742b78287cad96a`。
  - `q_proj.qzeros`（层 0）前 16 B hex：`787b9a78767987678878777777878788`。
  - `q_proj.scales`（层 0，exp=-20）前 8 个 raw u16：`[2470,2980,2956,2116,1984,2100,1587,2198]`。
  - `rope_theta` 标量：`1000000`。
- **嵌入 per-token 指数全量范围**：min=-11、max=-8（108,968 项）。【确证】（E-2298b9a77df2）

## 7. 版本与来源

- `llmModel` 三件套内无版本号、提交号、训练/量化工具标记、日期戳或来源 URL；`model.cfg` 只有 3 个运行键⇒模型版本【未知】。【确证（缺失）】
- 可读旁证：运行时库名 `libqwen2translate.so`、类名 `Qwen2Translate`（L3-04）、tokenizer 含 `<|im_start|>`/`<|im_end|>` 与 Qwen2 系特殊 id 151645/151643、词表规模为 108,968 行 ⇒ 推断为 Qwen2 系裁剪/量化的离线翻译模型；具体基座型号、参数版本、蒸馏/微调状态与 AWQ 打包工具【未知】【推断】。
- 快照内没有同名第二副本（本卡 rootfs_x find 仅 1 处；L3-04 对引擎库的同名副本扫描也为空），无法做版本差异对比【未知】。【确证（副本数）/未知（版本差异）】
- ZIP 条目时间戳固定 1980-01-01（Python zipfile 默认），不能作为构建时间证据。【确证】

## 8. 复算与证据索引

- 目录/哈希：`01_inventory.json`（E-4f06a8d3e07c）；`02_model_cfg.txt`（E-6a2f8d3bb979）。
- NPZ：`03_probe_result.json`（E-af5e5720f746，全量 628 项头解析 + 汇总）、`03_npz_entries.tsv`（E-bc5065619db6，逐项 name/shape/dtype/elems/payload/zip/crc）。
- tokenizer：`04_tokenizer_structure.json`（E-2298b9a77df2）。
- 量化与容器头：`05_npz_container_and_quant.json`（E-281bdcae94cb）。
- 调用链：`06_callchain_strings.txt`（E-9d1be2bbbd1d）；笔上采样 `07_pen_probe.txt`（E-870b6cd45ac8）。
- 脚本：`probe_llm_model.py`（E-32aca60ecf26）、`probe_tokenizer_quant.py`（E-95f1b57518ce）、`probe_npz_headers_cats.py`（E-8be399752a86）、`probe_npy_uniformity.py`（E-519c9241d0dd）、`probe_pen_*.sh`（E-5739c20f80b8、E-a5e8c6c1d9a2、E-200ddde0c3e7）；说明 `README.md`（E-26aa9899b274）。
- 复算命令（占位符 `<rootfs_x>`）：`python3 probe_llm_model.py "<rootfs_x>"` → 生成 `/tmp/l6_01_probe.json`（≈本目录 03_probe_result.json）；`python3 probe_tokenizer_quant.py "<rootfs_x>"` → 04_*；`python3 probe_npz_headers_cats.py "<rootfs_x>"` → 05_*。全部只读、Python3 标准库、无需 numpy。【确证】

## 9. 未确认清单（同 front-matter unknowns）

- 未执行推理 / 未调用 API ⇒ 无真实输入输出样例、无时序/资源/精度实测；深度 II。
- 量化数学（整数×2^exp、4-bit 解包顺序、qzeros 公式、scales 应用次序）未反汇编核验。
- head 数 / head_dim / RoPE 实际实现未确证；cfg 不提供层数等架构字段。
- `tokenizer.txt` 4 行头的字段语义、由哪个 Tokenizer 子类加载、`#version: 0.2` 是否计入合并规则，未验证。
- 头部特殊 id `151645/151643`（超出嵌入行 108,968）与嵌入/词表对齐关系未验证；`151645`、`151643` 只在头部出现。
- `num-threads=8` 是否生效未验证；`model.dat`/`version =`/`patch version =` 与 llmModel 的关系未知。
- 模型基座版本/来源/量化工具未知；无第二副本可做版本差异。

## 10. Proposal

Proposal: numbers.json `model_params_qwen`（=420,000,000，source 公式 `24×(4×1024²+3×1024×2816)+108968×1024`）复算为 **419,864,576**（权重侧逻辑参数）；若计入全部张量标量（q/k/v bias 73,728 + layernorm 50,176 + 嵌入 per-token 指数 108,968 + rope_theta 1 = 232,873）则为 **420,097,449**。建议保留旧值并在 note 写两精确数，或新增 `l6_01_scalars_total = 420097449`（source: evidence/L6-01/03_probe_result.json、03_npz_entries.tsv；method: 628 项 NPY header dtype/shape 逐项复算；snapshot: SNAP-2026-12-15）。
Proposal: numbers.json 新增 `l6_01_llmmodel_files = 3`、`l6_01_llmmodel_bytes = 275077597`、`l6_01_model_cfg_bytes = 64`、`l6_01_model_npz_bytes = 273048446`、`l6_01_tokenizer_bytes = 2029087`（source: evidence/L6-01/01_inventory.json；method: ls/stat/sha256sum + inventory.json 交叉；snapshot: SNAP-2026-12-15）。
Proposal: numbers.json 新增 `l6_01_npz_entries = 628`、`l6_01_npz_layers = 24`、`l6_01_hidden = 1024`、`l6_01_vocab = 108968`、`l6_01_intermediate = 2816`、`l6_01_npz_payload_bytes = 272841132`、`l6_01_npz_zip_uncompressed = 272921516`、`l6_01_awq_qweight_arrays = 168`、`l6_01_awq_qzeros_arrays = 168`、`l6_01_awq_scales_arrays = 168`、`l6_01_awq_logical_weights = 308281344`、`l6_01_embed_elems = 111583232`、`l6_01_rope_theta = 1000000`、`l6_01_o_proj_group = 64`、`l6_01_other_group = 128`（source: evidence/L6-01/03_probe_result.json、03_npz_entries.tsv、05_npz_container_and_quant.json；method: zipfile/struct 解析 628 个 NPY 头与计数；snapshot: SNAP-2026-12-15）。
Proposal: numbers.json 新增 `l6_01_tokenizer_lines = 216730`、`l6_01_tokenizer_header_lines = 4`、`l6_01_tokenizer_vocab = 108968`、`l6_01_tokenizer_merges = 107758`（source: evidence/L6-01/04_tokenizer_structure.json；method: 逐行统计/分块边界/boundary lines；snapshot: SNAP-2026-12-15）。
Proposal: numbers.json `l3_04_engine_data_dir_files.nmt = 27` 复算一致（llmModel 3 + transformer_c2e 21 + transformer_e2c 3）；建议在 note 补充该分布，无需改值。
Proposal: 本卡未发现需登记 conflicts.md 的新冲突（`model_params_qwen` 为近似取整，已在上述 Proposal 说明精确值口径）。

## 11. 附：本次核验的 L3-04 证据引用

> 以下 E 编号解析到 `evidence/L3-04/manifest.json`，用于符号/依赖/字符串交叉，不是本桶新证据。

- E-5172d5af18f3（engines_elf_meta.json）、E-b4ba9c1d5fa0（public_api.tsv）、E-f6cb4f435c18（dynsym_mini-llm.tsv）、E-9346625a582a（exports_grouped_mini-llm.tsv）、E-e5bc77b02373（strings_model_mini-llm.txt）、E-fef0cff7251c（strings_model_qwen2translate.txt）。
- E-6cf24ca13d93（revdeps_imports_qwen2translate.txt）、E-68310903294f（revdeps_imports_mini-llm.txt）、E-09a620c9749e（revdeps_qwen2translate.tsv）、E-1570c6850c78（revdeps_mini-llm.tsv）、E-336ba9b56381（live_libs_maps.txt）。