---
id: L6-06
layer: L6
title: vhuman
rubric: D
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 模型与数据 · vhuman 离线数字人（libvhumanoffline.so：wenet ASR 权重 + Wav2Lip RKNN + 帧权重）文件清单、格式、张量规格与静态调用链
owner: w7
reviewer: ""
evidence: evidence/L6-06/manifest.json
unknowns:
  - "未执行 vhuman 推理或调用任何引擎 API：无音频→转写、音频+图→口型帧的输入输出样例，无延迟/帧率实测（深度止于 II 的原因）"
  - "model-weight-hash.npz 的 204 个成员名全部为非 ASCII 混淆字节，且不含字面 quantscale；per-tensor 量化 scale 的实际存放/取回方式未知"
  - "conf.json 的 words_file=words.txt，但 vhuman/ 目录下无 words.txt（全 output 仅 asr/words.txt 125,831 B）；运行期从何处解析或是否不使用词表未知"
  - "scaling_frequency.sh.tmp 未被 conf.json 引用；libvhumanoffline.so 字符串为 scaling_frequency.sh（无 .tmp），其运行期是否调用/改名/忽略未知"
  - "Wav2Lip 的 mel_input[1,1,256,4]、img_input[1,6,96,96] 的通道/帧数语义与 output[1,3,96,96] 的后处理（BGR/RGB、归一化）未实测；attrs.dtype=float32 与 quant_tab.output.dtype=float16 并存，实际推理位宽未验证"
  - "frames_weight_h256_w256.npz 的 coords(1,4) 语义未实测（按 [x1,x2,y1,y2] 解读约 133×88 区域仅为推断）；75 组帧与 75 个 coords 的对应/插值关系未验证"
  - "cnnblock/model.model 的字节布局引用 L6-03 对同哈希文件的 ONNX 比对结论，本卡未重复解析；该 cnnblock 与 asr/cnnblock 为何重复投放未知"
  - "预设 .amr / miniapp JS 字节码中未检索到 vhuman 字面量；应用层实际调用方与页面场景未知；vhumanonline 模块仅见符号/字符串，未展开"
  - "笔上只读探针仅证明探针时刻 miniapp（pid 260）已映射 libvhumanoffline.so；未观测模型加载日志（当前 applog 无 vhuman 字样），加载顺序与是否已推理未知"
  - "无第二版本样本：模型版本差异未知；tmp 脚本与库中 rk3562 字符串不足以证明版本基线"
updated_at: 2026-12-16
---

# L6-06 vhuman（rubric D · 模型与数据）

> 结论：`oem/YoudaoDictPen/output/vhuman/` 是 `libvhumanoffline.so` 的数据目录，**7 个文件 / 72,666,903 B**：`conf.json` 定义一套 12 层 wenet 量化 ASR（`model-weight-hash.npz` + `cnnblock/`，键名经 rehash 混淆）+ 一个 Wav2Lip 口型视频阶段（`vhuman_96x96_fp16.rknn` + `frames_weight_h256_w256.npz`）+ 一个 RTMP 推流阶段配置；另遗留一个 Rockchip 调频脚本 `scaling_frequency.sh.tmp`。**本卡深度为 II**：完成文件/哈希、容器与张量规格、静态调用链与笔上加载事实；未做受控推理，无输入输出样例，故不取 III。【确证：文件与规格见 §3–§8；未达 III 的理由见 §11】

**标注约定**：【确证】= 本轮只读命令、哈希、hexdump 或解析输出直接可见；【推断】= 由确证事实按格式/命名惯例推导、未实测；【未知】= 本检查范围内无直接证据。证据 ID 解析到 [manifest.json](../evidence/L6-06/manifest.json)，12 条均为 Tier 1 脱敏摘录、`recorded`。

## 1. 关键发现

1. **文件版图**：`output/vhuman/` 7 个常规文件 72,666,903 B（含 `cnnblock/` 2 文件 2,370,969 B）。7 条 sha256 与 `inventory.json` 7/7 一致；笔上 `/oem` 同目录 7 个文件字节 7/7 相同、已测 md5 6/6 与服务器全等。`numbers.json` 已有 `l3_04_engine_data_dir_files.vhuman=7` 与本卡复算一致。【确证】（E-37e1a8c1777b、E-7df180bae2b0）

2. **配置 = wenet ASR + Wav2Lip + RTMP**：`conf.json` 2,294 B，`models` 仅 1 项 `wenet-quant-12elayers`（lang=cn、model_type=pipeline、output_interface_format=zhushou）；normalize/ctc/encoder/decoder 四个文件键同指 `model-weight-hash.npz`，`encoder_extra_cnn_model_rootdir=cnnblock`，`words_file=words.txt`；`options` 22 项（layers=12、hdim=256、num_bins=80、sample_rate=16000、beam=4、do_rehash_keys=true、search_type=ctc、do_decoder=false、do_rescore=false 等）；`video_stage` 10 项指向 `vhuman_96x96_fp16.rknn` 与 `frames_weight_h256_w256.npz`；`rtmp_stage` 6 项（256×256 推流、workers_num=2、crf=15）。【确证】（E-84f91e832ea5）

