---
id: L6-05
layer: L6
title: OCR 模型与数据
rubric: D
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 模型与数据
owner: pilot
reviewer: ""
evidence: evidence/L6-05/manifest.json
unknowns:
  - 未执行 OCR 推理，无输入输出样例（深度止于 II）
  - .rknn.encrypt 的加密边界与装载算法未验证（仅符号名间接证据）
  - rec-flow 输出类维 23247 与绑定 label.skq.23377 不一致的语义未知
  - cfg 的 ocr_model_standard 两文件与 label.skq.23500 不在盘，回退或废弃状态未知
  - cascade_0507.xml 与 stroke_table.txt 的实际消费函数和检测目标未验证
  - libyocr.so、libYoudaoStitch.so 与 version.info 的 md5 不一致原因未知
  - 量化位宽（INT8 或 FP16）仅由量化表与命名推断，未经 rknn_query 实测
  - formula_v1.1.6.npz 仅抽样一个 npy 头，全量张量 shape 与 dtype 未展开
updated_at: 2026-12-15
---

# L6-05 OCR 模型与数据

> 结论：`/oem/YoudaoDictPen/output/ocr/` 是 RK3562 的 OCR 模型包，共 22 个文件（10 个 `.rknn.encrypt` 模型 + 12 个非模型文件，合计 151,583,154 B / 144.56 MiB）。10 个模型的 RKNN 明文 attrs 给出了完整输入输出规格；调用侧由 `libyocr.so`（RKNN API + ncnn + 加解密符号）与 `libYoudaoStitch.so` 组成，采集时 `/usr/bin/miniapp` 映入了二者与 `librknnrt.so`。

**标注约定**：【确证】= 本轮只读命令、哈希或明文直接观察；【推断】= 由确证事实按格式/命名惯例推导，未实测；【未知】= 本检查范围内无直接证据。证据 ID 均为 Tier 1 脱敏摘录，解析到 [manifest.json](../evidence/L6-05/manifest.json)，全部 `recorded`。

## 1. 关键发现

1. **文件与口径**：目录实测 22 个文件；10 个模型全部在 `rk3562.cfg` 路由中，21 个非 version.info 文件的 md5 与 `version.info` 全部一致。【确证】(E-915406d1dde9) cfg 引用了 12 个互异的 `.rknn` 文件名（在盘 10 + 不在盘 2 个 `ocr_model_standard`），与 numbers.json 的 `ocr_models_referenced_by_cfg=11` 不一致 → 见 §11 Proposal。
2. **张量与词表**：10 个模型均由 RKNN 编译器 `1.5.1b18+b8dfa714` 产出，前 16 字节头一致（`RKNN` + 版本字段 5），且文件内含明文 attrs JSON，可读出每个模型的输入输出 shape/dtype/量化表。【确证】(E-71913ec714db, E-49e47edc7873) `label.skq.23377` 实测 23,376 条（不是 23,377），含 1 个空格条目（序号 8074）；rec-pro 输出类维恰为 23,377 = 23,376 + 隐含索引 0（按 CTC 惯例推断为 blank）；但 rec-flow 输出类维为 23,247，与 cfg 绑定的 `label.skq.23377` 相差 130 类。【确证】+【推断】+【未知】(E-c3ca5cc3012f, E-49e47edc7873)
3. **库与调用链**：`libyocr.so` 含 `rknn_init/query/inputs_set/run/outputs_get` 与 ncnn 符号，并含 `load_encrypt_file` / `angouka_lite` 符号名（不含密钥），字符串引用 `/rk3562.cfg`、`/conver.list`、`formula_*`、`ocr_patch.bin`；`libYoudaoStitch.so` 引用 `cascade_0507`、`stroke_table`、`rk3562`。【确证】采集时 `/proc/214/maps`（`/usr/bin/miniapp`）映射了 `libYoudaoStitch.so`、`libyocr.so`、`librknnrt.so`。【确证，仅加载事实】(E-cfe95303f841, E-69bd939ba791) 但两库在盘 md5 与 `version.info` 不一致（模型文件全部一致）。【确证】

## 2. 文件清单与哈希

### 2.1 模型（10 个，均为 `.rknn.encrypt`）

