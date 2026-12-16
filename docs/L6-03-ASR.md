---
id: L6-03
layer: L6
title: ASR
rubric: D
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 模型与数据 · 离线语音识别（wenet pipeline）模型文件、格式、调用链（静态 II）
owner: w6
reviewer: ""
evidence: evidence/L6-03/manifest.json
unknowns:
  - "未执行受控 ASR 推理：无音频输入→转写输出样例，无 WER/准确率/延迟实测（深度止于 II 的原因）"
  - "4gram.bin 的 counts 语义按 KenLM 格式族推断（u64@0x6c 四元组），未用 kenlm 加载器验证；11558 个递增 u64 与 vocab 的对应关系未证"
  - "conf.json 引用但盘上缺失：TLG.fst、hotwords.txt、homophone/{py2homo,char2py,word2py}-20220114.tsv；运行时影响未实测"
  - "conf search_type=ctc，而 SoundRecord.log 打印 SearchType::kPrefixBeamSearch；生效搜索器与 do_rescore/do_decoder 的实际作用未知"
  - "SoundRecord.log 中两行 [FATL] empty file path 的触发源未知（推断与缺失的 decoder_subsampling l2r/r2l 目录或 wfst 文件有关）"
  - "日志 transformer-model-stats 的 num-heads=0、num-decoder-layers=2 与 npz decoder/r2l 结构的对应关系未逐项验证"
  - "cnn.onnx 在运行期是否被任何加载器使用未证（conf 与 libyasr2 字符串均未出现 cnn.onnx；日志只加载 cnnblock 的 ncnn）"
  - "NPZ 各张量 quantscale 数值的取整/舍入规则、i8 与 i16 的选择依据未知；未解码权重数组内容"
  - "KenLM 词表与 words.txt 11639 token 的映射（是否同序、<blank>/<unk>/<sos/eos> 处理）未知"
  - "在线 ASR 面（SetUseYDOnlineASR、speechasr.json、longspeechasr.json）仅做边界记录：协议/端点在 L7，未验证是否被实际启用；speechasr.json 凭据值已脱敏"
  - "无第二版本样本：模型版本差异未知；文件名日期 20220623 与 GIT_COMMIT da29b15 仅为字符串证据"
updated_at: 2026-12-16
---

# L6-03 ASR（rubric D · 模型与数据）

> 结论：离线 ASR 是一套 **wenet pipeline** 模型集，集中在 `/oem/YoudaoDictPen/output/asr/`：**7 个文件 / 75,516,315 B**。核心为 `model-weight.npz`（293 个 .npy、47,014,245 B 未压缩：encoder 12 层 + decoder 2 层 + r2l 重打分 + CTC 头，f32/i8/i16 混合逐张量量化）、`cnnblock/`（ncnn f32 两层卷积，权重与 `cnn.onnx` 的 Conv_0/Conv_2 字节一致）、`4gram.bin`（KenLM 二进制 v5）、`words.txt`（11,639 token，sosid/eosid=11638）与 `conf.json`。运行时唯一消费者是 `SoundRecord`（pid 780）经 `libyasr2.so` 的 `ydasroffline::*` API 装载；笔上 `SoundRecord.log` 记录到完整装载链与 `wenet input finished` 事件。未做受控输入/输出推理，**深度 II**。【确证：上述数字见 §3–§8 各证据条；未达 III 的理由见 §10】

**标注约定**：【确证】= 本轮只读命令、哈希、hexdump 或解析输出直接可见；【推断】= 由确证事实按格式/命名惯例推导、未实测；【未知】= 本检查范围内无直接证据。证据 ID 解析到 [manifest.json](../evidence/L6-03/manifest.json)，数据文件为 `recorded`，脚本为 `replay`。

## 1. 关键发现

1. **文件版图与完整性**：`output/asr/` 7 文件 75,516,315 B（cnnblock 2 文件 2,370,969 B）。`inventory.json` 的 sha256 与服务器解包树重算 sha256 **7/7 一致**，笔上 `/oem` 的 md5 与服务器 **7/7 一致**；`numbers.json` 已有 `l3_04_engine_data_dir_files.asr=7` 与本卡复算一致。【确证】（E-2d4efdfe5205、E-099bd1fad1ff）

2. **配置指向一个 12 层 wenet pipeline**：`conf.json` 2,302 B，`models` 仅 1 项 `wenet-quant-12elayers`（lang=cn、model_type=pipeline、output_interface_format=zhushou）；normalize/ctc/encoder/decoder 四者同指 `model-weight.npz`，`encoder_extra_cnn_model_rootdir=cnnblock`、`words_file=words.txt`；38 个 options 给出 layers=12、hdim=256、num_bins=80、sample_rate=16000、beam=4、sosid=eosid=11638、ctc_weight=0.5、do_lm=true、lm_type=ngram、lm_weight=0.5、lm_model_file=4gram.bin、do_rescore=true、do_decoder=true、decoder_subsampling=true。【确证】（E-1e210e300889）

3. **权重张量规格**：`model-weight.npz` 是 ZIP（store，293 个 `.npy`，47,014,245 B→文件 47,084,051 B，zip 开销 69,806 B）。dtype：`<f4` 6 项 / 2,371,968 B、`<i2` 57 项 / 20,735,104 B、`|i1` 230 项 / 23,907,173 B；**287 个张量的 per-tensor scale 以浮点数写在文件名 `*_quantscale_<v>.npy` 中**（min 1.54e-5，max 0.7094）。encoder 层号 0–11（12 层，200 项 / 27,688,448 B）、decoder 层号 0–1（含 r2l 镜像，89 项 / 16,333,422 B）、ctc 2 项 / 2,991,479 B、normalize 2 项 / 896 B。词表维 11639 出现在输出层 `[256,11639]` 与 embedding `[11639,256]`。【确证】（E-0444986cae49）

4. **cnnblock 与 cnn.onnx 同源**：`cnn.onnx` 是 PyTorch 1.7 导出的 ONNX（ir_version=6、opset 10）：4 node（Conv→Relu→Conv→Relu）、4 initializer（conv.0.weight [256,1,3,3] f32、conv.0.bias [256]、conv.2.weight [256,256,3,3] f32、conv.2.bias [256]），输入 `[batch,1,dim,80]`、输出 `[batch,channel,time_len,dim]`（均 f32）。`cnnblock/model.param`（401 B）声明 5 层 5 blob 的同构 ncnn 图；`model.model`（2,370,568 B）= 4 B flags(0) + Conv_0 权重 9216 B + bias 1024 B + 4 B 零填充 + Conv_2 权重 2,359,296 B + bias 1024 B，**两段权重/bias 与 ONNX initializer 逐字节相等**（592,640 个 f32）。【确证】（E-a1a33e737765、E-9f0bbc677631、E-2ad2fbfee129）