3. **权重是 asr 模型的子集（字节级）**：`model-weight-hash.npz` 为 ZIP store，204 个 `.npy` 成员，未压缩 30,680,823 B（文件 30,729,233 B，ZIP 开销 48,410 B）。对每个成员 payload 计算 sha256 并与同快照 `asr/model-weight.npz`（293 条，L6-03）做多重集比对：**vhuman 204/204 条 payload 在 asr NPZ 中全部存在**；asr 多出的 89 条（16,333,422 B）恰为 L6-03 的 decoder 组。即 vhuman = normalize(2) + encoder(200) + ctc(2)，与 `do_decoder=false / do_rescore=false / search_type=ctc` 相符（推断）。【确证：payload 比对与字节数；推断：与配置的因果】（E-0c5c568ea5e7）

4. **权重文件名被混淆**：204/204 个 ZIP 成员名在 `.npy` 前为非 ASCII/控制字节（全部以 `.npy` 结尾）；成员名中字面 `quantscale` 出现 0 次（asr NPZ 则以 `*_quantscale_<v>.npy` 携带 scale）。`conf.json` 置 `do_rehash_keys=true`，`libvhumanoffline.so` 含字符串 `do_rehash_keys`。推断加载器按文件名重哈希映射张量；scale 如何随混淆名保留或另行存放【未知】。【确证：名字字节与计数；推断：机制】（E-0c5c568ea5e7、E-ced50fbb618b）

5. **Wav2Lip RKNN**：`vhuman_96x96_fp16.rknn` 24,769,639 B，头 `RKNN`，u32@0x08=4（版本字段，OCR 的 RKNN 为 5），文件名/尾部图 JSON 标注 `ori_network_platform=ONNX`、`target_platform=[rk3562]`、`version=1.5.0+1fa95b5c`。明文 attrs：`mel_input` [1,1,256,4] float32 nchw、`img_input` [1,6,96,96] float32 nchw（range [0,1]）、`output` [1,3,96,96]（attrs dtype float32；quant_tab dtype float16）。【确证】（E-4dcda581f1c4）

6. **帧权重**：`frames_weight_h256_w256.npz` ZIP store，150 个成员 = 75 组 `coords_i.npy`（int64 (1,4)，payload 32 B）与 `frames_i.npy`（uint8 (1,256,256,3)，payload 196,608 B），未压缩 14,767,200 B。`coords_0=(51,184,87,175)`；75 个 coords 逐列范围 46–52 / 178–187 / 86–88 / 175–176；`frames_0` 值域 0–245、均值 103.332，`frames_74` 值域 0–247、均值 104.393（推断为 RGB 图像帧）。【确证：规格与统计；推断：图像语义】（E-fa0c290c3a8e）

7. **cnnblock 与 asr 同哈希**：`cnnblock/model.param`（401 B，ncnn 5 层 5 blob：Input→Conv_0 3×3 s2 256 通道→ReLU→Conv_2 3×3 s2→ReLU）与 `cnnblock/model.model`（2,370,568 B）的 sha256/md5 均与 `output/asr/cnnblock/` 同名文件**字节级相同**（2 文件 2,370,969 B 重复投放）。【确证】（E-526d2b4f7d04、E-37e1a8c1777b）

8. **调用链（静态）**：`libjsapi_export.so`（575,416 B）导出模块入口 `vhuman_module_init_jsapis` 与 `JSProxyVHuman::*`（start/stop/startVideoEngine/stopVideoEngine/interruptVideo/sendPCMFile/sendMP3File/setBackgroundDataBuffer…），UND 导入 12 个 `vhumanoffline::` 符号（含 `InitVHuman(string)`、`StartVideoEngine`、`AcceptWaveform(char const*,int)`、`SetFrameCallback`、`VHumanReleaseAll`）；字符串含 `InitVHuman: begin/end`、`/oem/YoudaoDictPen/output/vhuman`、`/tmp/vhuman_tmp_pcm_file.pcm`。`libvhumanoffline.so` 含配置键字符串（`video_stage`、`rtmp_stage`、`wav2lip_model_file`、`frame_weight_file`、`words_file`、`do_rehash_keys`、`encoder_extra_cnn_model_rootdir` 等）与 `WenetModel loading from `、`Load Wav2lip Model ERROR`、`BaseFrameWeightInfo npz_file={}` 等串。【确证：符号与字符串】（E-ced50fbb618b）

9. **运行态只读事实**：笔上探针时刻 `/proc/260/maps` 显示 `miniapp`（`/usr/bin/miniapp`）映射 `libvhumanoffline.so` 4 段（r-xp/r--p/rw-p + guard）；`/tmp` 无 vhuman 临时文件；`/userdisk/uresource` 顶层仅 localdict、localsound，`/userdisk` ≤6 层无 vhuman 匹配；现有 11 个 applog 文件 `grep -c -i vhuman` 全为 0。仅证明“已加载”，不证明“已推理”。【确证：只读观测】（E-7df180bae2b0）

## 2. 范围、边界与数据源