| 文件名 | 字节 | cfg 路由 | 角色 | sha256 |
|---|---:|---|---|---|
| orange-detect-v1.0.1-v6.0.2.2.rknn.encrypt | 3,667,546 | det_model | 检测 | c1324409ab3e980f79a17390be6e9c2150f691ecb0e9efd0b1be4e591b2dc1d0 |
| orange-formula_det-v9.0.1.0.rknn.encrypt | 7,150,209 | formula_model | 公式检测 | 736894caffa18528c2d7af57803cd3e7c90e3ed45f2c84b4fa62d90e7cb320ee |
| orange-parag-fp16-v6.0.2.2.rknn.encrypt | 18,293,184 | paragraph_model | 段落 | 50c8d8d044280e0e39f01aab433ab0134c4d9ce8515b1e09bbf8704f6b8658d8 |
| orange-rec-32x1280-v9.0.1.2.rknn.encrypt | 77,503,454 | ocr_model_pro[0] | 识别 pro 1280 | bccd9acaf724881f0300bc4a136681d289d365575c6d9d5b6af2cfe83427e416 |
| orange-rec-32x320-v9.0.1.2.rknn.encrypt | 576,540 | ocr_model_pro[2] | 识别 pro 320 | 06dfac02cc0c3f9bcc32d5d58f33afa5fce03594d27025b5ab936425b9682ddb |
| orange-rec-32x640-v9.0.1.2.rknn.encrypt | 607,517 | ocr_model_pro[1] | 识别 pro 640 | e9e9dd96af5ce4181e42b1d96df66d257c7907fb77a68b52025f0b5c80e6db5a |
| orange-rec-flow-32x1600-v6.0.2.2.rknn.encrypt | 18,391,006 | ocr_model_std_lite[0] | 识别 std_lite/flow 1600 | 1bd37ad1c8db7f968107512cc122430a4036e69328a0c613f48ff297762c8a5b |
| orange-rec-flow-32x320-v6.0.2.2.rknn.encrypt | 406,108 | ocr_model_std_lite[2] | 识别 std_lite/flow 320 | d730605bdac51a534dd0a20f7583daf472213305ca8a7033d964c3012e1286d2 |
| orange-rec-flow-32x640-v6.0.2.2.rknn.encrypt | 413,276 | ocr_model_std_lite[1] | 识别 std_lite/flow 640 | 57e5eb0a19cd31eb53a30ca4427dccf7369191a46c909fb293b516f0dfb6e491 |
| orange-torn-line-v1.0-v6.0.2.2.rknn.encrypt | 2,568,795 | torn_line | 断行判定 | 360adc59d2bec2e37fd5a86158554dcffa3e59ed1dc1f4069641a93246f6199f |

### 2.2 非模型文件（12 个）

| 文件名 | 字节 | 角色 | sha256 |
|---|---:|---|---|
| cascade_0507.xml | 50,012 | OpenCV Haar 级联（30×30，10 stages） | 605346cab1f26d71071aef15ab6f215fe15254f6323e42d3342fabe11c789796 |
| conver.list | 1,405 | LaTeX 命令到符号替换表（123 行） | 51f75d8b4d19928fe3cb2cd3f027ceb6935a1c07d91faac2722cd77c89ea6ebc |
| formula_cnn_v1.1.6.bin | 1,633,020 | ncnn 权重（推断对应 .param） | ab678f78e8f5d25caa3c13804e9bbdbfd57942dd286a3ce61e2a7f5ad6dd04ee |
| formula_cnn_v1.1.6.param | 1,974 | ncnn 文本网络（23 层/23 blob） | c838090f41bd74db8e1e30121f602d20fd9887c3d6c22dd957af4eb802b04821 |
| formula_decode_table_v1.1.6.txt | 74,516 | 公式解码表（8,293 行） | 8e76e93c96d9fcf7fefb57df67b68a35708dcdf6d1d5b0a6e3fec57f1c689ab5 |
| formula_v1.1.6.npz | 19,431,894 | transformer 权重存档（105 个 npy） | eee1c6afcb87b3ac132f76d21809ebe13ed161d2a414f98d09ef661d47f4ed83 |
| label.skq.23377 | 222,541 | 识别词表（23,376 条） | e9616c61400fcaf8e87bc5d3c8e0c133f5f7e3f84f6463b24f14ff136adf815a |
| ocr_patch.bin | 12,269 | 词首/词中切分补丁表（二进制） | bc85ee280c8eff208c44a2adc46e8d7768fbaee783bf93c40f81b46ae280c44b |
| ocr_patch.bin.md5 | 99 | ocr_patch.bin 的 md5 说明 | cb33beee2de1ca1d8488bbd3fb6aa395685eeb4fd665cac6fc7a9835fcb47fee |
| rk3562.cfg | 1,030 | 模型路由配置 | d5e42df54b7e76de83b9b7696ebddafc0179fd84e49f3a4da1865b4688525f47 |
| stroke_table.txt | 572,534 | 汉字笔顺查表（12,565 行） | e8a6577bef259db33a67a380f6817255495121364588c63eb63eaa0370eeaa36 |
| version.info | 4,225 | 构建版本/commit/29 条 md5 清单 | 04f76804007b283bcc9b77d9708ed34a685b0c8e71be93a19c650ee55aef6ea7 |