5. **4gram.bin 是 KenLM 二进制 v5**：magic `mmap lm http://kheafield.com/code format version 5\n\0`；偏移 0x58 的 u32=4（与“4gram”一致，推断为阶数）；0x6c 起 4 个 u64 = `[11559, 2512042, 2545736, 296226]`（推断为 1–4 元计数，和 5,365,563）；0x90 的 u64=11558，随后 0x98 起恰有 11558 个严格递增 u64（止于 0x169c8，推断为 SortedVocabulary 哈希段）。【确证：字节与递增长度；推断：字段语义】（E-6592e504e238）

6. **词表自洽**：`words.txt` 11,639 行、11,639 个唯一 token，id 严格 0…11638；`<blank>`=0、`<unk>`=1、`[zh]`=2、`[en]`=3、`<space>`=5 … `<sos/eos>`=11638，与 conf 的 sosid/eosid=11638 及 NPZ 输出层维度 11639 对齐；最长 token 17 B（UTF-8）。【确证】（E-998a617cd3f1）

7. **调用链（静态+设备日志）**：`SoundRecord`（374,864 B，sha256 `e3761cf9…`，46 条 NEEDED 含 libyasr2.so）DT_NEEDED `libyasr2.so` 并导入 12 个 `ydasroffline::` 符号；字符串含 `/oem/YoudaoDictPen/output/asr/`、`speechasr.json`、`longspeechasr.json`、`InitASR`、`ASRStart`。`libyasr2.so`（17,578,016 B，sha256 `1ea0f5db…`，18 个 `ydasroffline::` 导出）字符串含 `conf.json`、`LoadConf`、`InitASREngine`、`LoadNcnnModel`、`Loading ngram language model from {}` 等。笔上 `/userdata/applog/SoundRecord.log`（46,962 B）记录到 `Start LoadConf. /oem/.../asr/` → `Start InitASREngine.` → `success load model` → cnnblock `model.param/model.model` 加载 status=0 → `SearchType::kPrefixBeamSearch` → 载入 4gram → `End InitASREngine.` → `InitASR time_use = 1425`；进程 780 `/proc/780/maps` 映 libyasr2.so 4 段。【确证】（E-f149b43a59b6、E-6558e5d84214、E-099bd1fad1ff）

8. **39 个预设 .amr 不含 ASR 模型**：39 包合计 693,591,921 B，ZIP 条目名无 `.npz/.onnx/.fst/4gram/model-weight/hotword` 类模型文件；`model-weight.npz/cnn.onnx/4gram/wenet/TLG.fst/InitASR/ASRStart/libyasr2/asr_result` 等模型/加载标记内容命中 0（唯一 `4gram` 子串出现在 1 个 JS 字节码，非模型）。16 个包的 JS 字节码含 `asr`/`ASR` 原子（语音交互面）；34 个包的 .so 含构建期路径中的 `speechasr` 串（已脱敏，判为构建 RPATH 残留，非运行期配置引用）。已安装 38 个 app 目录下亦无 ASR 模型文件。模型统一在 `/oem` 只读树。【确证】（E-2dfe31e58b25、E-099bd1fad1ff）

9. **配置与运行时的差异（已登记为未知，不静默）**：conf `search_type=ctc` 但日志打印 `kPrefixBeamSearch`；conf `tlgfst_file=TLG.fst`、`query_context_file=hotwords.txt`、`do_homophone=false` 但引用 3 个 homophone TSV——**这些文件在 rootfs_x 全树均不存在**；日志出现 2 行 `[FATL] empty file path`。`do_hotwords=false` 可解释 hotwords 缺失不致命，wfst/homophone 与 FATL 的因果【未知】。【确证：字面与缺失；未知：因果】（E-1e210e300889、E-099bd1fad1ff）

## 2. 范围、边界与数据源

| 项 | 内容 | 置信 |
|---|---|---|
| 快照 | SNAP-2026-12-15；`inventory.json`（rootfs_x：4035 文件/1114 链接）+ 服务器解包树只读复核 | 【确证】 |
| 目录口径 | `oem/YoudaoDictPen/output/asr/` 下 t=file 7 个；`cnnblock/` 2 个；另记 `output/libs/libyasr2.so`、`output/SoundRecord`、`output/configs/speechasr/speechasr.json`（不计入 asr/ 7） | 【确证】 |
| 模型本体 | 只读文件字节、哈希、容器头、.npy 头、protobuf 结构、strings/readelf；**不发布模型权重** | 【确证】 |
| 笔上只读 | `/oem` 目录与 md5、`/proc/780/maps`、`/userdata`/`/userdisk` 顶层、38 个已安装 app 查找、`SoundRecord.log` 仅 loader 生命周期行（不取用户语音/转写内容） | 【确证】 |
| 预设包 | 39 个 .amr ZIP 条目名与解压内容标记扫描（E-2dfe31e58b25） | 【确证】 |
| 深度 | **II**：达到 D 类文件清单/哈希、格式头、张量规格、调用链；缺受控输入输出样例（见 §10） | 【确证·方法】 |

- 与 L3-04 的关系：`libyasr2.so` 的 ELF 元数据、13,414 已定义符号/605 未定义、18 个公开 API、静态并入 OpenSSL/KenLM/OpenFST/boost::asio 已在 L3-04 记录；本卡补**模型数据面**（文件/格式/张量/词表/配置）与**装载链日志**。两者数字一致（17,578,016 B；sha256 1ea0f5db…）。【确证】（E-f149b43a59b6；numbers.json `l3_04_lib_stats.yasr2`）
- 与 L5 应用面的边界：.amr 内 JS 对 `asr` 原子的引用属应用行为，本卡只做是否存在模型载荷的判定，不展开各 app 页面逻辑（见 L5 卡）。【确证】
- 与 L7 的边界：`speechasr.json`（`appKey`/`appSecret` 两字段，值已脱敏）与 `SetUseYDOnlineASR`/WebSocket 串属于在线 ASR 面，本卡只记录其存在与缺失（`longspeechasr.json` 不在盘）。【确证字面；协议归 L7】

## 3. 文件清单与哈希

全部取自 `inventory.json` 并与服务器重算 sha256 一致；完整条目见 E-2d4efdfe5205。【确证】

### 3.1 output/asr/（7 文件，75,516,315 B）

| 文件（相对 asr/） | 字节 | mode | sha256 |
|---|---:|---|---|
| cn6en4_common6_dictpen2_aladdin2_prune_0_00000001_pc_quantize_20220623.4gram.bin | 23,562,001 | 0o644 | 3c2b285ef0163974f3068497959d677aed8b7cc41cfbc28e4daeafc9b20be4a8 |
| cnn.onnx | 2,371,161 | 0o644 | 8d09d16313d94f6c779481edeabb01bc7850cfcb4fc66a7bdd904e8ee620ab6e |
| conf.json | 2,302 | 0o644 | 1e210e300889329ae3b009cc1aaadc2bcfe8ecb44fbdde0b3c7573bea71ddaa0 |
| model-weight.npz | 47,084,051 | 0o644 | 9af88bcd3377a47c4bf13b1ab1a8b92c128dbfd3a2286253735ea0bf747060d9 |
| words.txt | 125,831 | 0o644 | 6b4be0f6383e6a8718f8b2ccd4274aaca517d441edf3789886335e5fff6e2e7f |
| cnnblock/model.model | 2,370,568 | 0o644 | 2bd6bbb1f2215fb0ca25ba21ea3346dffdd287497fbe8b7f320a3b5aa9f6c048 |
| cnnblock/model.param | 401 | 0o644 | 1e7b818d87ec1ebce130f03c104277c83af326598747434beccbfc803588678b |