| 项 | 内容 | 置信 |
|---|---|---|
| 快照 | SNAP-2026-12-15；`inventory.json`（rootfs_x 4035 文件/1114 链接） | 【确证】 |
| 目录口径 | `oem/YoudaoDictPen/output/vhuman/` 下 t=file 共 7（含 cnnblock/ 2） | 【确证】 |
| 模型本体 | 只读文件字节、sha256/md5、容器头、.npy 头、RKNN 明文 attrs、strings/readelf；**不发布权重/二进制** | 【确证】 |
| 笔上只读 | `/oem/.../vhuman` 列目录与 md5、`/proc/*/maps`、`/userdisk/uresource`、`/tmp`、applog 关键字计数（不取用户内容） | 【确证】 |
| 关联库 | `libvhumanoffline.so`、`libjsapi_export.so` 仅引用哈希/符号/字符串；ELF 全量元数据见 L3-04 | 【确证】 |
| 深度 | **II**：D 类要求的文件清单/哈希、格式头、张量规格、调用链已具备；缺输入输出样例（§11） | 【确证·方法】 |

- 与 L3-04 的关系：引擎库 ELF 元数据、16 个导出符号、23 个 NEEDED、反向依赖（jsapi_export 唯一 NEEDED 消费者）已在 L3-04 记录；本卡补数据面（文件/格式/张量/配置）与笔上加载事实。数字一致：`libvhumanoffline.so` 17,453,864 B，sha256 `0f50711fc20bed0f60a614204823d824ece99e7a41e1be09f0f3d809bed72b7c`；numbers.json `l3_04_lib_stats.vhumanoffline.size` 一致。【确证】（E-37e1a8c1777b；numbers.json）
- 与 L6-03 的关系：`asr/` 目录的 `model-weight.npz`、`cnnblock/` 已在 L6-03 解剖；本卡只对其与 vhuman 副本做 payload/哈希比对并引用同哈希结论，不重复展开 ONNX。两者 `cnnblock` 字节相同。【确证】（E-0c5c568ea5e7、E-526d2b4f7d04）
- 与 L7 的边界：`rtmp_stage` 仅是 conf 字段（workers、推流分辨率、crf），协议/端点/凭据不在本卡，归 L7。【确证字面】

## 3. 文件清单与哈希

整表【确证】（E-37e1a8c1777b；sha256 来自 inventory.json 与服务器重算，7/7 一致）：

| 文件（相对 vhuman/） | 字节 | sha256 | 备注 |
|---|---:|---|---|
| conf.json | 2,294 | `b11df4bb854040beb38043c78598b2ba27605380fb39e12637217863007f44d6` | 配置（§4） |
| frames_weight_h256_w256.npz | 14,785,482 | `51a3e2ab7d16c2f648b0ac2aa16676f38897bc8da16ebdc4c0a332b6bea265fb` | 75 组 coords+frames（§7） |
| model-weight-hash.npz | 30,729,233 | `66e3e6c6459a3373eb8d13e1ba3c47229a1b6160b7179b9c26dc9a92cd2f8ec4` | wenet 权重、rehash 名（§6） |
| vhuman_96x96_fp16.rknn | 24,769,639 | `e8f6192485199dbf9711b16244b1eabb182ad3a8fa7f4d435c5c13d07496b9ae` | Wav2Lip RKNN（§5） |
| scaling_frequency.sh.tmp | 9,286 | `a2fc3226d2e7db8f26f1ea3a04c42fa257c4d445ea035a35eb1a4c5c81cb3cd3` | 调频脚本遗留（§8） |
| cnnblock/model.param | 401 | `1e7b818d87ec1ebce130f03c104277c83af326598747434beccbfc803588678b` | ncnn 图（§8） |
| cnnblock/model.model | 2,370,568 | `2bd6bbb1f2215fb0ca25ba21ea3346dffdd287497fbe8b7f320a3b5aa9f6c048` | ncnn 权重（§8） |

- 合计 7 文件 72,666,903 B（复算：2294+14785482+30729233+24769639+9286+401+2370568=72666903）。【确证】
- 笔上 md5 交叉（6/6 已测文件全等，服务器=笔上）：conf `3ca1f9b02fa8ddce9b17effe18f7fe2b`、frames `fea652de0fe413bed2c0cb4f4336bfab`、model-weight-hash `e9302fb4f3ba7b126a3bc488926b47bf`、rknn `a9455fd949272138e3fcfb1fa32558ed`、model.model `52a4f2f9e1ef81287024803a00beccbe`、model.param `7dded648b39066a0c2d79c9bdf66deb4`；scaling_frequency.sh.tmp 未取 md5。【确证】（E-7df180bae2b0）
- 同快照树内同名搜索：`model-weight-hash.npz`、`frames_weight_h256_w256.npz`、`vhuman_96x96_fp16.rknn` 各 1 处；"vhuman" 路径 8 条（7 文件 + libvhumanoffline.so）。`words.txt` 不在 vhuman/，全 output 仅 `asr/words.txt`（125,831 B，sha256 `6b4be0f6383e6a8718f8b2ccd4274aaca517d441edf3789886335e5fff6e2e7f`）。【确证】

## 4. conf.json 字段表

全文见 E-84f91e832ea5（2,294 B，原文抄录）；以下为结构与计数【确证字面】。

### 4.1 system 与 models[0]