**口径说明**：全部 22 个文件的 md5、与 `version.info` 的逐项比对、字节合计见 E-915406d1dde9；`version.info` 自列 md5 之外，21/21 匹配。【确证】任务简报写「10 个模型 + 其他 11 个」，实测非模型为 12 个（差在 `version.info` 自身亦在目录内）。【确证】

## 3. 格式头与结构（RKNN）

- 10/10 模型前 4 字节 `52 4b 4e 4e`（ASCII `RKNN`），偏移 8..11 为 LE u32 `05 00 00 00`，偏移 16..19 为随文件变化的 LE u32（语义未解释）；完整前 32 字节见 E-71913ec714db。【确证】
- 10/10 文件内均可直接 `grep -a` 到明文 RKNN 图描述 JSON（`{'attrs': ...}`）与编译器串 `1.5.1b18+b8dfa714 (compiler version: 1.5.1b18 (3aa716819@2023-07-03T11:20:50))`；层/权重名（如 `conv_cls.0.weight`）亦可读。【确证】→ `.encrypt` 后缀不代表整文件密文；加密段与算法【未知】。
- `libyocr.so` 仅出现符号名 `load_encrypt_file`、`angouka_lite::KeyEncryptor::encrypt_key`、`angouka_lite::TripleDES::d_encrypt_op`（不含任何密钥）；据此推断 `.rknn.encrypt` 存在经该封装装载的路径。【推断】
- detect 模型头内另有目标 I/O 类型提示字符串：`{"output": {"dtype": "int8", "layout": "NCHW"}}` 与 `{"img": {"dtype": "int8", "layout": "NHWC"}}`（原样记录，与 attrs 的 float32 描述的层级关系未验证）。【确证字符串 / 语义未知】

## 4. 张量规格（来自明文 attrs）

下表为 10 个模型的 RKNN attrs 摘要；完整 quant_tab（min/max）见 E-49e47edc7873。

| 模型 | 输入（名字 / shape / dtype / layout） | 输出（名字 / shape） | 预处理 / 量化表要点 |
|---|---|---|---|
| detect | img / [1,3,160,832] / float32 / nchw | output / [1,160,832,2] | range [0,1]；mean [109.078,118.473,121.231]，std [58.395,57.12,57.535]，rgb2bgr false；in/out qtype asymmetric_quantized |
| formula_det | images / [1,3,96,1280] / float32 / nchw | output0 / [1,5,2520] | range [0,1]；mean [0,0,0]，std [255,255,255]；quant_tab 无 qtype，output dtype float16 |
| parag | images / [1,3,160,832] / float32 / nchw | output / [1,2730,6] | range [0,1]；mean [0,0,0]，std [1.0,1.0,1.0]；quant_tab 无 qtype，output dtype float16 |
| rec-32x1280 | input / [1,1,32,1280] / float32 / nchw | output / [1,23377,1,320] | range [0,1]；mean [0.0]，std [255.0]；in/out asymmetric_quantized |
| rec-32x640 | input / [1,1,32,640] / float32 / nchw | output / [1,23377,1,160] | 同上 |
| rec-32x320 | input / [1,1,32,320] / float32 / nchw | output / [1,23377,1,80] | 同上 |
| rec-flow-32x1600 | input / [1,1,32,1600] / float32 / nchw | output / [1,23247,1,200] | 同上 |
| rec-flow-32x640 | input / [1,1,32,640] / float32 / nchw | output / [1,23247,1,80] | 同上 |
| rec-flow-32x320 | input / [1,1,32,320] / float32 / nchw | output / [1,23247,1,40] | 同上 |
| torn-line | net_input / [1,1,32,640] / float32 / nchw | net_output / [1,1] | range [0,1]；mean [0.0]，std [255.0]；output quant 范围约 [0,1] |