- 小计：`cnnblock/` 2 文件 2,370,969 B；其余 5 文件 73,145,346 B；合计 75,516,315 B。【确证】
- 笔上 md5（E-099bd1fad1ff）：4gram `56f1d5b2…`、onnx `518d2ce9…`、conf `b3cdb195…`、npz `01927d2d…`、words `cc4a1c0e…`、model.model `52a4f2f9…`、model.param `7dded648…`，与服务器 md5 全等（md5 仅作完整性交叉，主锚 sha256）。【确证】

### 3.2 相关库/配置（不计入 asr/ 7）

| 文件 | 字节 | mode | sha256 | 角色 |
|---|---:|---|---|---|
| oem/YoudaoDictPen/output/libs/libyasr2.so | 17,578,016 | 0o644 | 1ea0f5db6023d323b8d8ac9352f37e53ef4575f88623a58a386746fd211b0f27 | ASR 引擎（L3-04 八引擎之一） |
| oem/YoudaoDictPen/output/SoundRecord | 374,864 | 0o755 | e3761cf97cb94db8f1df071394a5d7c257ad47a0860c5d830ccb62354197f7c6 | 唯一 DT_NEEDED 消费者进程 |
| oem/YoudaoDictPen/output/configs/speechasr/speechasr.json | 79 | 0o644 | 1eb60e3bb7204e8fae416e44c9d42fcac6381f5ceab4e6b395d34b9747fe4b6a | 在线 ASR 凭据配置（值脱敏，E-31a3f0209f4f） |

## 4. conf.json 配置字段表

`conf.json` 2,302 B；顶层 `system`（3 键）、`models`（数组，1 项）。【确证】（E-1e210e300889、E-2ad2fbfee129）

### 4.1 system 与模型入口

| 字段 | 值 | 说明/置信 |
|---|---|---|
| system.am_thread_num | "3" | 线程数（字符串型数字）；与日志 `num threads for device` 串对应【推断】 |
| system.log_level | "info" | 日志级别 |
| system.options | [] | 空 |
| models[0].name | wenet-quant-12elayers | 模型名（12 层 wenet、量化）；与 npz 12 层 encoder 对齐【确证】 |
| models[0].lang | cn | 语言标记（词表含 `[zh]`/`[en]`）【确证】 |
| models[0].model_type | pipeline | wenet PipelineModel（libyasr2 含 `wenet::PipelineModel`/各 Block 类名）【确证】 |
| models[0].normalize_model_file | model-weight.npz | CMVN 归一化参数文件 |
| models[0].ctc_model_file | model-weight.npz | CTC 头文件（同 NPZ） |
| models[0].encoder_model_file | model-weight.npz | encoder 权重（同 NPZ） |
| models[0].decoder_model_file | model-weight.npz | decoder 权重（同 NPZ） |
| models[0].encoder_extra_cnn_model_rootdir | cnnblock | 额外 CNN 子采样目录（model.param + model.model）【确证 conf+日志】 |
| models[0].words_file | words.txt | 符号表 |
| models[0].output_interface_format | zhushou | 输出接口格式串（语义未验证）【未知】 |

### 4.2 options（38 项，全部为字符串键值）【确证：键与值字面，E-1e210e300889】

| n | v | 说明/置信 |
|---|---|---|
| quant | true | 启用重量化推理；与 NPZ i8/i16 一致【确证】 |
| beam | 4 | 解码 beam 宽 |
| layers | 12 | encoder 层数；NPZ encoder layer_0..11、日志 num-encoder-layers=12 一致【确证】 |
| right_chunk_size | 0 | 流式右上下文块（0=不使用右块）【推断】 |
| hdim | 256 | 隐层维；NPZ 全为 256 维【确证】 |
| sosid / eosid | 11638 / 11638 | 起止符号 id = words.txt `<sos/eos>`【确证】 |
| ctc_weight | 0.5 | CTC 权重（解码重打分，推断） |
| num_bins | 80 | fbank 频段数；NPZ normalize/mean 长 80、ONNX 末维 80 一致【确证】 |
| sample_rate | 16000 | 采样率（Hz）【推断单位】 |
| feat_left_ctx | 3 | 左侧上下文块数（推断） |
| feat_chunk_size | 64 | 特征块大小（推断） |
| encoder_use_extra_cnn_model | true | 使用 cnnblock 额外 CNN；日志确认加载【确证】 |
| search_type | ctc | 配置为 ctc；日志实际打印 kPrefixBeamSearch（差异见 §1.9）【确证字面】 |
| tlgfst_file | TLG.fst | **盘上不存在**【确证缺失】 |
| do_rescore | true | 启用重打分；NPZ 有 decoder 与 r2l 结构【确证结构/推断语义】 |
| do_decoder | true | 启用 decoder；NPZ 有 decoder/r2l【确证结构/推断语义】 |
| do_hotwords | false | 关闭热词；故 hotwords.txt 缺失可容忍（推断） |
| query_context_file | hotwords.txt | **盘上不存在**（因 do_hotwords=false 未被加载，推断） |
| clear_every_endpoint | true | 每个端点清空状态（推断） |
| ffn_active_fun | gelu | encoder FFN 激活（推断：语义由选项名给出） |
| decoder_ffn_active_fun | relu | decoder FFN 激活（推断） |
| decoder_subsampling | true | decoder 使用 subsampling（对应 NPZ decoder/subsample/out 权重）【确证结构】 |
| do_lm | true | 启用语言模型；日志“Loading ngram language model from …4gram.bin”【确证】 |
| lm_type | ngram | N-gram（KenLM）LM【确证】 |
| lm_model_file | cn6en4_…20220623.4gram.bin | 即 asr/4gram.bin 文件名【确证】 |
| lstm_lm_layers / lstm_lm_hidden | 1 / 384 | RNNLM 参数；lm_type=ngram 下是否使用【未知】 |
| use_lm_interval | 4 | LM 使用间隔（推断） |
| lm_weight | 0.5 | LM 权重；libyasr2 对应报错串写 “rnnlm_weight option not exist.” |
| length_bonus_weight | 2.0 | 长度奖励权重（推断） |
| force_ep_utt_ms | 8000 | 强制端点（整句上限）ms |
| force_ep_tail_sil_ms | 3000 | 强制端点尾静音 ms |
| normal_ep_tail_sil_ms | 3000 | 普通端点尾静音 ms |
| do_homophone | false | 关闭同音词；3 个 TSV 未在盘（推断不加载） |
| pinyin2homophone_file / char2pinyin_file / word2pinyin_file | homophone/{py2homo,char2py,word2py}-20220114.tsv | **盘上均不存在**；homophone/ 目录在整个 rootfs_x 无命中【确证缺失】 |