| 字段 | 值 | 说明/置信 |
|---|---|---|
| system.am_thread_num / log_level / options | "3" / "info" / [] | 系统块【确证】 |
| models 长度 | 1 | 【确证】 |
| models[0].name | wenet-quant-12elayers | 与 npz 12 层 encoder 对应【推断】 |
| models[0].lang / model_type / output_interface_format | cn / pipeline / zhushou | 字面【确证】 |
| normalize_model_file / ctc_model_file / encoder_model_file / decoder_model_file | 均 = model-weight-hash.npz | 四键同文件【确证】 |
| encoder_extra_cnn_model_rootdir | cnnblock | 对应 cnnblock/【确证】 |
| words_file | words.txt | 盘上 vhuman/ 缺失【确证缺失】 |

### 4.2 options（22 项，字符串键值）【确证：键与值，E-84f91e832ea5】

| n | v | n | v |
|---|---|---|---|
| quant | true | do_rehash_keys | true |
| beam | 4 | layers | 12 |
| right_chunk_size | 0 | hdim | 256 |
| sosid | 11638 | eosid | 11638 |
| ctc_weight | 0.5 | num_bins | 80 |
| sample_rate | 16000 | max_cache_chunk_size | 80 |
| feat_left_ctx | 3 | feat_chunk_size | 64 |
| encoder_use_extra_cnn_model | true | search_type | ctc |
| do_rescore | false | do_decoder | false |
| do_hotwords | false | ffn_active_fun | gelu |
| decoder_ffn_active_fun | relu | decoder_subsampling | true |

- 与 L6-03（asr/conf.json）的差异（对照 L6-03 §4.2）：vhuman 置 `do_rehash_keys=true`、`do_rescore=false`、`do_decoder=false`、无 `tlgfst_file/lm_model_file/do_lm` 等；选项总数 22（L6-03 为 38）。推断这是“纯 CTC 解码 + 键名混淆 + 去 decoder”的精简 ASR 配置；实际生效的搜索器【未知】。【确证：字面差异；推断：语义】

### 4.3 video_stage（10 项）与 rtmp_stage（6 项）【确证：E-84f91e832ea5】

| 阶段 | 键 → 值 |
|---|---|
| video_stage | debug=false；modeltype=rknn；wav2lip_model_file=vhuman_96x96_fp16.rknn；frame_weight_file=frames_weight_h256_w256.npz；mel_input_shape=1x1x256x4；img_input_shape=1x6x96x96；output_shape=1x3x96x96；max_batch=1；infer_input_img_size=96；start_push_min_wait_ms=500 |
| rtmp_stage | debug=false；workers_num=2；video_pusher_img_width=256；video_pusher_img_height=256；destroy_delay_millsec=500；movie_quality_crf=15 |

- video_stage 的 3 个 shape 与 RKNN attrs 完全一致（§5），wav2lip/frame_weight 两文件名与盘上文件一致。【确证】

## 5. vhuman_96x96_fp16.rknn 规格

整节依据 E-4dcda581f1c4（只读解析）与 E-37e1a8c1777b（哈希）。【确证】

- 文件 24,769,639 B；sha256 `e8f6192485199dbf9711b16244b1eabb182ad3a8fa7f4d435c5c13d07496b9ae`。
- 头：`52 4b 4e 4e`（RKNN）；前 24 个 LE u32：[0x4e4e4b52,0,0x4,0,0x179ef00,0,…,0x64,0x4e4e4b52,0,…]。u32@0x08=4（版本字段）；u32@0x10=0x179ef00=24,768,256；u32@0x40=100；偏移 0x44 处再现 `RKNN`。偏移 24769070/24769092 的 "RKNN" 是尾部图 JSON 中 `RKNN_OP_NNBG` 的字符串子串，不是独立段头。【确证】
- 编译器串：`1.5.0+1fa95b5c (compiler version: 1.5.0 (e6fe0c678@2023-05-25T08:11:09))`；尾部图 JSON：`ori_network_platform=ONNX`、`target_platform=[rk3562]`、`version=1.5.0+1fa95b5c`、`nn_graph.op=RKNN_OP_NNBG`、`norm_tensor_num=3`。【确证】
- 明文 attrs 起始偏移 600，原始长度 1,042 字符（Python-dict 风格串，完整转录见 E-4dcda581f1c4）。【确证】

| 张量 | shape | layout | dtype(attrs) | 区间/预处理 | quant_tab.dtype |
|---|---|---|---|---|---|
| mel_input | [1,1,256,4] | nchw | float32 | range [0,1]；mean [0]，std [1] | float32 |
| img_input | [1,6,96,96] | nchw | float32 | range [0,1]；mean [0×6]，std [1×6] | float32 |
| output | [1,3,96,96] | nchw | float32 | is_output=true | **float16** |

- quant_tab 的 min/max/scale/zero_point 均为空数组，qmethod/qtype 为空串；`dynamic_shapes={}`。【确证】
- 文件内另有明文提示串：`{"output": {"dtype": "float16", "layout": "NCHW"}}` 与 `{"mel_input": {"dtype": "float16", "layout": "NHWC"}, "img_input": {"dtype": "float16", "layout": "NHWC"}}`；二者与 attrs 的 nchw/float32 层级关系未验证（同 L6-05 的观察）。【确证字符串 / 语义未知】
- 推断：文件名 `fp16`、quant_tab.output=float16 与提示串共同支持该 Wav2Lip 模型为 FP16 权重/输出；输入对外仍为 float32。实际位宽与精度损失【未知】。