**读法**【确证 + 推断】：attrs.output.dtype 一律为 float32（运行时对外张量类型）；`quant_tab.output.dtype` 在 formula_det / parag 为 `float16`（与文件名 `parag-fp16` 吻合，推断 FP16 模型），其余为 float32 且 `qtype=asymmetric_quantized`（推断 INT8 非对称量化）。rec 系列 时间维 = W/4（pro）或 W/8（flow）；torn-line 输出为单标量（推断为断裂概率）。【确证 shape；位宽与后处理语义为推断】

## 5. rk3562.cfg 路由表

原文与逐项表见 E-a63f4c2127ca。【确证】

| cfg 键 | 模型（档位） | 绑定标签 | 在盘 |
|---|---|---|---|
| det_model | orange-detect-v1.0.1-v6.0.2.2.rknn.encrypt | — | 是 |
| paragraph_model | orange-parag-fp16-v6.0.2.2.rknn.encrypt | — | 是 |
| formula_model | orange-formula_det-v9.0.1.0.rknn.encrypt | — | 是 |
| ocr_model_standard[0] | int8_model_lpdarknet_rs512_fc512_hybirdctc_32x640_iter56w_v2.7rm_spp3x3-sim-b20.rknn | label.skq.23500 | **否** |
| ocr_model_standard[1] | int8_model_lpdarknet_rs512_fc512_hybirdctc_32x1600_iter56w_v2.7rm_spp3x3-sim-b20.rknn | label.skq.23500 | **否** |
| ocr_model_pro[0..2] | orange-rec-32x1280 / 640 / 320-v9.0.1.2.rknn.encrypt | label.skq.23377 | 是（3） |
| ocr_model_std_lite[0..2] | orange-rec-flow-32x1600 / 640 / 320-v6.0.2.2.rknn.encrypt | label.skq.23377 | 是（3） |
| torn_line | orange-torn-line-v1.0-v6.0.2.2.rknn.encrypt | — | 是 |

- 去重计数：cfg 列出 12 个互异 `.rknn` 文件名 = 在盘 10 + 不在盘 2；标签引用 `label.skq.23377` 6 次（pro 3 + std_lite 3）、`label.skq.23500` 2 次（不在盘）。【确证】(E-a63f4c2127ca)
- `ocr_model_standard` 两个旧模型与其标签 `label.skq.23500` 均不在快照目录；其回退/废弃状态【未知】。
- **类维不一致**：std_lite（flow）模型输出类维 23,247，但 cfg 给其绑定 `label.skq.23377`（词表 23,376 条）；是运行时截取、模型内嵌标签、还是配置过期，本检查无法判定。【确证 shape + 配置；语义未知】

## 6. label.skq.23377 与查表文件

### 6.1 label.skq.23377（E-c3ca5cc3012f）

- `wc -l -c` = **23,376 行 / 222,541 B**；`awk` 校验序号 `$1==NR` 全通过（0 条错位），均值/序号范围 1..23376，每行「十进制序号 + 空格 + 字符」UTF-8。【确证】
- 首 5 条：`1 一`、`2 乙`、`3 二`、`4 十`、`5 丁`；末 2 条：`23375 𧘈`、`23376 䧢`。【确证】
- 第 8074 行为空格条目（序号 8074 + 空格符 0x20）：前置 8073 为 `%`，后置 8075 为 `A`、8076 为 `B`；全表 `NF<2` 恰 1 条即此空格行。【确证】
- **词表规模 = 23,376 条（不是 23,377）**；文件名中的 23,377 与 rec-pro 输出类维一致，推断为「23,376 条 + 隐含索引 0（CTC blank）」。【确证行数；blank 推断】
- rec-flow 输出类维 23,247（比 23,377 少 130，比 23,376 少 129），与绑定词表的关系【未知】。

### 6.2 其他查表