> 表内 n/v 均为 conf.json 字面【确证】；说明列未标【确证】的语义均为按选项名/libyasr2 报错串的【推断】，其实际生效行为【未知】。

- conf.json 中引用的文件名（model-weight.npz、words.txt、cnnblock、4gram、TLG.fst 等）与 `libyasr2.so` 字符串中的键名集合一致（E-f149b43a59b6 含 `encoder_extra_cnn_model_rootdir`、`tlgfst_file`、`lm_model_file`、`tlgfst_file file not exist.` 等）；**模型文件名本身不在 libyasr2.so 中硬编码**（`model-weight.npz`/`4gram`/`cnnblock`/`words.txt` 在该 ELF 字符串命中 0）。【确证】

## 5. model-weight.npz：容器格式与张量规格

### 5.1 容器与浮点头

- ZIP（`compress_type=0` store，不压缩），293 个成员全部为 `.npy`；成员 payload 合计 47,014,245 B，文件 47,084,051 B → ZIP 目录/填充开销 69,806 B。【确证】（E-0444986cae49）
- 每个 `.npy` 为 NumPy v1.0（`93 4e 55 4d 50 59 01 00`，header 小端 `<H` 长度），`fortran_order=False`；可读头示例如 `{'descr': '<f4', 'fortran_order': False, 'shape': (80,)}`。【确证】（E-2ad2fbfee129）

### 5.2 dtype 与分组汇总【确证】

| 维度 | 统计 |
|---|---|
| 成员数 | 293（zip entries 293） |
| dtype 计数 | `<f4` 6；`<i2` 57；`|i1` 230 |
| dtype 字节 | f32 2,371,968；i16 20,735,104；i8 23,907,173 |
| 顶层分组（项/字节） | normalize 2/896；encoder 200/27,688,448；decoder 89/16,333,422；ctc 2/2,991,479 |
| 形状种数 | 13 |
| quantscale 文件名个数 | 287（=293−6 f32）；min 1.5397e-5；max 0.7094017 |
| 层号 | encoder layer_0..11（12 层）；decoder layer_0..1 与 decoder/r2l/layer_0..1 |

- f32 6 项（无 quantscale）：`normalize/mean [80]`、`normalize/istd [80]`、`encoder/embed/conv/0/weight [256,1,3,3]`、`.../bias [256]`、`encoder/embed/conv/2/weight [256,256,3,3]`、`.../bias [256]`。**这 4 个 conv 张量与 cnnblock/model.model、cnn.onnx initializer 是同一组卷积权重**（见 §6）。【确证】

### 5.3 形状分布（13 种，全部列出）【确证：E-0444986cae49】

| shape | 项数 | 代表张量 |
|---|---:|---|
| [256, 256] | 72 | encoder/decoder 各层 self_attn/src_attn 的 linear_q/k/v/out |
| [256] | 162 | 各 bias / norm 权重 |
| [256, 2048] | 15 | feed_forward/w_1 weight |
| [2048, 256] | 15 | feed_forward/w_2 weight |
| [2048] | 15 | feed_forward 的 bias |
| [256, 11639] | 3 | decoder/output_layer、decoder/r2l/output_layer、ctc/ctc_lo 的 weight |
| [11639] | 3 | 上述 3 个输出层 bias |
| [80] | 2 | normalize mean/istd |
| [1024, 256] | 2 | decoder/subsample/out、decoder/r2l/subsample/out |
| [256, 1, 3, 3] | 1 | encoder/embed/conv/0/weight（f32） |
| [256, 256, 3, 3] | 1 | encoder/embed/conv/2/weight（f32） |
| [4864, 256] | 1 | encoder/embed/out/0/weight（i16） |
| [11639, 256] | 1 | decoder/embed/0/weight（i8） |

### 5.4 量化/精度

- 权重为**混合精度整数**：i8（`|i1`）230 项、i16（`<i2>`）57 项、f32 6 项；同一角色在不同层 dtype 不同（如 encoder `feed_forward/w_1/weight`：10 层 i8 + 2 层 i16；`self_attn/linear_out/weight`：9 层 i8 + 3 层 i16），说明位宽按张量选择而非全局统一。【确证】
- 每个量化张量带一个标量 scale，直接编码在文件名里：`..._quantscale_<float>.npy`（287 项；范围 1.54e-5…0.7094）；NPZ 内未见独立 scale 数组。【确证文件名与条目；推断加载器按文件名解析 scale】
- 三个 11639 类输出层（decoder、decoder/r2l、ctc/ctc_lo）均为 i8、weight `[256,11639]`、bias `[11639]`，scale 分别约 0.0566/0.0248、0.0801/0.0212、0.0926/0.1227。【确证】
- **未**解码任何权重数组值、未执行反量化/推理；精度损失、是否对称量化、零点处理【未知】。【确证：仅元数据】

### 5.5 张量层面尚未解出的项【未知】

- 每个 block 的完整计算图（mask、相对位置编码、conv subsampling 核参数等）未由 .npy 名称单独给出；encoder conv 仅见 conv/0、conv/2（两层 3×3 stride 2，由 ONNX/ncnn 可证），decoder 侧 subsample/out 的具体算子未在 NPZ 中体现。
- 无输入/输出样例（无音频→转写），无注意力头数/位置编码/归一化 eps 的确证来源。

## 6. cnnblock 与 cnn.onnx（额外 CNN / 编码器前端）

### 6.1 cnn.onnx（PyTorch 导出）【确证】（E-a1a33e737765）

| 项 | 值 |
|---|---|
| 文件 | cnn.onnx，2,371,161 B，sha256 8d09d163… |
| 模型元数据 | ir_version=6；producer=pytorch 1.7；opset_import=10（默认 domain） |
| graph | name=`torch-jit-export`；nodes 4；initializers 4；inputs 1；outputs 1 |
| 输入 | `input`：elem_type=1（FLOAT）；shape `[batch, 1, dim, 80]`（batch/dim 为符号维） |
| 输出 | `output`：elem_type=1（FLOAT）；shape `[batch, channel, time_len, dim]` |
| initializer 1 | `conv.0.weight`：dims [256,1,3,3]，FLOAT，raw 9,216 B |
| initializer 2 | `conv.0.bias`：dims [256]，FLOAT，raw 1,024 B |
| initializer 3 | `conv.2.weight`：dims [256,256,3,3]，FLOAT，raw 2,359,296 B |
| initializer 4 | `conv.2.bias`：dims [256]，FLOAT，raw 1,024 B |
| node 1 | Conv `Conv_0`：input+conv.0.weight+conv.0.bias → 5；attrs dilations [1,1]、group=1、kernel_shape [3,3]、pads [0,0,0,0]、strides [2,2] |
| node 2 | Relu `Relu_1`：5 → 6 |
| node 3 | Conv `Conv_2`：6+conv.2.weight+conv.2.bias → 7；attrs 同上（dilations [1,1]、group=1、kernel [3,3]、pads 0、strides [2,2]） |
| node 4 | Relu `Relu_3`：7 → output |