## 6. model-weight-hash.npz（wenet 权重）

整节依据 E-0c5c568ea5e7（容器解析与 payload 比对）。【确证】

### 6.1 容器
- ZIP store（全部成员 compress_type=0），204 个 `.npy` 成员；成员未压缩 30,680,823 B，文件 30,729,233 B，ZIP 开销 48,410 B；.npy v1.0、fortran_order=False。【确证】

### 6.2 dtype 与 shape 分布

| dtype | 条数 | 成员字节（含 128 B npy 头） |
|---|---:|---:|
| int8（numpy 描述 `i1`） | 150 | 11,771,767 |
| `<i2`（int16） | 48 | 16,537,088 |
| `<f4`（float32） | 6 | 2,371,968 |
| 合计 | 204 | 30,680,823 |

| shape | 条数 | 说明（对照 L6-03 同名张量，推断） |
|---|---:|---|
| (256,) | 113 | bias / norm 向量 |
| (256, 256) | 48 | 自注意力或输出投影矩阵 |
| (256, 2048) | 12 | feed_forward w_1（按 12 层计） |
| (2048,) | 12 | feed_forward bias |
| (2048, 256) | 12 | feed_forward w_2 |
| (80,) | 2 | normalize mean / istd（f32） |
| (256,1,3,3) / (256,256,3,3) | 1 / 1 | encoder 前端两层卷积（f32） |
| (4864,256) | 1 | encoder/embed/out/0/weight（i16，L6-03） |
| (256,11639) / (11639,) | 1 / 1 | ctc 输出层 weight / bias |

- 层/张量语义名：因 vhuman 键名混淆，不能直接从成员名读取；上表“说明”列是把 vhuman 条目按 payload sha256 对应到 asr NPZ 后的 L6-03 命名（推断，非本文件可读名）。【推断】

### 6.3 与 asr/model-weight.npz 的关系（强证据）
- payload sha256 多重集交集 = **204 / 204**（vhuman 每个成员的解压 npy 内容在 asr NPZ 中均存在同哈希成员）。【确证】
- asr 293 − vhuman 204 = 89 条未包含；其成员字节合计 16,333,422 B；dtype = int8 80 条 + int16 9 条；shape 含 (256,11639)×2、(11639,)×2、(1024,256)×2、(256,256)×24 等；与 L6-03 的 decoder 组（89 条 / 16,333,422 B）一致。未压缩字节差 47,014,245 − 30,680,823 = 16,333,422 B 亦相等。【确证】
- 结论【推断】：vhuman 的 wenet 权重 = 同一份 12 层 encoder（200）+ normalize（2）+ ctc（2），去掉 decoder/r2l；与 conf 的 do_decoder=false、do_rescore=false、search_type=ctc 相符。

### 6.4 文件名混淆
- 204/204 成员名在 `.npy` 前非 ASCII/控制字节（前 6 个名字节 hex 示例见 E-0c5c568ea5e7）；名字中 `quantscale` 字面命中 0（asr NPZ 有 287 个 `*_quantscale_<v>.npy`）。【确证】
- `libvhumanoffline.so` 含 `do_rehash_keys` 字符串，conf 置 true；据此推断成员名是经 rehash 后的键。加载器如何据此定位张量并取回 per-tensor 量化 scale【未知】。【推断/未知】

## 7. frames_weight_h256_w256.npz

依据 E-fa0c290c3a8e。【确证】

| 成员族 | 数量 | dtype | shape | payload 字节 | 成员字节（含 128 B npy 头） |
|---|---:|---|---|---:|---:|
| coords_i.npy | 75 | int64（`<i8`） | (1, 4) | 32 | 160 |
| frames_i.npy | 75 | uint8（numpy 描述 `u1`） | (1, 256, 256, 3) | 196,608 | 196,736 |

- ZIP store；150 成员未压缩 14,767,200 B，文件 14,785,482 B，开销 18,282 B。【确证】
- 样本：coords_0=(51,184,87,175)；前 5 个 coords：[(51,184,87,175),(51,183,87,175),(50,184,86,176),(49,183,87,176),(49,183,86,176)]。75 个 coords 逐列范围：列0 46–52、列1 178–187、列2 86–88、列3 175–176。【确证】
- frames_0：min 0 / max 245 / mean 103.332；首 16 字节 [168,210,213,168,210,213,171,211,214,171,211,214,178,210,215,179]；frames_74：min 0 / max 247 / mean 104.393。推断为 75 张 256×256 RGB 参考帧（与 video_pusher_img_width/height=256 一致）。【确证统计 / 推断语义】
- coords 语义【未知】：若按 [x1,x2,y1,y2] 解读，coords_0 给出 x 51..184、y 87..175 的约 133×88 区域（位于 256 画布内）；与 Wav2Lip 96×96 裁剪框的对应未实测。库串 `frame_counter != frames_num`、`coords_counter != frames_num`、`BaseFrameWeightInfo npz_file={}` 表明库按 frames/coords 成对装载（推断）。【推断/未知】