- `formula_decode_table_v1.1.6.txt`：**8,293 行**，格式「索引 + 空格 + token」，首 3 条 `0 <eol>`、`1 \quad`、`2 一`；末行为 `8215 \prep`，索引不单调（异常原样记录）。【确证】
- `conver.list`：**123 行**，制表符分隔的 LaTeX 命令→显示符号替换表（如 `\times→×`、`\textcircled{1}→①`、`（）→（    ）`）。【确证】`libyocr.so` 含 `/conver.list` 与 `load conver_list` 字符串。【确证】
- `stroke_table.txt`：**12,565 行**，每行「汉字 + 笔顺序列」（如 `一 一一`、`乙 乙㇈`）。【确证】`libyocr.so` 字符串无 stroke_table 引用；`libYoudaoStitch.so` 有 `stroke_table` 字符串命中 ×2。【确证】消费方与用途（笔顺展示/教学）【推断/未知】。

## 7. 公式链路与辅助文件

- **cascade_0507.xml**（50,012 B）：OpenCV `opencv_storage` Haar 级联（stageType BOOST、featureType HAAR、30×30、stageNum 10）。【确证格式】`libyocr.so` 无 `cascade` 字符串，`libYoudaoStitch.so` 有 `cascade_0507` 命中 ×1。【确证】具体检测目标（公式区/字符/其他）【未知】。(E-69bd939ba791)
- **formula_cnn_v1.1.6.param / .bin**：param 头部 `7767517` / `23 23`，23 层 Conv/ReLU/Pooling 序列，`net_input → … → net_output`；.bin 推断为该 ncnn 网络权重（未解包验证）。【param 确证；bin 推断】
- **formula_v1.1.6.npz**（19,431,894 B）：ZIP 内含 **105 个 .npy**，解压总计 19,413,256 B；含 `featureExtractor.ConvNet.*`、`encoder.encoders.3.*`（self_attn.linear_{q,k,v,out}、feed_forward.w_1/w_2、norm1/norm2）、`encoder.after_norm.*`、`predict.weight`（8,493,184 B）与 `predict.bias`（33,304 B）。抽样 `featureExtractor.ConvNet.0.weight.npy` 头为 float32、shape (48,1,3,3)。【确证结构/抽样】
- **formula_det RKNN**：输入 images [1,3,96,1280]，输出 output0 [1,5,2520]，output quant dtype float16；由 `formula_model` 路由。【确证】(E-49e47edc7873)
- **ocr_patch.bin**（12,269 B）：二进制（头 32 B 见 E-69bd939ba791），非纯文本；md5 `4b6ae9572d3dd223cd528d19044aec16` 同时匹配自身 `ocr_patch.bin.md5` 与 `version.info`；.md5 文件注明 `Generate from models/ocr_patch_20220126.txt`。【确证】`libyocr.so` 含 `Word Start Patches`、`Word Middle Patches`、`Patch with start %d, middle %d` 字符串 → 推断为词首/词中切分补丁表，二进制格式【未知】。

## 8. 版本、来源与调用链

**version.info**（4,225 B，43 行，E-cfe95303f841）：version `20251107-v9.0.4.14`；10 个 commit 仓库：`dictpen-3rdparty`、`dictpen-cross-compiler`、`dictpen-utils`、`angouka_lite`、`OCR_DictPen3`、`seg_line`、`dictpen-dictation-check`、`cmake_utils`、`yocr_ncnn`、`transformer-inference`；29 条 md5（lib×2、头文件×1、bin×5、ocr 目录 21）。【确证】

| 库文件 | 字节 | version.info 清单 md5 | 在盘 md5 | 结果 |
|---|---:|---|---|---|
| libYoudaoStitch.so | 1,062,416 | c91e869aa177b07fb7052f853269c495 | 1a671101960996f210fea369bc75dfea | 不一致【确证】 |
| libyocr.so | 9,865,008 | bad98325328ff1ba813d8d556c888867 | bceafbc5944fbdfcc6c26a5794ed2d6f | 不一致【确证】 |
| librknnrt.so | 4,892,776 | （未列入） | ac230a0540acec64553a9871d59a4326 | — |

原因（重建未更新清单 / 部署替换）【未知】；而 ocr 目录 21/21 与清单一致【确证】。`version.info` 中的 `ocr_tools_*` 5 个二进制与 `YoudaoStitch.h` 在已检索路径（/oem、/usr/bin、/usr/local，maxdepth 5）未见。