- 【推断】输入 `[batch,1,dim,80]` 对应“80 维 fbank 特征、单通道、时间维 dim”，两次 3×3 stride-2 卷积把时间维压缩为 1/4（即 wenet encoder 的 4x subsampling，与 NPZ `encoder/embed/conv/0,2` 对应）。未运行 shape 推导验证。

### 6.2 cnnblock/model.param 与 model.model（ncnn f32）【确证】（E-9f0bbc677631、E-2ad2fbfee129）

`model.param`（401 B，逐行）：
```
7767517
5 5
Input            input                    0 1 input
Convolution      Conv_0                   1 1 input 5 0=256 1=3 11=3 2=1 12=1 3=2 13=2 4=0 14=0 15=0 16=0 5=1 6=2304
ReLU             Relu_1                   1 1 5 6
Convolution      Conv_2                   1 1 6 7 0=256 1=3 11=3 2=1 12=1 3=2 13=2 4=0 14=0 15=0 16=0 5=1 6=589824
ReLU             Relu_3                   1 1 7 output
```

| 项 | 值 | 置信 |
|---|---|---|
| 层数/blob 数 | 5 层 / 5 blob（input,5,6,7,output） | 【确证】 |
| 卷积 1 | 256 输出、3×3、dilation 1、stride 2、pad 0、输入通道 1（2304=256×1×3×3） | 【确证参数；通道推断】 |
| 卷积 2 | 256 输出、3×3、stride 2、pad 0、输入通道 256（589824=256×256×3×3） | 【确证参数；通道推断】 |
| model.model 字节 | 2,370,568 B；sha256 2bd6bbb1… | 【确证】 |
| 布局 | 4 B flags（u32=0，f32 模式）→ Conv_0 weight 9,216 B + bias 1,024 B → 4 B 零填充（偏移 10244..10247）→ Conv_2 weight 2,359,296 B + bias 1,024 B | 【确证字节匹配】 |
| 与 ONNX 关系 | conv.0.weight/bias 在偏移 4、conv.2.weight/bias 在偏移 10248 起与 ONNX raw_data **逐字节相等** | 【确证】 |
| f32 统计 | 592,640 个 f32；范围 [−70.4949, 5.3056]；恰 1 个 0；最小非零绝对值 6.85e-8 | 【确证：按布局解析】 |

- 【推断】`cnn.onnx` 是导出/参考源，运行期不加载它：`conf.json` 用 `encoder_extra_cnn_model_rootdir=cnnblock`，`libyasr2.so` 字符串无 `cnn.onnx`，`SoundRecord.log` 只出现 cnnblock 的 `model.param`/`model.model`。是否还有其它离线验证工具使用 cnn.onnx【未知】。
- 【推断】4 B 零填充用于使 Conv_2 权重 8 字节对齐（4→10244→10248）；ncnn 二进制布局语义未用 ncnn 加载器验证。

## 7. 语言模型 4gram.bin 与词表 words.txt

### 7.1 4gram.bin（KenLM 二进制）【确证：字节；推断：字段语义】（E-6592e504e238）

| 偏移/长度 | 观察 | 说明 |
|---|---|---|
| 文件 | 23,562,001 B；sha256 3c2b285e… | 文件名含 `cn6en4_common6_dictpen2_aladdin2_prune_0_00000001_pc_quantize_20220623` |
| 0x00..0x34 | `mmap lm http://kheafield.com/code format version 5\n\x00\x00` | KenLM 二进制 v5 magic |
| 0x38..0x68 | u32 序列：0, 0x3f800000, 0xbf000000, 1, 0xffffffff, 0, 1, 0, **4**, 0x3fc00000, **5**, 1, 1；f32@0x3c=1.0、@0x40=-0.5 | 头部字段；0x58 的 4 与阶数一致（推断） |
| 0x6c..0x8b | 4 个 u64：11559、2512042、2545736、296226 | 推断为 1/2/3/4-gram 计数；和 5,365,563 |
| 0x90 | u64 11558 | 推断为 LM 词表大小/哈希数 |
| 0x98..0x169c7 | 恰 11558 个严格递增 u64（8 B 对齐） | 推断为 SortedVocabulary 哈希段；与 0x90 数值相等 |
| 0x169c8 起 | 8 B 零 + `0208 0800…` + 浮点数据段 | 后续概率/回退段结构未解码【未知】 |

- `SoundRecord.log` 行 116 直接记录 `Loading ngram language model from /oem/YoudaoDictPen/output/asr/<该文件>`，与 conf `do_lm=true`、`lm_type=ngram` 相互印证。【确证】（E-099bd1fad1ff）
- `words.txt` 11,639 个 token 与 LM 的 11,558/11,559 不等：LM 词表如何映射到 words.txt id（是否跳过 `<blank>`/特殊符号/是否同序）【未知】；未用 KenLM 加载器验证计数语义。【确证：数值不等；未知：映射】

### 7.2 words.txt【确证】（E-998a617cd3f1）

| 项 | 值 |
|---|---|
| 字节 / sha256 | 125,831 B / 6b4be0f6… |
| 行数 / 唯一 token | 11,639 / 11,639（0 个坏行） |
| id 连续性 | 严格 0..11638（`ids_sequential_0_to_11638=true`） |
| 特殊/边界 token | 0 `<blank>`、1 `<unk>`、2 `[zh]`、3 `[en]`、4 `'`、5 `<space>`、6 `a` … 11634 `龙`、11635 `龚`、11636 `龛`、11637 `龟`、11638 `<sos/eos>` |
| 最长 token（UTF-8） | 17 B |
| 文件编码 | UTF-8，`token<TAB>id` |

- 与 conf `sosid=eosid=11638` 一致；与 NPZ 三个输出层 `11639` 维一致。【确证】

## 8. 调用链与库

### 8.1 libyasr2.so 导出（18 个 `ydasroffline::`，来自 L3-04 dynsym + 本轮复核）

【确证】（E-f149b43a59b6）—— 18 行全部地址/大小见证据文件；“导入”列指 SoundRecord 是否在 dynsym 导入（E-6558e5d84214）。

| API（demangle） | addr | size | SoundRecord 导入 |
|---|---|---:|---|
| InitASR(std::string) | 0x37d2a0 | 380 | ✓ |
| InitASREngine(std::string) | 0x37b2f8 | 8104 | — |
| LoadConf(std::string) | 0x379be4 | 3468 | — |
| InitMem() | 0x3777d4 | 504 | — |
| ASRStart(std::string) | 0x37ac3c | 792 | ✓ |
| ASREnd() | 0x378f44 | 424 | ✓ |
| ASRReleaseAll() | 0x3790ec | 1240 | ✓ |
| AcceptWaveform(short const*, int) | 0x37a970 | 704 | — |
| AcceptWaveform(char const*, int) | 0x37ac30 | 12 | ✓ |
| WaitASREnd(int) | 0x3769b8 | 532 | ✓ |
| ClearWavformBuffer() | 0x376f80 | 64 | ✓ |
| SetCommandWords(std::vector<std::string>) | 0x377db8 | 264 | — |
| ResetCommandWords() | 0x377ec0 | 252 | — |
| SetSuccessCallback(std::function<void(std::string)>) | 0x377718 | 188 | ✓ |
| SetErrorCallback(std::function<void(std::string)>) | 0x37765c | 188 | ✓ |
| SetUseYDOnlineASR(std::string,std::string,std::string,bool) | 0x377be8 | 464 | ✓ |
| SetHeadSilenceLenForForceDisconnect(std::string,int) | 0x3795c4 | 260 | ✓ |
| SetTailSilenceLenForForceDisconnect(std::string,int) | 0x3796c8 | 260 | ✓ |