## 8. cnnblock 与 scaling_frequency.sh.tmp

依据 E-526d2b4f7d04、E-37e1a8c1777b。【确证】

### 8.1 cnnblock（ncnn 额外 CNN）
- `model.param` 401 B，ncnn param 明文：`7767517 / 5 5` 后 5 层 5 blob：`Input input` → `Convolution Conv_0`（out=256，kernel 3×3，stride 2,2，pad 0，bias=1，weight_data_size=2304）→ `ReLU Relu_1` → `Convolution Conv_2`（同超参，weight_data_size=589824）→ `ReLU Relu_3 → output`。【确证】
- `model.model` 2,370,568 B：首 16 字节 `00000000 b596ecbb 5149fcbb 546957bb`。与 `asr/cnnblock/model.model`、`asr/cnnblock/model.param` sha256/md5 全等（2 文件 2,370,969 B 重复）。依 L6-03 对同哈希文件的 ONNX 逐字节比对：= 4 B flags(0) + 9,216 B + 1,024 B + 4 B 零填充 + 2,359,296 B + 1,024 B = 592,640 个 f32（2,370,560 B）+ 8 B。【确证哈希/大小；布局引用 L6-03】
- conf 指向：`encoder_extra_cnn_model_rootdir=cnnblock`、`encoder_use_extra_cnn_model=true`；库串 `LoadNcnnModel: load {}`、`load_ncnn_model.status = {}`、`success load model`。【确证】

### 8.2 scaling_frequency.sh.tmp
- 9,286 B / 282 行 / 0644；`usage()` 打印 `USAGE: ./fixed_frequency.sh -c {chip_name} [-h]`；按 chip_name 设置 CPU/NPU/DDR 频率；支持分支 10 个：rv1126、rv1109、rk1808、rk3399pro、rk3562、rk3566、rk3568、rk3588、rv1106、rv1103（rk3562 分支在 82 行，另有 251 行注释）。【确证】
- conf.json 未引用；`libvhumanoffline.so` 字符串含 `scaling_frequency.sh` 1 次、不含 `.tmp` 形式；另有 `sh %s -c rk3562`。【确证】
- 推断：库试图以 `scaling_frequency.sh` 调频，而盘上只投放了 `scaling_frequency.sh.tmp`（文件名不匹配，可能为打包遗留）；是否回退/忽略【未知】。【推断/未知】

## 9. 调用链与运行态

### 9.1 静态（E-ced50fbb618b）
1. 上层模块：`libjsapi_export.so`（sha256 `ad52c12f83c15a077e3f2521432b0d11d41aed4c2c78d2c008f24ca43cc7a4fb`，575,416 B）导出 `vhuman_module_init_jsapis`（另有 `vhumanonline_module_init_jsapis` 与字符串 `vhumanonline`/`VhumanOnline`，未展开）；JS 对象 `JSProxyVHuman` 方法：`start`(0x67e18/0x68828)、`stop`(0x661fc/0x66434)、`startVideoEngine`(0x683e8/0x684f4)、`stopVideoEngine`(0x6867c/0x68788)、`interruptVideo`(0x693bc)、`setBackgroundMode`(0x63fb0)、`setImageDataBuffer`(0x64120)、`sendMP3File`(0x641ec)、`sendPCMFile`(0x648fc)、`OnGCCollect`(0x664d4)。【确证符号】
2. 符号导入（12，UND）：`vhumanoffline::InitVHuman(string)`、`StartVideoEngine()`、`InterruptVideo()`、`EndVideoEngine()`、`WavformPushEnd()`、`StartPushWavform(string)`、`AcceptWaveform(char const*, int)`、`SetSuccessCallback`、`SetErrorCallback`、`SetLogCallback`、`SetFrameCallback`、`VHumanReleaseAll()`（与 L3-04 的 NEEDED+导入一致）。【确证】
3. 数据装载（推断）：`InitVHuman("/oem/YoudaoDictPen/output/vhuman")`（jsapi 字符串）→ 读 `conf.json` → models[0] 指向 `model-weight-hash.npz`（归一化+encoder+ctc，键名 rehash）+ `cnnblock/`（model.param/model.model）；video_stage 指向 `vhuman_96x96_fp16.rknn`（mel_input+img_input→output）与 `frames_weight_h256_w256.npz`（coords+frames）。库侧证据串：`success load model`、`WenetModel loading from `、`Load Wav2lip Model ERROR`、`BaseFrameWeightInfo npz_file={}`、`conf.json`、`video_stage`、`wav2lip_model_file`、`frame_weight_file`。模型文件名本身未硬编码在库内（`model-weight-hash`/`frames_weight_h256` 命中 0），来自 conf。【推断】
4. 应用层可达性：全树非二进制文本/JS 字节码扫描中 `vhuman` 字面仅命中 conf.json（miniapp 与 secondary miniapp 均 0）；预设 .amr / JS 是否经动态方式加载【未知】。【确证扫描 / 未知】