**调用链（静态重建）**：

```
/usr/bin/miniapp
  ├─ libYoudaoStitch.so ── 引用 cascade_0507 / stroke_table / rk3562；导出 stitchImages、ydstitch_load_ocr_big、yocr_* 符号
  │     └─ libyocr.so
  └─ libyocr.so ── 读取 /rk3562.cfg 路由 → 各 .rknn.encrypt（detect/parag/formula_det/rec-pro/rec-flow/torn_line）
        ├─ librknnrt.so（rknn_init / rknn_query / rknn_inputs_set / rknn_run / rknn_outputs_get / rknn_destroy）
        ├─ ncnn 符号（DetectionOutput、FC_forward、LSTM_forward、load_CaffePara_FCE/LSTM、decode_greed_skq）→ formula_cnn*.param/.bin
        └─ formula_v1.1.6.npz / formula_decode_table / conver.list / ocr_patch.bin；加密符号 load_encrypt_file / angouka_lite
```

- 库名、字符串、符号、`/proc/214/maps` 映射均为【确证】；箭头所示的函数级调用次序、线程模型、模型加载成功与否【未知】——`/proc` 只证明采集时库被映射，不证明 OCR 被调用。
- 采集时 `/proc/214` cmdline 为 `/usr/bin/miniapp`，maps 含 `libYoudaoStitch.so`、`libyocr.so`、`librknnrt.so`。【确证，recorded】

## 9. 精度、输入输出样例与深度判定

- **精度**：10 模型均由 RKNN 1.5.1b18 编译；formula_det、parag 的 output quant dtype 为 float16（parag 文件名含 fp16）；detect、rec-pro、rec-flow、torn-line 的 quant_tab 为 float32 / `asymmetric_quantized`（推断 INT8 量化）。formula npz 抽样权重为 float32 (48,1,3,3)。【确证字段；位宽结论为推断】
- **输入输出样例**：本桶未执行任何 OCR 推理，没有图像输入、识别文本输出或加载日志；样例项记【未知】。
- **深度：II**（静态解剖）。已达 II：文件清单与哈希、格式头与结构、10 个模型张量规格、cfg 路由、调用链静态重建、置信标注、证据索引。【确证】不能到 III 的原因：D 类关键主张中的「输入输出样例」无运行证据；模型加载/解密/量化/识别结果均无实测，`/proc` 映射只覆盖「库被加载」一项；采集为只读，不改变设备状态。按 SPEC §2.1「卡级深度取关键项最低值」取 II。

## 10. 未确认清单

| id | 未确认项 | 现状 | 需要的证据 |
|---|---|---|---|
| U1 | 无输入输出样例 | 未运行推理（深度 II 主因） | 受控 OCR 调用日志 + 输入图/输出文本 |
| U2 | `.rknn.encrypt` 加密边界与算法 | 元数据明文；仅见加密符号名 | 解密装载流程或用例验证 |
| U3 | rec-flow 类维 23,247 与 label.skq.23377 的关系 | 数值不一致已确证 | 运行时取标签逻辑或 rknn_query |
| U4 | cfg 中 `ocr_model_standard` 与 label.skq.23500 缺失状态 | 不在盘 | 打包清单/版本说明 |
| U5 | cascade_0507.xml、stroke_table.txt 的准确消费方与目标 | 仅库字符串引用 | 交叉引用/反汇编或调用日志 |
| U6 | 两库 md5 与 version.info 不一致原因 | 不一致已确证 | 构建记录/发布时间对照 |
| U7 | 量化位宽（INT8/FP16） | 仅 quant_tab 与命名推断 | rknn_query 实测 |
| U8 | formula npz 全量张量 shape/dtype | 只抽样 1 个 npy 头 | 逐条解析 105 个 npy 头 |

覆盖说明：本检查覆盖 `/oem/YoudaoDictPen/output/ocr/` 全部 22 个文件、`/oem/YoudaoDictPen/output/libs/` 中 OCR 相关三库与 `/proc/214` 的 maps/cmdline 快照；未覆盖运行时 OCR 调用与识别结果、其他进程引用，以及已检索路径（/oem、/usr/bin、/usr/local，maxdepth 5）之外的可执行文件。未确认项如上非空。