- 未被 SoundRecord 导入的 6 个：`InitASREngine`、`LoadConf`、`InitMem`、`AcceptWaveform(short const*,int)`、`SetCommandWords`、`ResetCommandWords`；【推断】由 `InitASR`/`ASRStart` 内部调用（或其它未定位入口），未反汇编证实。【确证：导入集合；推断：内部调用】
- libyasr2.so 依赖面（本轮）：NEEDED 7 条 = libgomp.so.1、libz.so.1、libstdc++.so.6、libm.so.6、libgcc_s.so.1、libc.so.6、ld-linux-aarch64.so.1；SONAME libyasr2.so；BIND_NOW。OpenSSL/KenLM/OpenFST/boost 为静态并入（L3-04）。【确证】（E-f149b43a59b6）
- 关键字符串（脱敏摘录）：`conf.json`、`Start LoadConf.`、`conf file not exist.`、`models`、`am_thread_num`、`model_type`、`output_interface_format`、`normalize_model_file`、`encoder_model_file`、`decoder_model_file`、`ctc_model_file`、`words_file`、`encoder_extra_cnn_model_rootdir`、`Start InitASREngine.`、`End InitASREngine.`、`tlgfst_file`、`tlgfst_file file not exist.`、`lm_model_file`、`lm_type`、`do_lm`、`lm_weight`、`SearchType::kPrefixBeamSearch`、`Online ASR ASREnd`、`LoadNcnnModel: load {}`、`LoadNcnnParam`、`success load model`、`wenet input finished`、`GIT_COMMIT`/`da29b15`、`VERSION`、`zhushou`、`wenet::PipelineModel`/`WenetEncoderBlock`/`WenetDecoderBlock`/`NgramLMScorer`/`CtcPrefixBeamSearch`/`CTCWfstBeamSearcher` 等。构建源码路径串已剔除（E-f149b43a59b6 仅保留暴露它们的计数）。【确证】
- 【推断】配置解析: `InitASR(<dir>)` → `LoadConf(<dir>/conf.json)`（`LoadConf` 串 + 日志 `Start LoadConf. /oem/.../asr/`）→ `InitASREngine` 读取 models[0] 的 4 个 model-weight.npz 映射（normalize/ctc/encoder/decoder）、cnnblock、words.txt、4gram；`ASRStart(lang)` 按 lang 选 `feature_pipeline_map[now_lang]`/`wenet_decoder_map[now_lang]`（库内错误串）。【确证串/日志；推断绑定细节】

### 8.2 SoundRecord（消费者进程）【确证】（E-6558e5d84214、E-099bd1fad1ff）

- 374,864 B / 0o755；NEEDED 46 条，其中含 `libyasr2.so`、`libyoudao_afe_lim.so`（18,520 B）、`libbf.so`（55,488 B）、`libssl.so.1.1`、`libcrypto.so.1.1`、`libyddal_base*.so`、ffmpeg 系（avdevice/avformat/avfilter/avcodec/swresample/avutil 58/58/7/58/3/56）等。【确证】
- 导入 12 个 `ydasroffline::`（上表 ✓）：InitASR、ASRStart、ASREnd、AcceptWaveform(char const*,int)、WaitASREnd、ASRReleaseAll、ClearWavformBuffer、SetSuccessCallback、SetErrorCallback、SetUseYDOnlineASR、SetHeadSilenceLenForForceDisconnect、SetTailSilenceLenForForceDisconnect；与 L3-04 的 12 符号一致。【确证】
- 相关字符串：`/oem/YoudaoDictPen/output/asr/`、`/oem/YoudaoDictPen/output/configs/speechasr/speechasr.json`、`.../longspeechasr.json`、`SpeechNLP.txt`、`speechasr.jsonParse failed`、`longspeechasr.json read failed`、`libyasr2.so`、`InitASR`、`ASRStart`、`setUseYDOnlineASR`、以及 `YSpeechAsr*/YSpeechLongAsr/YSpeechShortAsr/YSpeechAsrTrans` 等类名（源码路径不录）。`SpeechNLP.txt`、`longspeechasr.json` 在 rootfs_x 均不存在；`SoundRecord.log` 行 45 有 `longspeechasr.json read failed`（WARN，22:22:53）。【确证】
- 进程事实：笔上 pid 780（`/proc/780/comm`=`main`，命令行 `/oem/YoudaoDictPen/output/SoundRecord`）`/proc/780/maps` 映 libyasr2.so 4 段（r-xp/---p/r--p/rw-p），VmRSS 76,616 kB（整进程，非 ASR 专用）。【确证】（E-099bd1fad1ff）

### 8.3 设备日志（SoundRecord.log，2026-12-15 记录）【确证】（E-099bd1fad1ff）

```
[INFO] 2026-12-15 14:46:05 Start LoadConf. /oem/YoudaoDictPen/output/asr/
[INFO] 2026-12-15 14:46:05 End LoadConf.
[INFO] 2026-12-15 14:46:05 End InitMem.
[INFO] 2026-12-15 14:46:05 Start InitASREngine.
[INFO] transformer-model-stats={model-type=t2t, num-encoder-layers=12, num-decoder-layers=2, num-heads=0, attention-type=dot_product}
[INFO] ... attn_t::mutihead_attention / mt_t::espnet_transformer
[INFO] success load model
[INFO] ... WenetEncoderBlock InitSubsamplingModel /oem/YoudaoDictPen/output/asr/cnnblock
[INFO] ... LoadNcnnParam: load /oem/YoudaoDictPen/output/asr/cnnblock/model.param
[INFO] ... load_ncnn_param.status = 0
[INFO] ... LoadNcnnModel: load /oem/YoudaoDictPen/output/asr/cnnblock/model.model
[INFO] ... load_ncnn_model.status = 0
[INFO] ... success encode_block->InitSubsamplingModel()
[INFO] ... WenetDecoderBlock InitSubsamplingModel /oem/YoudaoDictPen/output/asr/
[INFO] ... success decode_block->InitSubsamplingModel()
[FATL] ... empty file path
[FATL] ... empty file path
[INFO] ... SearchType::kPrefixBeamSearch
[INFO] ... Loading ngram language model from /oem/YoudaoDictPen/output/asr/<4gram 文件名>
[INFO] ... start decode_thread_func
[INFO] ... decode_ready=false
[INFO] ... accept_sample_ready=false
[INFO] ... End InitASREngine.
[INFO] ... InitASR time_use = 1425
```