### 9.2 运行态（笔上只读，E-7df180bae2b0）
- `/proc/260/exe → /usr/bin/miniapp`，`comm=miniapp`；`/proc/260/maps` 含 libvhumanoffline.so 四段：r-xp 0x7f48ee0000–0x7f49f3d000（offset 0）、---p 0x7f49f3d000–0x7f49f4d000、r--p 0x7f49f4d000–0x7f49f86000、rw-p 0x7f49f86000–0x7f49f95000。【确证】
- /tmp 无 `vhuman_tmp_pcm_file.pcm`；/userdisk/uresource 顶层仅 localdict、localsound；/userdisk（≤6 层）无 *vhuman* 命中；11 个 applog 文件的 vhuman 关键字计数全 0（日志有轮转，不能据此推断从未调用）。【确证】
- 该证据只说明“库被映射进 miniapp”，不说明“已调用引擎/已加载模型/推理成功”。调用时序、线程模型、RTMP 行为均未测。【未知】

## 10. 复算与证据

- 复算脚本：`scripts/remote_scan.sh`（E-586070914d6d，服务器解包树只读，ROOTFS_X 环境变量）；`scripts/pad_probe.sh`（E-2d934935fe0f，笔上只读探针）；`scripts/build_manifest.py`（E-26bc8fc3c45c，__dirname 相对路径生成 manifest）。说明见 E-07b92c4b9caa（README）。
- 复算要点：① 7 文件 sha256 重算与 inventory 一致；② `zipfile` 读成员数/压缩方式/npy 头（dtype/shape），纯 Python 统计 coords/frames；③ 对 asr NPZ 与 vhuman NPZ 解压成员做 payload sha256 多重集交集（=204）；④ RKNN 读首 96 B u32 与偏移 600 的明文 attrs；⑤ 笔上 md5 与 /proc maps。

## 11. 未确认清单（与 front-matter 一致）

- 未执行 vhuman 推理或调用任何引擎 API，无输入/输出样例，无性能/时序实测 → 深度 II。
- 204 个混淆成员名对应的原始张量名、量化 scale 的取回方式未知。
- `words_file=words.txt` 在 vhuman/ 缺失；运行期解析位置/是否使用未知。
- `scaling_frequency.sh.tmp` 与实际引用名 `scaling_frequency.sh` 不一致；运行期是否调频未知。
- Wav2Lip 输入通道/帧语义、输出后处理、FP16 实际位宽未验证；attrs 与提示串的 dtype/layout 层级未证。
- coords 语义、75 组帧与 coords 的对应/插值未验证。
- cnnblock 字节布局引用 L6-03 同哈希结论；与 asr 重复投放的意图未知。
- 应用层调用方未知（预设 .amr/JS 无 vhuman 字面量）；vhumanonline 未展开。
- 运行态仅一次只读映射快照；当前日志无 vhuman 字样；是否实际加载模型/调用未知。
- 无第二版本样本：版本差异未知。

## 12. Proposal（不改 numbers.json / coverage.json / glossary.md / conflicts.md）