## 11. Proposal（不改 numbers.json / conflicts.md）

Proposal: numbers.json#ocr_models_referenced_by_cfg 由 11 改为 12（rk3562.cfg 7 个键共列出 12 个互异 .rknn 文件名：在盘 10 + 不在盘 2 个 ocr_model_standard；口径建议写「去重文件名」；ocr_models_on_disk=10 与实测一致）。
Proposal: numbers.json 新增 ocr_dir_files_total=22（10 模型 + 12 其他，151,583,154 B）；任务简报的「其他 11 个」按实测应为 12。
Proposal: numbers.json 新增 ocr_label_entries=23376、ocr_label_space_index=8074、ocr_rec_pro_classes=23377、ocr_rec_flow_classes=23247（label 文件 23376 行；pro 类维 23377 = 23376+隐含 0；flow 类维 23247 与绑定词表不一致）。
Proposal: numbers.json 新增 ocr_formula_decode_rows=8293、ocr_conver_rows=123、ocr_stroke_rows=12565、ocr_formula_npz_arrays=105（均为行数/unzip -l 实测）。
Proposal: 建议 conflicts.md 登记 open 冲突三项——①数值：rec-flow 输出类维 23247 vs cfg 绑定 label.skq.23377；②过期/作用域：cfg 引用 2 个 ocr_model_standard 与 label.skq.23500 但不在盘；③过期：libyocr.so / libYoudaoStitch.so 在盘 md5 与 version.info 不一致。owner 建议：整合编辑/证据管理员，status=open。

## 12. 证据索引与复现

| 证据 ID | 文件（evidence/L6-05/） | 覆盖内容 |
|---|---|---|
| E-915406d1dde9 | 01_inventory.txt | 22 文件 ls/sha256/md5、version.info 比对、字节合计 |
| E-71913ec714db | 02_rknn_headers.txt | 10 模型前 32 B hex、编译器版本、明文元数据观察 |
| E-49e47edc7873 | 03_rknn_specs.json | 10 模型 attrs 输入输出 shape/dtype/layout/mean/std/quant |
| E-a63f4c2127ca | 04_cfg_and_routing.txt | rk3562.cfg 全文、路由表、计数 |
| E-c3ca5cc3012f | 05_vocab_and_tables.txt | label 行数/首尾/8074 空格行、decode/conver/stroke 表 |
| E-69bd939ba791 | 06_formula_and_aux.txt | cascade 头、ncnn param、npz 清单/npy 头、ocr_patch、Stitch 引用 |
| E-cfe95303f841 | 07_version_and_callchain.txt | version.info、库 md5 漂移、libyocr 串、/proc maps、调用链 |

复现说明（全部 `recorded`，设备为只读 SSH；主机、密钥与本机路径已脱敏，基线原始物见 `evidence/pilot/atlas_sample/D_ocr.txt`）：

```sh
# 以只读方式在设备上执行；<KEY>/<DEVICE> 已脱敏
ssh -i <KEY> -p 2222 root@<DEVICE> 'cd /oem/YoudaoDictPen/output/ocr && ls -l && sha256sum * && md5sum *'
ssh -i <KEY> -p 2222 root@<DEVICE> "cd /oem/YoudaoDictPen/output/ocr && for f in *.rknn.encrypt; do od -A n -t x1 -N 32 \"\$f\"; grep -a -o \"\\{'attrs':.{0,1500}\" \"\$f\" | head -1; done"
ssh -i <KEY> -p 2222 root@<DEVICE> 'cd /oem/YoudaoDictPen/output/ocr && wc -l -c label.skq.23377 && awk "NF<2{e++} \$1!=NR{bad++} END{print NR,e+0,bad+0}" label.skq.23377 && unzip -l formula_v1.1.6.npz'
ssh -i <KEY> -p 2222 root@<DEVICE> 'grep -a -o -E "[ -~]{5,}" /oem/YoudaoDictPen/output/libs/libyocr.so | grep -Ei "rk3562|ocr_patch|formula_|conver|label\.skq|orange-|rknn_" | sort -u'
```

> 全部证据为 Tier 1 公开脱敏摘录（不含模型权重、固件镜像、密钥）；`evidence/store` 归档由整合流程统一处理。