- 同一日志计数：`wenet input finished`×5、`ASRStart`×2、`ASREnd`×10、`InitASR time_use`×1（E-099bd1fad1ff 的计数段）。【确证】——仅证明模型被加载且发生过解码事件，**不构成受控输入/输出样例**。
- `InitASR time_use = 1425` 推断单位为 ms（日志 14:46:05→14:46:06 跨秒，量级吻合）；非实测计时的正式口径。【推断】
- 【未知】`num-heads=0`：与 attention-type=dot_product、mutihead_attention 串并存的含义未解（可能该字段在该 wenet 版本中不填充）。

### 8.4 静态调用链（箭头=依赖/接口/配置存在，不代表逐调用实测）

```
笔上 miniapp / 其它服务（IPC / 音频前端）
  └─ SoundRecord (374,864 B; pid 780; 46 NEEDED 含 libyasr2.so)
       │  导入 12 个 ydasroffline:: 符号；字符串 /oem/YoudaoDictPen/output/asr/
       │  在线面：speechasr.json（appKey/appSecret，值脱敏）、longspeechasr.json（缺失）
       ▼
     libyasr2.so (17,578,016 B; 18 个 ydasroffline:: 导出; 静态并入 OpenSSL/KenLM/OpenFST/boost)
       ├─ InitASR(dir) → LoadConf(dir/conf.json) → InitMem → InitASREngine
       │     ├─ conf models[0] = wenet-quant-12elayers / pipeline
       │     ├─ model-weight.npz (293 npy: encoder 12L, decoder 2L + r2l, CTC 头; f32/i8/i16)
       │     ├─ cnnblock/model.param + model.model (2 层 3x3 s2 ncnn f32)  ← 日志确认加载
       │     ├─ words.txt (11,639 token, sos/eos 11638)                     ← conf
       │     └─ 4gram.bin (KenLM v5, order 4, 计数 [11559,2512042,2545736,296226]) ← 日志确认加载
       ├─ ASRStart(lang) → AcceptWaveform(char const*, int) → WaitASREnd / ASREnd
       └─ 在线：SetUseYDOnlineASR(...) + WebSocket/websocketpp（协议归 L7）
```

- 配置引用但缺失项：`TLG.fst`、`hotwords.txt`、`homophone/{py2homo,char2py,word2py}-20220114.tsv`、`decoder_subsampling_{l2r,r2l}_model_rootdir`（conf 未给出且 rootfs 未见对应目录）——对加载的影响除日志两行 FATL 外【未知】。【确证缺失；未知影响】

## 9. 版本、来源与精度

| 项 | 证据 | 置信 |
|---|---|---|
| 4gram 模型文件名日期 | `..._pc_quantize_20220623` | 【确证字面】；实际训练/量化日期【未知】 |
| libyasr2 版本串 | `GIT_COMMIT`、`da29b15`、`VERSION` 字符串；静态并入 KenLM/KenLM-quantize 与 OpenFST 1.6.5 路径串（路径已脱敏，版本采纳自构建串） | 【确证串存在；版本含义推断】 |
| 引擎文件 | libyasr2.so 17,578,016 B；sha256 1ea0f5db…；与 L3-04 一致 | 【确证】 |
| NPZ 精度 | f32 6 / i16 57 / i8 230；逐张量标量 scale 写于文件名 | 【确证元数据】 |
| cnnblock 精度 | float32（ncnn flags=0；与 ONNX f32 权重逐字节一致） | 【确证】 |
| 语言模型精度 | 文件名含 `quantize`；KenLM `QuantTrieModel`/`SeparatelyQuantize` 符号存在（L3-04）；4gram 具体量化位宽未解 | 【确证串；位宽未知】 |
| 第二版本对照 | 无 | 【未知】 |

- 【推断】整体推理路径为 CPU（libyasr2 静态并入 OpenMP libgomp、无 librknnrt 依赖、NPZ 为 NumPy 数组）；本卡未见 ASR 专用 NPU .rknn 文件。是否启用 NPU【未知】。

## 10. 未确认清单

| id | 未确认项 | 现状 | 需要的证据 |
|---|---|---|---|
| U1 | 输入/输出样例与质量 | 未运行推理；仅日志有 5 行 `wenet input finished` | 受控音频→转写对比、耗时/内存、RTF |
| U2 | 4gram 头字段语义 | 读出 magic/order=4/u64 计数/11558 递增哈希 | kenlm 加载器验证或读 build_binary 对齐源码 |
| U3 | LM 词表与 words.txt 的映射 | 11,558/11,559 vs 11,639 数值不等 | 运行期词表 dump 或反汇编 symbol table 构建 |
| U4 | TLG.fst/hotwords/homophone 缺失的实际影响 | 盘上均无；do_hotwords=false、do_homophone=false | 反汇编 InitASREngine 分支逻辑或补文件对照实验 |
| U5 | search_type=ctc vs 运行 kPrefixBeamSearch | 两处字面矛盾 | 反汇编 search_type 选项分派 |
| U6 | 2 行 `[FATL] empty file path` 触发源 | 与缺失 wfst/子采样目录相关（推断） | 反汇编对应日志点 |
| U7 | cnn.onnx 是否运行期使用 | conf/字符串无引用，日志只加载 cnnblock | 运行期 openat 追踪或确认仅离线参考 |
| U8 | quantscale 的取整/加载解析规则 | 仅见文件名与数值范围 | 反汇编 WenetModelWeight 读取路径或 npy 加载器 |
| U9 | 量化位宽选择与精度损失 | i8/i16 混合，未反量化 | 反量化对照 fp32 权重/精度评测 |
| U10 | num-heads=0、num-decoder-layers=2 与 r2l 的关系 | 日志与 NPZ 结构并存 | wenet 版本源码/加载日志更详细字段 |
| U11 | 在线 ASR 链路与 speechasr.json 使用方式 | 仅存在性与 API/串；longspeechasr.json 缺失 | L7 桶协议/抓包；SoundRecord 反汇编 |
| U12 | 版本差异（无第二版本） | 单一固件样本 | 另一固件版本的 asr/ 与 libyasr2.so 对照 |

覆盖说明：本检查覆盖 rootfs_x `output/asr/` 全部 7 文件（sha256/头/结构/配置/词表/语言模型头）、`libyasr2.so` 与 `SoundRecord` 的 ELF/字符串/导入面、39 个预设 .amr 的 ZIP 条目与内容标记、笔上 `/oem/asr` md5、`/proc/780/maps`、`SoundRecord.log` loader 生命周期与事件计数、`/userdata` 与 38 个已安装 app 的模型文件查找。未覆盖：实际推理、权重反量化、在线 ASR 协议、`cnn.onnx` 的其它消费者、第二版本。以上 unknowns 非空。

## 11. Proposal（不改单一事实源）