Proposal: numbers.json 新增 `l6_06_vhuman_dir_files = 7`、`l6_06_vhuman_dir_bytes = 72666903`（source: evidence/L6-06/01_inventory.txt；method: inventory.json 与服务器 sha256 重算，7 文件字节求和；snapshot: SNAP-2026-12-15）。
Proposal: numbers.json 新增 `l6_06_vhuman_file_bytes = {conf.json:2294, frames_weight_h256_w256.npz:14785482, model-weight-hash.npz:30729233, vhuman_96x96_fp16.rknn:24769639, scaling_frequency.sh.tmp:9286, cnnblock/model.param:401, cnnblock/model.model:2370568}` 与 `l6_06_vhuman_sha256 = {conf.json:"b11df4bb…", frames_weight_h256_w256.npz:"51a3e2ab…", model-weight-hash.npz:"66e3e6c6…", vhuman_96x96_fp16.rknn:"e8f61924…", scaling_frequency.sh.tmp:"a2fc3226…", cnnblock/model.param:"1e7b818d…", cnnblock/model.model:"2bd6bbb1…"}`（全值见 evidence/L6-06/01_inventory.txt）。
Proposal: numbers.json 新增 `l6_06_conf_models = 1`、`l6_06_conf_options = 22`、`l6_06_conf_video_stage = 10`、`l6_06_conf_rtmp_stage = 6`、`l6_06_conf_model_name = "wenet-quant-12elayers"`（source: evidence/L6-06/02_conf_json.txt；method: JSON 计数）。
Proposal: numbers.json 新增 `l6_06_rknn_compiler = "1.5.0+1fa95b5c"`、`l6_06_rknn_target = "rk3562"`、`l6_06_rknn_ori_platform = "ONNX"`、`l6_06_rknn_format_version = 4`、`l6_06_rknn_io = {mel_input:{shape:[1,1,256,4],dtype:"float32",layout:"nchw"}, img_input:{shape:[1,6,96,96],dtype:"float32",layout:"nchw"}, output:{shape:[1,3,96,96],dtype:"float32",quant_dtype:"float16",layout:"nchw"}}`（source: evidence/L6-06/03_rknn_specs.json）。
Proposal: numbers.json 新增 `l6_06_npz_weight_entries = 204`、`l6_06_npz_weight_uncompressed_bytes = 30680823`、`l6_06_npz_weight_dtype_hist = {i8:150, i16:48, f32:6}`、`l6_06_npz_weight_dtype_bytes = {i8:11771767, i16:16537088, f32:2371968}`（source: evidence/L6-06/04_npz_model_weight.txt）。
Proposal: numbers.json 新增 `l6_06_npz_weight_overlap_asr = 204`、`l6_06_npz_weight_asr_dropped = 89`、`l6_06_npz_weight_asr_dropped_bytes = 16333422`、`l6_06_npz_weight_nonascii_names = 204`、`l6_06_npz_weight_quantscale_named = 0`（source: evidence/L6-06/04_npz_model_weight.txt；method: payload sha256 多重集交集/成员名做 ASCII 检查）。
Proposal: numbers.json 新增 `l6_06_npz_frames_entries = 150`、`l6_06_npz_frames_pairs = 75`、`l6_06_npz_frames_uncompressed_bytes = 14767200`、`l6_06_npz_frames_frame_shape = [1,256,256,3]`、`l6_06_npz_frames_coords_shape = [1,4]`（source: evidence/L6-06/05_npz_frames.txt）。
Proposal: numbers.json 新增 `l6_06_cnnblock_files = 2`、`l6_06_cnnblock_bytes = 2370969`、`l6_06_cnnblock_dup_asr = true`（source: evidence/L6-06/06_cnnblock_and_tmp.txt、01_inventory.txt）。
Proposal: numbers.json 新增 `l6_06_tmp_script_lines = 282`、`l6_06_tmp_script_chip_branches = 10`（source: evidence/L6-06/06_cnnblock_and_tmp.txt）。
Proposal: numbers.json 新增 `l6_06_libvhumanoffline_bytes = 17453864`、`l6_06_libvhumanoffline_sha256 = "0f50711fc20bed0f60a614204823d824ece99e7a41e1be09f0f3d809bed72b7c"`、`l6_06_libjsapi_export_bytes = 575416`、`l6_06_libjsapi_export_sha256 = "ad52c12f83c15a077e3f2521432b0d11d41aed4c2c78d2c008f24ca43cc7a4fb"`、`l6_06_jsapi_imported_vhuman_symbols = 12`（source: evidence/L6-06/01_inventory.txt、07_strings_and_callchain.txt）。
Proposal: numbers.json 新增 `l6_06_pad_md5_equal = 6`、`l6_06_pad_md5_checked = 6`、`l6_06_live_miniapp_vhuman_map_segments = 4`（source: evidence/L6-06/08_live_probe.txt；note: 只读探针时刻状态）。
Proposal: glossary.md 可新增条目 `vhuman`：本项目中指 `libvhumanoffline.so` 离线数字人引擎及其 `oem/YoudaoDictPen/output/vhuman/` 数据目录（wenet ASR + Wav2Lip 口型视频），非声纹/说话人识别（本卡全树未见声纹模型或 speaker 相关资产）。
Proposal: numbers.json 既有 `l3_04_engine_data_dir_files.vhuman = 7` 与本卡 7 文件复算一致，建议补口径「含 cnnblock/ 2 文件；字节合计 72,666,903」。

## 附录 A · 证据索引（E ID → 文件）

> 由 `evidence/L6-06/manifest.json` 生成；12 条全部 Tier 1 公开脱敏摘录（路径相对 `evidence/L6-06/`）。

| E ID | 文件 | 字节 | 说明 |
|---|---|---:|---|
| E-37e1a8c1777b | `01_inventory.txt` | 2,744 | 7 文件清单/字节/sha256/md5 交叉与 cnnblock 重复投放 |
| E-84f91e832ea5 | `02_conf_json.txt` | 3,882 | conf.json 全文（2,294 B）与字段口径 |
| E-4dcda581f1c4 | `03_rknn_specs.json` | 4,227 | vhuman_96x96_fp16.rknn 头字段、attrs/quant_tab、尾部图 JSON 字段 |
| E-0c5c568ea5e7 | `04_npz_model_weight.txt` | 2,498 | model-weight-hash.npz：204 成员、dtype/shape、与 asr payload 204/204 重叠、文件名混淆 |
| E-fa0c290c3a8e | `05_npz_frames.txt` | 1,724 | frames_weight_h256_w256.npz 规格与样本统计 |
| E-526d2b4f7d04 | `06_cnnblock_and_tmp.txt` | 2,988 | cnnblock ncnn 图与哈希、scaling_frequency.sh.tmp 概况 |
| E-ced50fbb618b | `07_strings_and_callchain.txt` | 5,608 | 两库关键字符串、JSProxyVHuman 符号、静态调用链 |
| E-7df180bae2b0 | `08_live_probe.txt` | 2,761 | 笔上只读探针：md5 6/6、/proc maps、/userdisk、日志关键字计数 |
| E-07b92c4b9caa | `README.md` | 2,663 | 证据包说明、复现命令、口径与限制 |
| E-586070914d6d | `scripts/remote_scan.sh` | 1,180 | 服务器解包树只读采集脚本 |
| E-2d934935fe0f | `scripts/pad_probe.sh` | 980 | 笔上只读探针脚本 |
| E-26bc8fc3c45c | `scripts/build_manifest.py` | 2,888 | manifest 生成脚本 |