Proposal: numbers.json 新增 `l6_03_asr_dir_files=7`、`l6_03_asr_dir_bytes=75516315`、`l6_03_asr_cnnblock_files=2`、`l6_03_asr_cnnblock_bytes=2370969`（source: evidence/L6-03/01_inventory.txt；method: inventory.json t=file 路径前缀过滤计数/求和；snapshot: SNAP-2026-12-15；与现有 `l3_04_engine_data_dir_files.asr=7` 一致，建议保留旧键不改值）。
Proposal: numbers.json 新增 `l6_03_libyasr2_bytes=17578016`、`l6_03_libyasr2_sha256="1ea0f5db6023d323b8d8ac9352f37e53ef4575f88623a58a386746fd211b0f27"`、`l6_03_soundrecord_bytes=374864`、`l6_03_yasr2_public_api=18`、`l6_03_soundrecord_imported_yasr2=12`（source: 01_inventory.txt、10_libyasr2_strings.txt、11_soundrecord_probe.txt、evidence/L3-04/dynsym_yasr2.tsv；与 `l3_04_lib_stats.yasr2.size` 一致）。
Proposal: numbers.json 新增 `l6_03_conf_options=38`、`l6_03_npz_entries=293`、`l6_03_npz_uncompressed_bytes=47014245`、`l6_03_npz_dtype_hist={"f32":6,"i16":57,"i8":230}`、`l6_03_npz_encoder_layers=12`、`l6_03_npz_decoder_layers=2`、`l6_03_npz_quantscale_tensors=287`（source: 02_conf.json、05_npz_structure.json；method: 逐 .npy 头解析/计数）。
Proposal: numbers.json 新增 `l6_03_words_tokens=11639`、`l6_03_words_last_id=11638`、`l6_03_sosid=11638`、`l6_03_eosid=11638`、`l6_03_num_bins=80`、`l6_03_sample_rate=16000`、`l6_03_hdim=256`、`l6_03_beam=4`（source: 09_words_txt.txt、02_conf.json）。
Proposal: numbers.json 新增 `l6_03_onnx_nodes=4`、`l6_03_onnx_initializers=4`、`l6_03_onnx_bytes=2371161`、`l6_03_ncnn_param_bytes=401`、`l6_03_ncnn_model_bytes=2370568`、`l6_03_ncnn_weights_f32=592640`、`l6_03_ncnn_conv2_offset=10248`（source: 06_onnx_graph.json、07_ncnn_model.json；口径：ONNX 自写 protobuf 解析；ncnn 权重按布局解析并与 ONNX raw_data 逐字节匹配）。
Proposal: numbers.json 新增 `l6_03_kenlm_counts=[11559,2512042,2545736,296226]`、`l6_03_kenlm_vocab_hashes=11558`、`l6_03_kenlm_order=4`（source: 08_kenlm_header.txt；口径注记：字节偏移 u64@0x6c/0x90，字段语义按 KenLM 格式族推断，未经加载器验证；integrated editor 可采用 `l6_03_kenlm_counts_inferred` 命名）。
Proposal: numbers.json 新增 `l6_03_amr_presets_scanned=39`、`l6_03_amr_asr_model_files=0`、`l6_03_amr_js_asr_marker_packages=16`（source: 13_amr_scan_summary.json；method: 39 个预设 .amr 的 zipfile 条目名/内容标记扫描）。
Proposal: conflicts.md 不新增条目（本卡未发现与其他卡数值相抵；卡内 `TLG.fst/hotwords/homophone 缺失` 与 `search_type=ctc vs kPrefixBeamSearch` 已登记为本卡 unknowns，属于同卡配置/运行差异；如需单列请整合编辑裁定）。
Proposal: glossary.md 可记术语别名（可选）：`wenet pipeline`（本卡 `models[0].model_type=pipeline`、`name=wenet-quant-12elayers`）、`speechasr.json`（在线 ASR 凭据配置，值不公开）。

## 12. 证据索引（Tier 1，解析到 manifest.json）

| E ID | 文件（相对 evidence/L6-03/） | 字节 | 说明 |
|---|---|---:|---|
| E-2d4efdfe5205 | `01_inventory.txt` | 1,917 | inventory 基线：asr/ 7 文件 + 相关文件的 bytes/mode/sha256 与合计 |
| E-1e210e300889 | `02_conf.json` | 2,302 | conf.json 原文（wenet pipeline 配置） |
| E-31a3f0209f4f | `03_speechasr_redacted.txt` | 122 | speechasr.json 字段名（值全脱敏） |
| E-2ad2fbfee129 | `04_headers.txt` | 3,412 | 4 个二进制前 128 B hexdump + model.param 原文 |
| E-0444986cae49 | `05_npz_structure.json` | 54,713 | 293 个 .npy 条目与 dtype/形状/层号/scale 汇总 |
| E-a1a33e737765 | `06_onnx_graph.json` | 2,995 | cnn.onnx 的 protobuf 解析（opset/IO/initializer/node/attr） |
| E-9f0bbc677631 | `07_ncnn_model.json` | 1,241 | ncnn 布局/ONNX 字节匹配/f32 统计 |
| E-6592e504e238 | `08_kenlm_header.txt` | 1,065 | KenLM magic/头字段/计数/递增哈希段 |
| E-998a617cd3f1 | `09_words_txt.txt` | 675 | words.txt 行数/id 连续性/特殊 token/首尾样本 |
| E-f149b43a59b6 | `10_libyasr2_strings.txt` | 6,955 | libyasr2.so NEEDED/dynsym/脱敏字符串 |
| E-6558e5d84214 | `11_soundrecord_probe.txt` | 8,943 | SoundRecord NEEDED/导入 12 符号/相关字符串 |
| E-099bd1fad1ff | `12_live_pen.txt` | 5,722 | 笔上只读：目录/md5/maps/SoundRecord.log loader 行/安装树查找 |
| E-2dfe31e58b25 | `13_amr_scan_summary.json` | 32,447 | 39 个预设 .amr 的 ASR 模型/标记扫描 |
| E-0abbcf6d894d | `README.md` | 4,433 | 证据包说明与复现 |
| E-1bb608a2c799 | `scripts/gen_inventory.py` | 2,163 | 生成 01（replay） |
| E-679f869c44b9 | `scripts/gen_manifest.py` | 4,053 | 生成 manifest（replay） |
| E-361a77d9e8d3 | `scripts/live_pen.sh` | 2,846 | 笔上只读探针（replay，stdin） |
| E-0194343277f1 | `scripts/probe_asr_static.py` | 13,164 | 生成 02–09 的静态解析（replay） |
| E-ecc53c30b94c | `scripts/probe_elf_strings.sh` | 5,416 | 生成 10–11 的 ELF 探针（replay） |
| E-633bf57c0481 | `scripts/scan_amr.py` | 4,306 | 生成 13 的 .amr 扫描（replay） |

> 数据文件为 recorded（只读采集）；`scripts/` 为 replay（通过 `ROOTFS_X`/`OUT_DIR`/`INVENTORY` 环境变量；笔上脚本经 stdin 执行）。本包不含模型权重本体、固件镜像、密钥/凭据值、完整 SN、设备 IP、本机绝对路径或构建路径；speechasr.json 值不公开。