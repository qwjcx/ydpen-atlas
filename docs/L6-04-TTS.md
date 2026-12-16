---
id: L6-04
layer: L6
title: TTS 模型与数据
rubric: D
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 模型与数据
owner: w6
reviewer: ""
evidence: evidence/L6-04/manifest.json
unknowns:
  - 未运行 TTS 推理，无文本输入与音频输出样例（深度止于 II）
  - 未观测 rknn_init 装载日志与运行时 voice/参数选择，6 个音色的选择规则未知
  - 7 个 RKNN 1.4.3b3 模型 attrs 只列输出张量，输入规格仅按同架构模型推断
  - 量化位宽仅据 attrs.quant_tab 与文件名（int8/fp16），未用 rknn_query 实测
  - tts.bin/patch.txt.bin 仅确证字节 XOR 0x41 可解码；消费函数与生效条件未验证
  - .mnn.bin.* 三个文件格式未定（可读文本 + 长度前缀 + YBB 标记，无 MNN 魔数）
  - mecab-darts/model.bin 的作用未知；两套 MeCab 词典的语言覆盖未验证
  - char_word_dict.bin 与 .link 两字节差异的语义未知
  - libytts 的在线 ttsapi 分支是否启用未验证（conf.json online=1）
  - encoder 输出长度（64/192/512）与 decoder 输入（256 步/512 mask）的转换规则未知
  - tts.bin 位于 /userdisk（快照外），仅以只读运行态补采为 127 B，快照同期版本未知
updated_at: 2026-12-15
---

# L6-04 TTS 模型与数据

> 结论：`oem/YoudaoDictPen/output/tts/` 是离线 TTS 的模型与前端数据目录，共 **101 个文件 / 424,073,714 B**：**30 个 RKNN 模型**（6 个音色 × {encoder×3, decoder×1, vocoder×1}，191,336,261 B）、**69 个 `Fontsyd/model/frontend/` 前端文件**（232,728,471 B）、`conf.json` 与 `ko_youxiaoshan/file`。`conf.json` 把 6 个音色各自绑定 5 个 `.rknn`（30/30 在盘且被引用）。消费侧是 `SoundPlayer` → `libytts.so` → `librknnrt.so`；`libytts.so` 字符串同时引用 conf 键、frontend 文件、`tts.bin` 与在线端点；笔上只读探针确认 SoundPlayer(343) 映射 libytts/librknnrt，且 `/userdisk/uresource/localdict/tts.bin` 实际存在（127 B，XOR 0x41 解码为音素表）。

**标注约定**：【确证】= 本轮只读命令、哈希、头部字节或明文解析直接观察；【推断】= 由确证事实按格式/命名/结构惯例推导，未实测；【未知】= 本检查范围内无直接证据。证据 ID 解析到 [manifest.json](../evidence/L6-04/manifest.json)，全部 `recorded`（Tier 1 公开脱敏摘录）。

## 1. 关键发现

1. **目录口径**：`oem/YoudaoDictPen/output/tts/` 实测 101 个常规文件、无符号链接，字节合计 424,073,714 B；与 `numbers.json#l3_04_engine_data_dir_files` 的 `tts=101` 及其 note 的 424,073,714 B 一致。【确证】(E-f0255536459a, E-b1bbfe9726e5) 其中 30 `.rknn`（191,336,261 B）、69 frontend（232,728,471 B）、`conf.json` 8,647 B、`ko_youxiaoshan/file` 335 B。【确证】
2. **6 音色路由**：`conf.json`（8,647 B，SHA-256 `a45577518f…`）含 `system`（`model_date=2024.06.28`、`model_description=v1.0.11_3562`，options：`frontend_thread=rv1106_128m_p6_df39ccdc1`、`online=1`）与 `models[6]`：cn/youxiaoqin、cn/youxiaopi、en/youxiaoke、jp/youxiaoying、ko/youxiaoshan、en/youxiaokai；每项 5 个路径键（encoder_path、encoder_path1、encoder_path2、decoder_path、voc_path），30 个互异路径全部在盘、30 个 `.rknn` 全部被引用，6 项 options 完全相同（20 个键）。【确证】(E-f652d202c750) 文件名中的 `int8`/`fp16`/`24k` 与 attrs 的量化 dtype、`hop_size=384` 吻合 → 推断模型为 int8 量化声学模型、fp16 声码器、24 kHz 输出。【确证字段/推断语义】
3. **RKNN 明文规格**：30/30 文件以 `RKNN` 开头，头部为明文 RKNN 容器（非 `.encrypt`），偏移 516–748 B 处可读到 Python-repr 形式的 `attrs` + `quant_tab`，编译来源 `ONNX`、目标 `rk3562`。23 个由 RKNN 编译栈 `1.5.1b18` 产出、7 个由 `1.4.3b3` 产出（`en_youxiaokai` 的 3 enc + dec，`jp_youxiaoying` 的 3 enc）；1.4.3b3 的 attrs 只含输出张量。【确证】(E-a2b2ea43da88, E-ac8ebf615527) 文件头偏移 8..11 的 u32 为 5（1.5.1b18）或 4（1.4.3b3），偏移 12..15 为 0，偏移 16..19 随文件变化（语义未知）。【确证】
4. **张量形态一致**：encoder 输入 `phoneme` `[1,L]` int64 + `text_mask` `[1,L]` bool（L=64/192/512；`en_youxiaoke` 另有 `spkid` `[1,L]` int64），输出 `encoder_output` `[1,L,256]` float32 + `duration` `[1,L]` float32；decoder 输入 `extended_encoder_output` `[1,256,256]` float32 + `mel_mask` `[1,512]` bool，输出 `melspec` `[1,40960]` float32；vocoder 输入 `[1,80,1,140]` float32，输出 `[1,1,1,53760]` float32（quant output dtype float16）。【确证】(E-a2b2ea43da88) 40960=80×512、53760=140×384 与 `hop_size=384`、`24k` 文件名 → 推断 80-bin mel、512 帧、voc 每块 53,760 样本（24 kHz 约 2.24 s）。【推断】
5. **前端是混合格式集**：13 个 OpenFST 二进制 `.fst`（magic 0x7eb2fdd6，`vector`/`standard`，version 2）；两套 MeCab 词典（`frontend/sys.dic` 51,401,626 B + `matrix.bin` 1377×1377；`frontend/mecab-darts/sys.dic` 41,211,294 B + `matrix.bin` 3822×2693 + `model.bin` 10,583,428 B）；6 个 int8 量化 NPZ（共 230 个 npy，如 21128×128 / 30522×128 词嵌入、1–2 层 encoder、classifier 头）；若干文本规则/词表与 3 个 `.dat` 英文词典。【确证】(E-874b8d939861, E-add481b5d0f2) `libytts.so` 字符串逐一命中这些文件名/目录（`conf.json`、`frontend/`、`*.fst`、`matrix.bin`、`engdict.dat`、`model_*.npz`、`front_zh_*.mnn.bin…`）。【确证】(E-f50f6a9d28a7)
6. **两个 XOR 0x41 混淆表**：`frontend/patch.txt.bin`（968 B）逐字节 XOR 0x41 后得到 NUL 分隔的 `(lang, voice, 输入音素串 → 输出音素串)` 修正表（如 `zh_uk_2\0youxiaoqin\0…`、`zh\0youxiaoqin\0[ay1] [m] engsp1 uang1 engsp1 iong1 sp3\0[AY1] [M] …`）；`/userdisk/uresource/localdict/tts.bin`（127 B，快照外，`libytts.so` 硬编码 `/oem/YoudaoDictPen/output/localdict/tts.bin`）同样 XOR 0x41 可得 `zh\0youxiaopi\0d a4 sp0 j ie2 sp0 j ie5\0…`。【确证解码结果/推断用途为 TTS 前端读音修正表】
7. **调用链**：`SoundPlayer`（`.so` 导入 6 个 libytts 符号）→ `libytts.so`（导出 10 个，`tts_preInit`/`tts_init`/`push_text`/`tts_get_wave`/`synth_stop`/`tts_release`…）→ `rknn_init/query/inputs_set/run/outputs_get/release` + `librknnrt.so`；`libytts.so` 内另有 `dlopen` 与 `https://openapi.youdao.com/ttsapi` 字符串。笔上只读：`/proc/343/maps` 含 `libytts.so` 与 `librknnrt.so`，探针时刻 fd 13 → `frontend/latex_rule.txt`。【确证】箭头所示的函数级调用顺序与模型装载成功与否【未知】。

## 2. 文件清单与哈希

### 2.0 总量与分类

| 类别 | 文件数 | 字节 | 说明 |
|---|---:|---:|---|
| `.rknn`（声学+声码器模型） | 30 | 191,336,261 | `Fontsyd/model/<voice>/`，6 音色 × 5 |
| `Fontsyd/model/frontend/` | 69 | 232,728,471 | 规则/词典/小模型/表 |
| 其他 | 2 | 8,982 | `Fontsyd/model/conf.json` 8,647 + `ko_youxiaoshan/file` 335 |
| **合计** | **101** | **424,073,714** | 与 numbers.json `l3_04_engine_data_dir_files.tts=101` 一致 |

音色分组小计（【确证】E-b1bbfe9726e5）：

| 目录 | 文件数 | 字节 | 备注 |
|---|---:|---:|---|
| cn_youxiaopi | 5 | 25,599,614 | voc 名为 `npu_voc140_…float16_20240605.rknn` |
| cn_youxiaoqin | 5 | 25,602,750 | 2023 年 2 月批次 |
| en_youxiaokai | 5 | 27,348,995 | enc×3+dec 为 1.4.3b3，voc 为 1.5.1b18 |
| en_youxiaoke | 5 | 25,878,557 | enc 含 `spkid` 输入 |
| jp_youxiaoying | 5 | 43,500,051 | enc×3 为 1.4.3b3 |
| ko_youxiaoshan | 6 | 43,406,629 | 5 rknn（43,406,294 B）+ `file` 335 B 重命名脚本 |

### 2.1 30 个 RKNN 模型（`Fontsyd/model/`）

| 文件 | 字节 | 编译器 | sha256 |
|---|---:|---|---|
| cn_youxiaopi/am_dec_cn_youxiaopi_20240605_int8_256.rknn | 5,137,292 | 1.5.1b18 | 3773fe76a0cce6eccfbda3a2a19555e815a528879af035c38e133e05ca4fc775 |
| cn_youxiaopi/am_enc_cn_youxiaopi_20240605_int8_192.rknn | 5,887,911 | 1.5.1b18 | 1513ec2fac874e69e9a7961ebc81bcc29b2ac84121503414d1a5e3091f6630f1 |
| cn_youxiaopi/am_enc_cn_youxiaopi_20240605_int8_512.rknn | 6,659,431 | 1.5.1b18 | 6a143ba53765601ceafc44fc740f37a7ce6d3d7fbae3e5317e80810cedddfe88 |
| cn_youxiaopi/am_enc_cn_youxiaopi_20240605_int8_64.rknn | 5,573,411 | 1.5.1b18 | 6e4e2ba5507374b95febf13fee91d5c95232497a4057f6466cac19ab51de50be |
| cn_youxiaopi/npu_voc140_cn_youxiaopi_24k_float16_20240605.rknn | 2,341,569 | 1.5.1b18 | 35e4b2c96bee7beba33749d7adf09f8c2aee37acb03179e0108e8375d9b1f562 |
| cn_youxiaoqin/am_dec_cn_youxiaoqin_20230208_int8_256.rknn | 5,137,292 | 1.5.1b18 | fd24d8ddd63aa218453b1befef94739ec50fa959fae602969d66d98acedbb70e |
| cn_youxiaoqin/am_enc_cn_youxiaoqin_20230208_int8_192.rknn | 5,887,911 | 1.5.1b18 | a9e98c44a2d3ad9722becc4c3702e55b2becf36147fab4381c44099097162a78 |
| cn_youxiaoqin/am_enc_cn_youxiaoqin_20230208_int8_512.rknn | 6,659,431 | 1.5.1b18 | 4198d468a7eed57383982dcbcf0f4e498c4bba1731185dd3d962c2f73059cb8d |
| cn_youxiaoqin/am_enc_cn_youxiaoqin_20230208_int8_64.rknn | 5,573,411 | 1.5.1b18 | 305ae66f5f787dc6e061bd5332a1ca6765910704f2e5a1dbe139c9a2013af044 |
| cn_youxiaoqin/voc_cn_youxiaoqin_20220620_24k_fp16_2d.rknn | 2,344,705 | 1.5.1b18 | 532c559702dc502015ce5bc71930ae8a8ba2089eaef1591803df654c294eefb3 |
| en_youxiaokai/am_dec_en_youxiaokai_20221117_int8_256.rknn | 4,984,907 | 1.4.3b3 | 4aa0fb3b028f3e31f60aea32c5c3634ea11be74a788a6844cbaed9a797ca28c5 |
| en_youxiaokai/am_enc_en_youxiaokai_20221117_int8_192.rknn | 6,346,729 | 1.4.3b3 | b7331f6a1609cf382d78cb890795d0f529de2e0a6ae03d18de924645351205ea |
| en_youxiaokai/am_enc_en_youxiaokai_20221117_int8_512.rknn | 7,998,057 | 1.4.3b3 | 23d7f8d5e5a899b16cd20fb5085fb857505eb3be68d2e2a35b920405a0416585 |
| en_youxiaokai/am_enc_en_youxiaokai_20221117_int8_64.rknn | 5,675,813 | 1.4.3b3 | 7d939b7f0caf56968fda299a10a83b2c75f71c4e3b1fed2f27a6a62369c8d981 |
| en_youxiaokai/voc_en_youxiaokai_20221117_24k_fp16_2d.rknn | 2,343,489 | 1.5.1b18 | 2bac1a369d4c073f6c28efcdc969581d2c9fba768fb0f597fa490a37cd128f6b |
| en_youxiaoke/am_dec_en_youxiaoke_20230104_int8_256.rknn | 5,137,356 | 1.5.1b18 | 744bbddcedc4354e2ca262763f61572c63f3efe28de10e142eccdaf82cdca2f0 |
| en_youxiaoke/am_enc_en_youxiaoke_20230104_int8_192.rknn | 5,979,143 | 1.5.1b18 | 3dcc7aa73484e825352da6795e104f08264a466ca2b543e5c2ae785412b0e3ae |
| en_youxiaoke/am_enc_en_youxiaoke_20230104_int8_512.rknn | 6,758,023 | 1.5.1b18 | 77b757e77fb45e229b278c9ad60e7ce05ecc998e9fb14d44b114a3fe67640a24 |
| en_youxiaoke/am_enc_en_youxiaoke_20230104_int8_64.rknn | 5,659,330 | 1.5.1b18 | d73ab3484ae439202abcc07ee3aea89934cf70d2e8777d5d44dd745a0043e832 |
| en_youxiaoke/voc_en_youxiaoke_20220715_24k_fp16_2d.rknn | 2,344,705 | 1.5.1b18 | ce826ed7d9c2662f1d385dc672916f8351c563089227e02427a4639108b2781f |
| jp_youxiaoying/am_dec_jp_1117_int8_256.rknn | 9,263,730 | 1.5.1b18 | 9662da9843e325e0911aadeb30cfb67ab5b03fcb7104b74afb61253e83510450 |
| jp_youxiaoying/am_enc_jp_1117_int8_192.rknn | 10,538,444 | 1.4.3b3 | 31db47175c75cab45858036702945862f75f6a1fd9cb7024dce07887668c555f |
| jp_youxiaoying/am_enc_jp_1117_int8_512.rknn | 11,030,156 | 1.4.3b3 | becfe994413067eefea119831a68fcece0337c6587f5318b7a282fb56be4c415 |
| jp_youxiaoying/am_enc_jp_1117_int8_64.rknn | 10,326,152 | 1.4.3b3 | 1c1e6a6a8ca17be376f2820d1cb1beb6d093c1e58c3a408e6bd312d8a81ea04e |
| jp_youxiaoying/voc_jp_youxiaoying_20221117_24k_fp16_2d.rknn | 2,341,569 | 1.5.1b18 | 4dac25c8e106028741b35cce1eee3e1f24c62baf367b6971d58d8bcdb533eef0 |
| ko_youxiaoshan/am_dec_ko_youxiaoshan_int8_256.rknn | 9,263,730 | 1.5.1b18 | 022c5d5f56537101ba1619a3a16204575ee67267dce01485d8ae3bdfd482a45d |
| ko_youxiaoshan/am_enc_ko_youxiaoshan_int8_192.rknn | 10,514,189 | 1.5.1b18 | 22455e3d06d996e536852ab155f03ac3ec574e4038a0228d91cc65cf03b0cb9c |
| ko_youxiaoshan/am_enc_ko_youxiaoshan_int8_512.rknn | 10,931,789 | 1.5.1b18 | 049384dfef2fbac0c272a23292bca4dfd7f46db550d8249d350ee2f85cd69f31 |
| ko_youxiaoshan/am_enc_ko_youxiaoshan_int8_64.rknn | 10,351,881 | 1.5.1b18 | 7900e9a4feeb353bef3b7d9f6545246c6ff8667522a06ef3fe62dd9d63a9cc06 |
| ko_youxiaoshan/voc_ko_24k_fp16_2d.rknn | 2,344,705 | 1.5.1b18 | c2074b754d2cc78cebfde1b02b7b8496b34708f221eae9f06cb4752ec85a5c22 |

（表内 30 行均为 `Fontsyd/model/` 下相对路径；全部【确证】E-f0255536459a、E-a2b2ea43da88）

### 2.2 frontend（69 个文件，`Fontsyd/model/frontend/`）

类型分布【确证】(E-b1bbfe9726e5)：fst 13 / txt 12 / link 9 / bin 8 / npz 6 / def 4 / dic 4 / dat 3 / uk 2 / us 1 / lnik 1 / bak 1 / csv 1 / 无扩展名 2 / merge_dyz_table 1 / v4 1。

| 文件 | 字节 | sha256 |
|---|---:|---|
| Date_new_concat.fst | 92,944 | 8dee06b020f4acd43244f5070eef0c9bccdd76c2fcc7280401d5480875d295b6 |
| Fraction_in_concat.fst | 83,876 | ff78bcb558e5a2cd9ceaed1986b0ed1bb885de55b118ef485be9fc7454d572a1 |
| Ordinal_concat.fst | 30,716 | ad50196c6a34d0c9988cca7e4dacff6d5594ccf89b3c4b92c5b642b92eff24fb |
| Time_concat.fst | 36,304 | 53305a0dab16efea5e28252027fbdabf422069ec5499e788ed707a4802d70c9c |
| U+11xx.txt | 7,910 | cc78a12c193d145e954ab6db35fac649849002a89ca74420a2d9ebde70245df5 |
| U+31xx.txt | 2,543 | e0131f2782de6d6ce94efaca332e1a44dafa47b7662504e7d86604f7b06320ca |
| abbr_concat.fst | 11,894 | 01c042d76932fef8bf2e68149166f72802de030d754b2ef0940161f042637000 |
| abbr_concat.fst.bak | 11,950 | 8e8b76ecc46405a45ab8010aaa25577987f6ebb250455e44bc86418ca477b413 |
| bert_prosody_eng.bin.uk | 14 | 8dfc8ab412a6079a0fad8abdf1b57fbf19fbf6634997e462907c9fe9fa9dae24 |
| bert_prosody_eng.bin.us | 14 | 8dfc8ab412a6079a0fad8abdf1b57fbf19fbf6634997e462907c9fe9fa9dae24 |
| char.bin | 262,496 | 1a3ade6a84c0e6b1cfbd04f3803f32aefe37139724359f2a6cc72abf68099b06 |
| char_word_dict.bin | 6,258,463 | 6cdb6cb67f4a4f7e53ff6b34119008f2ae5286c6af2bcc3eaa981a75a70ecdb2 |
| char_word_dict.bin.link | 6,258,463 | 6fe723974bfd6ec5e04c30157caaa616b46d439df63d3b08fe44f0cc46e3bd34 |
| currency_unit_plural_concat.fst | 57,636 | ec943d672122d86634410e2d09d2d69f7cd145fb08696cc5679a7b20932f6977 |
| currency_unit_singular_concat.fst | 60,772 | b18b91d1ec034196854102e9aea7869d345d0e7156a467451bea16c9d072193b |
| decimal_concat.fst | 31,728 | b894e6b3f7117119084185ee7d0f0ec286bdd7b6899c776968a0e4afb1b621b9 |
| decimal_integer_concat.fst | 6,420 | 1dccf7d8bd76d24dba436cb66a4a484ec59de776fbe6c2dc032076922f3ecbb1 |
| digit_kmbt_concat.fst | 7,332 | 581f6ba256c5c3a61857de050d5abcc1da118c364f53045ffdbd7a5b580eab46 |
| en_ko.txt | 1,258,289 | 12eb147528a0226f6f224c40a3b29feeafd912540ff41466cfcd7db0107bba85 |
| en_ko.txt.bin | 1,253,160 | bbf9c404794d255a32d8b6837e2efee64da53214785ee8b14707f80a92ec4628 |
| eng_t2s.txt | 19 | 487ae01837b9d699ff00900632bd9f742c1b49c83412cb6eefdc9c23e3d80532 |
| engdict.dat | 3,218,349 | 05c7333eb74a895d61ed5fba89f77ed6ec93f7dd89e3fb4675ce1d0129780654 |
| engdict.dat.link | 3,218,349 | 05c7333eb74a895d61ed5fba89f77ed6ec93f7dd89e3fb4675ce1d0129780654 |
| england_engdict.dat | 3,044,249 | b78d10a93991c8a9c70210bff6e3c36eaf594357f5c46d201edd0f3612bb8eb5 |
| england_engdict.dat.link | 3,044,249 | b78d10a93991c8a9c70210bff6e3c36eaf594357f5c46d201edd0f3612bb8eb5 |
| england_engdict_nowfst.dat | 2,251,867 | d03decd77b9310763e444f1f1679731c6a87b634bde875d104d6347fb71b1404 |
| england_engdict_nowfst.dat.link | 2,251,867 | d03decd77b9310763e444f1f1679731c6a87b634bde875d104d6347fb71b1404 |
| front_zh_singlealbert_g2p_prosody.mnn.bin.deletejb.serialize.multi_prosody_pos.merge_dyz_table | 8,970,586 | 22e2bc7dc55c73928f51e730c75e97f9aabc8793e7905c620c9113308f55ac86 |
| homographmodel.mnn.bin.uk | 261,665 | 99670cc279a9cfc875478d1b7f9cf473ab7ff27a4aaffa3071421a602e15a894 |
| homographmodel.mnn.bin.xcx.v4 | 262,459 | 1e536ece2dc10818898fa8f7d312bf31ca6d20f4206990cc348500f8dcdc85a6 |
| idioms.txt | 2,399 | 74f29e73defe64ff1005d78f82ee2e461a0d869081f9f66198a256b51e4f755e |
| latex_rule.txt | 3,220 | 571d00560f40e74c423c11b0230d274d41c04057898de7fe3afea14a15d5d7ff |
| matrix.bin | 3,792,262 | 0bc1006d5ca9ab9414600c5be7e315dc361622284c7d2e0fb87d4e263c69f0f9 |
| mecab-darts/char.bin | 262,560 | 3d23b2d8f416f2c04f16cef28a1733f6634d0db004bb164d95ea88df3c6fe8db |
| mecab-darts/dicrc | 1,419 | f8451a62428211d5af66ec59adf918ac9e4766e4f6c59da1a149c547c08f5df8 |
| mecab-darts/left-id.def | 76,393 | 1069548642547be316a56c8c7af641855f2611f9ee22b63ebb8bede55767f1d0 |
| mecab-darts/matrix.bin | 20,585,296 | e558a8064721b4492c465f9ed55dabd5655257b63bbe68fb15bf7d054bb5a7cc |
| mecab-darts/model.bin | 10,583,428 | 280f55219aef084b97d0545861a92e488fff048ce81ed3be5dce9dda3198c9e9 |
| mecab-darts/pos-id.def | 1,550 | 650137376848e2fdafa6c73583bab85d1a90409859a56f6d89acc3caa0fe88b9 |
| mecab-darts/rewrite.def | 2,479 | b498893b6cdd7d7d3bb6f56e34efa3d848a31d384d3225c6971439a6f63b2739 |
| mecab-darts/right-id.def | 114,511 | 7827bb62ffb6674ccc1badde69b172b69b97533da2d813c1d357179cf3f32959 |
| mecab-darts/sys.dic | 41,211,294 | 7343b65a8ed316c5dc20b5ce645779decb49caeaa9f0503e92cdac1f33b169ab |
| mecab-darts/unk.dic | 1,530 | 14a1ab48d74934c333f64b1ba510503b51cc0d169e21124a99ffff2e26a44240 |
| model.uk.fst | 9,909,582 | 0b85684ac2fb31f29e7b4ee2fd36942ba5e15158ba81254884e95cc8817912a7 |
| model.uk.fst.lnik | 9,909,582 | 0b85684ac2fb31f29e7b4ee2fd36942ba5e15158ba81254884e95cc8817912a7 |
| model_dyz_int8.npz | 3,329,187 | af2cae423b9502f0e119f5e4a5b16dd93bb160888d7e2e645dc39d16f1752a48 |
| model_dyz_int8.npz.link | 3,329,187 | af2cae423b9502f0e119f5e4a5b16dd93bb160888d7e2e645dc39d16f1752a48 |
| model_homograph_int8.npz | 4,407,019 | fd12a008ace5bc6f07d4bbff27509182d5b2358ce3c82c639291be3e83c9d2f2 |
| model_homograph_int8.npz.link | 4,407,019 | fd12a008ace5bc6f07d4bbff27509182d5b2358ce3c82c639291be3e83c9d2f2 |
| model_homograph_int8.uk.npz | 4,472,285 | 5c82939bf3a5b10d811b258489e8c4c61837fa24b1bd6b595908b68ccf79ff95 |
| model_homograph_int8.uk.npz.link | 4,472,285 | 5c82939bf3a5b10d811b258489e8c4c61837fa24b1bd6b595908b68ccf79ff95 |
| model_multi_prosody_pos_int8.npz | 4,565,321 | 053407f8f424644814c0ff79e5772de1b4b974cf8fcf2f47c1e2275d0837e5ca |
| model_multi_prosody_pos_int8.npz.link | 4,565,321 | 053407f8f424644814c0ff79e5772de1b4b974cf8fcf2f47c1e2275d0837e5ca |
| model_prosody_en_int8.uk.npz | 4,385,197 | 0175c14572e5fec59cb092897063da0ffa66ec14c626bb9667cbcbee62ced7b1 |
| model_prosody_en_int8.us.npz | 4,385,197 | 0175c14572e5fec59cb092897063da0ffa66ec14c626bb9667cbcbee62ced7b1 |
| patch.txt.bin | 968 | bf305977c7d0f49956c103ede2673d9169668d585bc431cc805cbe88d3d625f1 |
| phone_ids.txt | 187 | 178b9e82c7e9570412cd36136db4dae5860fa4f7bd442c3a4a3632c204076588 |
| rule | 77,465 | a106c3dce8ad450d2a95d1abf0764f425f3c71529414b82d5ddc0297800d2498 |
| rule.link | 77,465 | a106c3dce8ad450d2a95d1abf0764f425f3c71529414b82d5ddc0297800d2498 |
| rules.txt | 14,803 | b7e6b3ddeec1b1406aac0ba98665da9921a2088faaf4843a1f8120e83c4ce33f |
| sys.dic | 51,401,626 | 307c81db180500bd9b677e3d5dccdb60ad2f8e4739fb00b523e29a73bb49f192 |
| table.csv | 5,396 | 4602e03b1c445c51292e87aae5a9dc2fb2e73f78be6d3d4529209bbf30cc89e2 |
| tn_rules.txt | 6,715 | ef51c8b4e68eab38359de8e10248541914ab609ee02606a98975e7645c3b7be2 |
| tokens.txt | 240 | 467cf6ea6af88f6980e1ea11a2543664620aaee0c17368619a8d92b86933141c |
| tokens_jsut.txt | 133 | 2f6130b6c968fddd103006e714f3d1011a6977da648476563881009839ca24c0 |
| unit_plural_concat.fst | 54,340 | 6b165c885ead6141dbac5218e0b6b241556cf6d243cbbb2c94f33eca000b69d3 |
| unit_singular_concat.fst | 53,640 | ac0ffa2d591caffa0cc9d04044d4fa6d978e39caa8c34f933195e6d1bd33269c |
| unk.dic | 3,026 | b4fe2f513880407eea4937bdc713c7f11bd3475d052b9a57bad7496677fd00d8 |
| vocabulary.txt | 361 | 43dd0e958fa643dbbfce490306b291e48a0419fcc6fa3c7e3c6fca4ba5ba4e40 |

### 2.3 其余 2 个文件

| 文件 | 字节 | sha256 | 说明 |
|---|---:|---|---|
| Fontsyd/model/conf.json | 8,647 | a45577518f005eedd979d759d3ce5e087abae99868e98242960f586ecdb5fffb | JSON；6 音色路由（§3）【确证】 |
| Fontsyd/model/ko_youxiaoshan/file | 335 | 87ecd6df333c44dfe97a7a1a1169710e24b08645852b8a2a3e8d3bfb96d70ca0 | 4 行 `mv` 重命名说明（把 20220623 批次文件改名为现名，含 `mv ... am_enc_..._64.rknn` 双空格）；非可执行脚本标志，用途推断为打包期备忘【确证内容/推断用途】(E-874b8d939861) |

### 2.4 重复与备份文件

- 共 11 组相同 SHA-256【确证】(E-b1bbfe9726e5)：`bert_prosody_eng.bin.uk` = `.us`；`model_prosody_en_int8.uk.npz` = `.us.npz`；`engdict.dat` = `.link`；`england_engdict.dat` = `.link`；`england_engdict_nowfst.dat` = `.link`；`model.uk.fst` = `.lnik`；`model_dyz_int8.npz` = `.link`；`model_homograph_int8.npz` = `.link`；`model_homograph_int8.uk.npz` = `.link`；`model_multi_prosody_pos_int8.npz` = `.link`；`rule` = `rule.link`。
- **例外**：`char_word_dict.bin`（6,258,463 B）与 `char_word_dict.bin.link`（同大小）内容仅相差 **2 字节**（首个差异偏移 306,649），SHA-256 不同。【确证】(E-874b8d939861) 语义【未知】。
- 10 个 `.link`/`.lnik` 文件均为常规文件（非符号链接），与 base 文件同大小；`.link` 更可能是分语言/分场景的副本；依据仅命名与内容，【推断】。

## 3. conf.json 路由

全文见 E-f652d202c750。`system.model_date=2024.06.28`、`model_description=v1.0.11_3562`；`system.options`：`frontend_thread=rv1106_128m_p6_df39ccdc1`、`online=1`。【确证】

| lang | tone | encoder (192) | encoder1 (64) | encoder2 (512) | decoder (256) | vocoder |
|---|---|---|---|---|---|---|
| cn | youxiaoqin | am_enc_…_20230208_int8_192 | …_64 | …_512 | am_dec_…_20230208_int8_256 | voc_cn_youxiaoqin_20220620_24k_fp16_2d |
| cn | youxiaopi | am_enc_…_20240605_int8_192 | …_64 | …_512 | am_dec_…_20240605_int8_256 | npu_voc140_cn_youxiaopi_24k_float16_20240605 |
| en | youxiaoke | am_enc_…_20230104_int8_192 | …_64 | …_512 | am_dec_…_20230104_int8_256 | voc_en_youxiaoke_20220715_24k_fp16_2d |
| jp | youxiaoying | am_enc_jp_1117_int8_192 | …_64 | …_512 | am_dec_jp_1117_int8_256 | voc_jp_youxiaoying_20221117_24k_fp16_2d |
| ko | youxiaoshan | am_enc_ko_youxiaoshan_int8_192 | …_64 | …_512 | am_dec_ko_youxiaoshan_int8_256 | voc_ko_24k_fp16_2d |
| en | youxiaokai | am_enc_…_20221117_int8_192 | …_64 | …_512 | am_dec_…_20221117_int8_256 | voc_en_youxiaokai_20221117_24k_fp16_2d |

（上表为缩写；完整路径见 E-f652d202c750。6 项 `models[]` 均带 `input_scale=0.0`、`mask_scale=0.0` 与 20 个 `options`，20 键在各音色间取值完全相同【确证】。）

`options` 关键值【确证】：`volume=1`、`lang_speed=1.1`、`acoustic_thread=1`、`vocoder_thread=1`、`encoder_output_len=256`、`do_open_am_streaming=0`、`am_streaming_chunk_size=50`、`am_streaming_left_context=10`、`am_streaming_right_context=10`、`am_streaming_last_chunk_minimum_len=25`、`voc_chunk_size=100`、`voc_chunk_step=100`、`hop_size=384`、`chunk_begin_frame=20`、`chunk_end_frame=20`、`chunk_size_to_next=20`、`tst_set_model=1`、`tst_speed=0.75`、`tst_pitch=0`、`enable_set_big_core=true`。

- 路由一致性：30 个路径键值互异，30/30 在盘，盘上 30 个 `.rknn` 全部被引用（0 缺失 / 0 未引用）。【确证】(E-f652d202c750)
- `encoder_output_len=256` vs encoder 的 3 个长度档（64/192/512）与 decoder 输入 `extended_encoder_output` `[1,256,256]`、`mel_mask` `[1,512]` 的对应/转换规则【未知】（U10）。
- `frontend_thread` 值写作 `rv1106_128m_p6_df39ccdc1` 而 `model_description` 为 `v1.0.11_3562`（RK3562）；该值仅作记录，不代表运行在 RV1106，语义【未知】。

## 4. RKNN 格式头与张量规格

### 4.1 容器头（30/30）【确证】(E-a2b2ea43da88)

- 偏移 0..3：`52 4b 4e 4e`（ASCII `RKNN`）。
- 偏移 4..7：`00 00 00 00`；偏移 12..15：`00 00 00 00`。
- 偏移 8..11：LE u32 = **5**（23 个，编译器 1.5.1b18）或 **4**（7 个，编译器 1.4.3b3）→ 推断为容器/图格式版本字段。
- 偏移 16..19：随文件变化的 LE u32（示例：2,341,569 B 的 `cn_youxiaopi` voc 为 2,340,480；5,887,911 B 的 enc_192 为 5,886,208）；语义【未知】。
- 文件内 400–900 B 范围 30/30 出现 `ONNX` 串与 `rk3562` 串；编译串 `compiler version: 1.5.1b18 (3aa716819@2023-07-03T11:20:50)` 或 `1.4.3b3 (6c1…)`（完整串见 E-ac8ebf615527）。
- 明文 `attrs`（Python-repr dict）+ `quant_tab` 位于偏移 516–748 B，全部 30 个可 `ast.literal_eval` 解析；**不是** `.encrypt` 密文（与 OCR 桶的 `.rknn.encrypt` 不同）。

### 4.2 张量规格（attrs 实测）

| 子模型 | 输入（name / shape / dtype） | 输出（name / shape / dtype） |
|---|---|---|
| encoder（L=64/192/512） | `phoneme` `[1,L]` int64；`text_mask` `[1,L]` bool；**仅 en_youxiaoke** 另有 `spkid` `[1,L]` int64 | `encoder_output` `[1,L,256]` float32；`duration` `[1,L]` float32 |
| decoder（256） | `extended_encoder_output` `[1,256,256]` float32；`mel_mask` `[1,512]` bool | `melspec` `[1,40960]` float32 |
| vocoder（6 个） | `input` `[1,80,1,140]` float32 | `output` `[1,1,1,53760]` float32 |

**覆盖范围**：23 个 1.5.1b18 模型的 attrs 明确列出输入与输出；7 个 1.4.3b3 模型（en_youxiaokai enc_64/192/512 + dec、jp_youxiaoying enc_64/192/512）的 attrs **只列输出**（`encoder_output`/`duration` 或 `melspec`），输入规格不在 attrs 中；上表这两族的输入是按同架构 1.5.1b18 模型补齐的【推断】，不是直接观察。【确证输出/推断输入】(E-a2b2ea43da88)

**role 推断**：`am_enc_*` → 文本音素编码（产出 `encoder_output` 与 `duration`）→ `am_dec_*` 由 `extended_encoder_output`+`mel_mask` 产出 `melspec` → `voc_*`/`npu_voc*` 由 mel 帧 [80×140] 产出波形 [53,760] 样本。40960=80×512、53760=140×384（`hop_size=384`）、文件名 `24k` → 24 kHz、约 2.24 s/块。【推断】

### 4.3 量化字段（quant_tab 实测）

| 模型组 | 数量 | 输出量化字段（quant_tab dtype / qtype） | 文件名字面 |
|---|---:|---|---|
| cn_youxiaopi、cn_youxiaoqin、en_youxiaokai、en_youxiaoke 的 enc×3 + dec×1 | 16 | float32 / `asymmetric_quantized` | `int8_*` |
| jp_youxiaoying、ko_youxiaoshan 的 enc×3 + dec×1 | 8 | float16 / （无 qtype） | `int8_*` |
| 6 个 vocoder | 6 | input float32 / 无；output float16 / 无 | `fp16`、`float16` |

- 16+8+6 = 30【确证】(E-a2b2ea43da88)。`qtype=asymmetric_quantized` + 文件名 `int8` ⇒ 推断权重 INT8 非对称量化；jp/ko 与 voc 输出字段为 float16（quant_tab dtype）⇒ 推断 FP16 权重/输出。**均为推断，未用 rknn_query 或反量化实测**（U4）。
- 各模型 `input_scale`、`mask_scale` 在 conf.json 中为字符串 `"0.0"`；`quant_tab` 对部分模型给出 min/max 量化范围（如 cn_youxiaopi enc_192 encoder_output min −15.93 / max 18.14），全量见 E-ac8ebf615527。【确证】

## 5. 前端数据格式（69 文件）

### 5.1 OpenFST 规则网络（13 个 `.fst`，10,437,184 B）【确证】(E-874b8d939861)

13 个 `.fst` 头部一致：`d6 fd b2 7e 06 00 00 00 76 65 63 74 6f 72 08 00 00 00 73 74 61 6e 64 61 72 64 02 00 00 00 03 00 00 00 …` → LE u32 `0x7eb2fdd6`（OpenFST kFstMagicNumber），`vector`（6 字符）FST 类型、`standard`（8 字符）弧类型、version 2、flags 3。文件名：`Date_new_concat`、`Fraction_in_concat`、`Ordinal_concat`、`Time_concat`、`abbr_concat`（另有 `.bak` 1 个）、`currency_unit_plural_concat`、`currency_unit_singular_concat`、`decimal_concat`、`decimal_integer_concat`、`digit_kmbt_concat`、`model.uk`（另有 `.lnik` 同 hash 副本）、`unit_plural_concat`、`unit_singular_concat`。`model.uk.fst` 9,909,582 B 最大。`libytts.so` 字符串含 10 个 `.fst` 基名（`Date_new_concat.fst`、`Fraction_in_concat.fst`、`Ordinal_concat.fst`、`Time_concat.fst`、`abbr_concat.fst`、`currency_unit_plural_concat.fst`、`currency_unit_singular_concat.fst`、`decimal_concat.fst`、`decimal_integer_concat.fst`、`digit_kmbt_concat.fst`、`model.uk.fst`）与 `.lat.fst`、`matrix.bin`、`darts.h`、`mecab`、`mecab-darts` ⇒ 前端含 OpenFST 与 MeCab Darts。【确证字符串】

### 5.2 MeCab 词典（两套）

| 文件 | 字节 | 头/结构要点 |
|---|---:|---|
| sys.dic | 51,401,626 | 偏移 4..7=0x66(102)；偏移 8..11 type=0（系统词典）；偏移 16..19 lsize=1377、20..23 rsize=1377（与 matrix.bin u16 对一致）；偏移 40 起 `UTF-8` |
| unk.dic | 3,026 | type=2（未知词词典）；lsize/rsize=1377/1377；charset `UTF-8` |
| char.bin | 262,496 | u32 类别数 11，随后 32 B 定长名（`DEFAULT`、`SPACE`…） |
| matrix.bin | 3,792,262 | u16 1377,1377 + int16 连接矩阵；4+1377×1377×2=3,792,262 精确吻合 |
| mecab-darts/sys.dic | 41,211,294 | type=0；lsize=3822、rsize=2693（与 mecab-darts/matrix.bin 一致）；UTF-8 |
| mecab-darts/unk.dic | 1,530 | type=2；3822/2693 |
| mecab-darts/char.bin | 262,560 | u32 类别数 13 |
| mecab-darts/matrix.bin | 20,585,296 | u16 3822,2693 + int16 矩阵；4+3822×2693×2=20,585,296 精确吻合 |
| mecab-darts/model.bin | 10,583,428 | 头部 `d6 17 0a 00` + `UTF-8`；作用/格式【未知】 |
| mecab-darts/dicrc | 1,419 | 文本配置，注释自述 `Configuration file of mecab-ko-dic`；`cost-factor = 800` |
| mecab-darts/pos-id.def、left-id.def、right-id.def、rewrite.def | 1,550 / 76,393 / 114,511 / 2,479 | 文本定义表（POS 映射、左/右上下文、重写规则） |

（上表 11 行文件均在 `frontend/` 或 `frontend/mecab-darts/` 下；【确证】E-874b8d939861、E-f0255536459a）`libytts.so` 字符串含 `mecab`、`mecab-darts`、`matrix.bin`、`ERROR: Mecab_load() in mecab.cpp: Cannot open %s.`、`darts.h:1146…` 异常串 → MeCab+Darts 前端确证被编译进该库。【确证】(E-f50f6a9d28a7)

### 5.3 量化 NPZ（6 个，25,544,206 B，230 个 npy 数组）

| 文件 | 字节 | 数组数 | dtype | 词表/结构要点 |
|---|---:|---:|---|---|
| model_dyz_int8.npz | 3,329,187 | 41 | `\|i1`×41 | `input_word_emb` [21128,128]；`input_pos_emb` [512,128]；`input_token_emb` [2,128]；`encoder/layer_0..1`（每层 q/k/v/dense、layer_norm、ffn conv1/conv2）；`encoder_pooler`+`encoder_classifier1`；数组名均带 `_quantscale_<float>.npy` |
| model_homograph_int8.npz | 4,407,019 | 41 | `\|i1`×41 | 同结构；`input_word_emb` [30522,128] |
| model_homograph_int8.uk.npz | 4,472,285 | 41 | `\|i1`×40 + `<i2`×1 | 同结构；`input_word_emb` [30522,128]；`input_pos_emb` [512,128] 为 int16 |
| model_multi_prosody_pos_int8.npz | 4,565,321 | 29 | `\|i1`×27 + `<i2`×2 | `input_word_emb` [21128,128]；多 `emb_hidden_mapping_{bias,scale}`；仅 `encoder/layer_0`；`encoder_classifier1` 与 `encoder_classifier2`；`layer_0/ffn/conv2/kernel` [312,1248] 与 `bias` [312] 为 int16 |
| model_prosody_en_int8.uk.npz | 4,385,197 | 39 | `\|i1`×39 | `input_word_emb` [30522,128]；`encoder/layer_0..1`；仅 `encoder_classifier1`（无 pooler）；无 `.npz.link` |
| model_prosody_en_int8.us.npz | 4,385,197 | 39 | `\|i1`×39 | 与 `.uk.npz` **同 SHA-256** |

（全部【确证】E-add481b5d0f2；NPZ 为 ZIP 容器，成员多为 `|i1` 量化张量，`quantscale` 写在数组名里；词表维 21128/30522 与 128 维 BERT 形态一致 → 推断 BERT 系小模型。`libytts.so` 字符串含 `model_dyz_int8.npz`、`model_homograph_int8.npz`、`model_homograph_int8.uk.npz`、`model_multi_prosody_pos_int8.npz`、`cnpy`、`transform_encoder` 符号 → 前端以 NPZ+自研推理算子消费。【确证字符串】）

### 5.4 文本规则与词表

| 文件 | 字节 | 行数 | 内容 |
|---|---:|---:|---|
| tn_rules.txt | 6,715 | 88 | 中文文本正则化规则（`(\d+)(−|-|－)(\d+)…&convert_num2phone…`） |
| rule | 77,465 | 663 | `rule block begin` / `BLOCK_*|||regex` 规则块（中英混排） |
| rules.txt | 14,803 | 240 | 韩语标准发音规则（如 `5.1 … '져, 쪄, 쳐'는 [저, 쩌, 처]로…`） |
| latex_rule.txt | 3,220 | 83 | LaTeX→中文读法规则（`\frac{\text{…}}{\text{…}}|||…`） |
| idioms.txt | 2,399 | 131 | 成语表（缺省内容未见） |
| table.csv | 5,396 | 27 | CSV 表 |
| tokens.txt | 240 | 61 | 音素符号表（`<blank>`、`<unk>`、`space`、韩文 jamo、`<sos/eos>`…） |
| tokens_jsut.txt | 133 | 45 | 音素表（`my w t z r p m j v h i f sh ty o p u …`） |
| vocabulary.txt | 361 | 86 | 词表（`<pad>`、`my w t z …`） |
| phone_ids.txt | 187 | 43 | 音素→id 表 |
| U+11xx.txt | 7,910 | 256 | `字符|英文名` 的 Hangul 相容 jamo 表 |
| U+31xx.txt | 2,543 | 94 | `字符|英文名` 的 Hangul 字母表 |
| en_ko.txt | 1,258,289 | 56,719 | 英文→韩文（音译/转写）映射表 |
| eng_t2s.txt | 19 | 3 | `‘='`、`’='`、`,，=,` 简单映射 |
| bert_prosody_eng.bin.uk / .us | 14 / 14 | — | 相同内容：u32 长度 10，随后 `#1\n#2\nPUNC` |
| en_ko.txt.bin | 1,253,160 | — | `en_ko.txt` 的二进制形式（头 `88 59 42 42` 语义未知） |

（行数/字节/首部均【确证】(E-874b8d939861)；行数为 `wc -l`。）

### 5.5 `.dat` 英文词典与 `.mnn.bin.*` 表

- `engdict.dat` 3,218,349 B（`.link` 同 hash）、`england_engdict.dat` 3,044,249 B（`.link` 同 hash）：头 6 字节 `76 30 2e 32 2e 30` = ASCII `v0.2.0`，随后 `0x1d 07 'nothing'`（英格兰版 `0x1e 07 'nothing'`）+ 单字符索引段（`# 0 a b c d…`）。【确证头部】自定义二进制英文发音词典【推断】。
- `england_engdict_nowfst.dat` 2,251,867 B（`.link` 同 hash）：头 `a5 09 5f 65 70 73 69 6c 6f 6e 5f…`（`_epsilon_` 等可读串），无 `v0.2.0` 标签；【推断】为无 FST 配套的英文词典变体。
- `homographmodel.mnn.bin.uk` 261,665 B、`homographmodel.mnn.bin.xcx.v4` 262,459 B、`front_zh_singlealbert_g2p_prosody.mnn.bin.deletejb.serialize.multi_prosody_pos.merge_dyz_table` 8,970,586 B：均以 4 字节长度前缀起始（如 `0x000073e3`、`0x000001aa`、`0x00000008` + `3\n1\n2\n3\n`），随后是高度可打印文本表（UK 版如 `accent_nou\t…`；xcx.v4 如 `absent\n…`；简体中文表可读比例约 47%）。【确证头/文本占比】文件名带 `mnn` 但未见 MNN flatbuffer 魔数，**不是**黑盒张量权重；推断为规则/词表/多音字表。【推断，U6】
- 在 `front_zh…merge_dyz_table` 偏移 16 及 `char_word_dict.bin`/`.link` 偏移 4 出现 `88 59 42 42`（含 `YBB` 的 4 字节标记），与 L6-02 NMT 词表 `\x88YBB` 容器同标记 → 推断内嵌同系 YBB 容器（解析出条目数/偏移表）。【确证字节标记/推断容器类型】

### 5.6 前端内混淆表 `patch.txt.bin`（968 B）

- 头 8 字节 `3b 29 1e 34 2a 1e 73 41`；对全部 968 B 逐字节 XOR `0x41` 后 100% 可打印 ASCII，得到 NUL 分隔表项。例（前 300 字符）：`zh_uk_2\0youxiaoqin\0<sos/eos> e2 sp3 e2 sp3 e2 <sos/eos>\0<sos/eos> e2 sp2 e2 sp2 e2 sp3 <sos/eos>\0…zh\0youxiaoqin\0[ay1] [m] engsp1 uang1 engsp1 iong1 sp3\0[AY1] [M] engsp1 uang1 sp0 iong1 sp3\0en\0youxiaoke\0…`。【确证】(E-85a6b6e6b717)
- 结构读数（推断）：首段 `zh_uk_2` 为规则/口音键，随后 `youxiaoqin` 音色，成对出现“输入音素串→输出音素串”；覆盖 zh（youxiaoqin 等）与 en（youxiaoke）等。用途推断为前端读音/音素修正补丁。

## 6. tts.bin 与运行态只读补采

`libytts.so` 内硬编码字符串 `/oem/YoudaoDictPen/output/localdict/tts.bin`；inventory 中 `oem/YoudaoDictPen/output/localdict` 是指向 `/userdisk/uresource/localdict` 的符号链接（快照不含 userdisk）。本轮只读探针（2026-12-16 07:11 CST）：【确证】(E-3ba5267fbc4b, E-85a6b6e6b717)

- `/userdisk/uresource/localdict/tts.bin` 存在：**127 B**，mode 0644，mtime 2024-07-30，SHA-256 `7596083ad56320e07acb302c97a6ff3a82c6e5aa48bb1d105130300610b0f811`；`/oem/YoudaoDictPen/output/localdict/tts.bin` 经软链同样可读。
- 127 B 逐字节 XOR 0x41 解码为：`zh\0youxiaopi\0d a4 sp0 j ie2 sp0 j ie5\0d a4 sp0 j ie3 sp0 j ie5\0zh\0youxiaoqin\0d a4 sp0 j ie2 sp0 j ie5\0d a4 sp0 j ie3 sp0 j ie5\0`。与 `patch.txt.bin` 同一混淆方式。
- 推断：这是 zh 两个音色的局部读音/声调覆盖表（如“大姐姐”类连读变调序列），在预初始化/合成时被查用；具体被哪个函数读取、何条件下生效【未知，U5】。
- 快照 vs 运行态：`tts.bin` 在 `/userdisk`，SNAP-2026-12-15 未采；本次仅记录采集时状态，无法证明与快照同一时刻一致。
- 运行态一致性：设备上 `/oem/YoudaoDictPen/output/tts` 文件数 101，`conf.json` SHA-256 = `a45577518f005eedd979d759d3ce5e087abae99868e98242960f586ecdb5fffb`（与快照相同）。【确证】

## 7. 调用链（静态 + 只读运行态）

```
/usr/bin/runSoundPlayer (sh) → guardian_run → /oem/YoudaoDictPen/output/SoundPlayer（PID 343，comm main）
   │  NEEDED + 导入 6 符号：tts_preInit / tts_init / push_text / tts_get_wave / synth_stop / tts_release（L3-04 E-d2fd87328755）
   ▼
libytts.so（8,328,928 B，SHA-256 1e758e85…；导出 10：tts_preInit、tts_init、push_text、tts_get_wave、synth_stop、tts_release、tts_release_backend、wavfile_open/write/close）
   ├─ conf.json 路由（encoder_path/encoder_path1/encoder_path2/decoder_path/voc_path；input_scale、mask_scale）
   │     └─ 6 音色 × 5 个 .rknn（30/30 在盘）
   ├─ rknn_init / rknn_query / rknn_inputs_set / rknn_run / rknn_outputs_get / rknn_outputs_release / rknn_destroy → librknnrt.so（另有 dlopen + librknnrt.so 字符串）
   ├─ frontend/：OpenFST .fst；MeCab/Darts 词典；.npz int8 BERT 表；.mnn.bin.* 表；rule/tn_rules/latex_rule/rules.txt；engdict*.dat；patch.txt.bin；matrix.bin
   ├─ /oem/YoudaoDictPen/output/localdict/tts.bin → /userdisk/uresource/localdict/tts.bin（127 B XOR 0x41 表）
   └─ https://openapi.youdao.com/ttsapi（字符串；conf.json system.options online=1；是否启用/何时启用【未知】）
```

**字符串与映射证据**【确证】：(E-f50f6a9d28a7, E-3ba5267fbc4b)

- libytts.so 字符串（已去构建路径）：`conf.json`、`frontend/`、`encoder_path`、`encoder_path1`、`encoder_path2`、`decoder_path`、`input_scale`、`mask_scale`、`initConf`（`voc_path` 键名未在字符串中命中，vocoder 路径的读取方式未知）、`tts_info: Info in func %s: tts_preInit %sconf.json AssertFileExistence ret = %d`、`tts_info: Info in func %s: acousticmodel.cpp am release finish`、`AcousticModel::init start/finish`、`tts_info: Info in func %s: Vocoder.cpp  rv_voc_ ->release()  finish`、`rknn_init fail! ret=%d`、`rknn_run fail! ret=%d`、`RKNN add spkid`、`rknn file encrypt`、`rknn file size:%d`、`dlopen`、`librknnrt.so`、`/oem/YoudaoDictPen/output/localdict/tts.bin`、`https://openapi.youdao.com/ttsapi`、`model_dyz_int8.npz`、`model_homograph_int8.uk.npz`、`model_multi_prosody_pos_int8.npz`、`front_zh_singlealbert_g2p_prosody.mnn.bin.deletejb.serialize.multi_prosody_pos.merge_dyz_table`、`homographmodel.mnn.bin.uk`、`homographmodel.mnn.bin.xcx.v4`、`model.uk.fst`、`matrix.bin`、`engdict.dat`、`england_engdict_nowfst.dat`、`abbr_concat.fst`、`/latex_rule.txt`。
- 笔上只读（2026-12-16 07:11 CST）：`ps` 见 `guardian_run … runSoundPlayer`（323）、`runSoundPlayer`（326）、`SoundPlayer`（343）；`/proc/343/maps` 列出 `libytts.so` 4 段（r-xp、---p、r--p、rw-p）与 `librknnrt.so` 4 段；`/proc/343/fd` 在探针时刻显示 fd 13 → `…/tts/Fontsyd/model/frontend/latex_rule.txt`。这证明库被映射与规则文件曾被打开，**不证明**合成被调用、哪个音色被选用或 `rknn_init` 成功。
- L3-04 的反向依赖/符号证据与本桶一致（SoundPlayer 的 DT_NEEDED 与 6 个导入符号；无其他 ELF 导入 libytts 导出）。本桶不重复展开 ELF 符号表，引用 E-d2fd87328755、E-1290f578173d、E-7af45804c7f9、E-9300e8f51f9c、E-7d30902ac75e（L3-04）。

**边界（不属本桶）**：在线流式 TTS 走 JS `streamTTS`（`JSStreamTTSProxy.playTts/requestTts/stop` → `YDALAPI::YTTSPLAYER::YStreamTTSModule`，L4-02）及 `wss://hardware-wrapper-server.youdao.com/ws/tts`(L5-24)，与离线 `libytts.so` 不是同一实现；二者关系（何时走在线）【未知】。

## 8. 精度、输入输出样例与深度判定

- **精度**：23 个 RKNN 由 1.5.1b18 编译、7 个由 1.4.3b3 编译（en_youxiaokai enc×3+dec、jp_youxiaoying enc×3）；16 个 enc/dec 的 quant_tab 输出 dtype=float32、qtype=`asymmetric_quantized`（文件名 `int8`）→ 推断 INT8 非对称量化；8 个 jp/ko enc/dec 的 quant_tab 输出 dtype=float16、无 qtype → 推断 FP16；6 个 voc 输出 float16。【确证字段/推断位宽】
- **输入输出样例**：本桶**没有**运行 TTS 推理，没有“文本→音素串→mel/波形”输入输出样例，也没有加载日志/时序/合成耗时；样例项记【未知】。
- **深度：II**（静态解剖 + 只读运行态映射）。已达：文件清单与哈希（101/101 与 inventory 一致）、格式头与结构（RKNN/OpenFST/MeCab/NPZ/YBB/XOR 表）、30 个模型张量规格、conf 路由、调用链静态重建、置信标注与证据索引。**不能到 III 的原因**：D 类关键主张之“输入输出样例”缺失；`/proc` 映射与 fd 只覆盖“被加载/打开”，无 `rknn_init` 成功或合成结果证据。按 SPEC §2.1 取关键项最低值 → II。

## 9. 未确认清单

| id | 未确认项 | 现状 | 需要的证据 |
|---|---|---|---|
| U1 | 无文本输入→音频输出样例（无运行证据） | 未运行合成（深度 II 主因） | 受控 TTS 调用 + 输入文本/输出 WAV/耗时 |
| U2 | 运行时音色/参数选择与 rknn_init 是否成功 | 只见 maps/fd 与字符串 | SoundPlayer 日志或 strace/openat + rknn 调用跟踪 |
| U3 | 7 个 1.4.3b3 模型输入张量 | attrs 仅输出 | rknn_query 或更新版 attrs/rknn 反序列化 |
| U4 | 量化位宽（INT8/FP16）与 scale | 仅 quant_tab/文件名推断 | rknn_query 或权重反量化验证 |
| U5 | tts.bin/patch.txt.bin 的消费函数与生效条件 | 仅确证 XOR 0x41 可解码 | 反汇编 xref（读 tts.bin 的函数）或运行期 open/行为对照 |
| U6 | `.mnn.bin.*` 三文件格式 | 文本型长度前缀表 + YBB 标记，非 MNN 魔数 | 解析器/源码确认 |
| U7 | mecab-darts/model.bin 作用；两套 MeCab 词典各自语种 | 仅头部与 dims | 载入日志或词典元信息 |
| U8 | char_word_dict.bin 与 .link 2 字节差异 | 已定位差异数，语义未知 | 文件差异字节含义/使用路径 |
| U9 | 在线 ttsapi 分支是否启用 | 仅字符串与 `online=1` | 抓包或运行期关闭/开启对照 |
| U10 | encoder 输出长度 64/192/512 与 decoder 输入 (256 步/512 mask) 的转换 | 仅见两侧形状 | 调用代码/反汇编或推理实验 |
| U11 | `.link`/`.lnik` 文件是否运行期选用 | 9/10 与 base 同 hash（char_word_dict 例外） | 运行期 openat 或打包脚本 |
| U12 | tts.bin 在快照同期的状态 | 快照不含 /userdisk，本轮只读补采 127 B | 快照期 userdisk 备份 |

**覆盖说明**：本桶覆盖 `oem/YoudaoDictPen/output/tts/` 全部 101 个文件（inventory + 服务器解包树逐文件 sha256 复算，0 不一致）、`conf.json` 全文、30 个 RKNN 的 attrs/quant_tab、69 个前端文件的头部/结构、`libytts.so` 的模型相关字符串、以及笔上 `/oem/.../tts`、`/userdisk/uresource/localdict/tts.bin`、`/proc/343`（maps/fd）的单次只读快照。未覆盖：运行时合成调用链、SoundPlayer 以外的消费者、任何写入实验、/userdata 下未发现 TTS 模型（仅见既有探针脚本 `/userdata/local/tmp/deep_tts*.sh`，未纳入证据）。

## 10. Proposal（不改 numbers.json / coverage.json / glossary.md / conflicts.md / SPEC.md）

Proposal: numbers.json 新增 `l6_04_tts_files_total=101`、`l6_04_tts_bytes_total=424073714`（与 `l3_04_engine_data_dir_files.tts=101` 及 note 一致；本桶不改原键）。
Proposal: numbers.json 新增 `l6_04_tts_breakdown={"rknn":{"files":30,"bytes":191336261},"frontend":{"files":69,"bytes":232728471},"other":{"files":2,"bytes":8982}}`（source: evidence/L6-04/01_inventory_summary.txt）。
Proposal: numbers.json 新增 `l6_04_tts_voices=6`、`l6_04_tts_rknn_compilers={"1.5.1b18":23,"1.4.3b3":7}`、`l6_04_tts_npz_files=6`、`l6_04_tts_npz_arrays=230`。
Proposal: numbers.json 新增 `l6_04_tts_voc_io={"in":[1,80,1,140],"out":[1,1,1,53760]}`、`l6_04_tts_hop_size=384`（conf.json 与 attrs 实测）。
Proposal: numbers.json 新增 `l6_04_tts_bin_live_bytes=127`、`l6_04_tts_bin_live_sha256=7596083ad56320e07acb302c97a6ff3a82c6e5aa48bb1d105130300610b0f811`（live，2026-12-16 07:11 CST，快照外）；`l6_04_tts_patch_bytes=968`（snapshot）。
Proposal: glossary.md 新增术语行「Fontsyd」「libytts.so」「TTS 前端（frontend）」「tts.bin」「patch.txt.bin」（本桶不改 glossary.md）。
Proposal: conflicts.md 本桶无新增冲突：目录口径与 numbers.json 一致（101 / 424,073,714 B）；L3-04 §10「tts.bin 未采、未知」与本桶 live 读数不矛盾（快照范围外 → 只读补采），如需可加一条 scope 注记：`L3-04 tts.bin 未知 → L6-04 live 127 B`。

## 11. 证据索引与复现

| 证据 ID | 文件（evidence/L6-04/） | 覆盖内容 |
|---|---|---|
| E-f0255536459a | 01_inventory.tsv | 101 文件相对路径/字节/sha256 |
| E-b1bbfe9726e5 | 01_inventory_summary.txt | 类别/音色分组小计、重复 sha256 组 |
| E-a2b2ea43da88 | 02_rknn_specs.json | 30 个 RKNN 的张量规格、quant 字段、编译器版本、sha256 |
| E-f652d202c750 | 03_conf_json.txt | conf.json 全文与 sha256 |
| E-874b8d939861 | 04_formats_and_headers.txt | fst/mecab/matrix/char.bin 头部、文本行数、小文件样例、`.mnn`/`.dat` 头、格式解释 |
| E-add481b5d0f2 | 05_npz_structure.json | 6 个 NPZ 共 230 个 npy 成员（名称/形状/dtype/字节） |
| E-85a6b6e6b717 | 06_cipher_tables.txt | tts.bin（127 B）与 patch.txt.bin（968 B）XOR 0x41 解码 |
| E-f50f6a9d28a7 | 07_ytts_strings.txt | libytts.so 配置键/模型名/rknn API/端点（已去构建路径） |
| E-3ba5267fbc4b | 08_live_probe.txt | 笔上只读：tts.bin、conf.json sha、/proc/343 maps/fd、pkg 列表 |
| E-ac8ebf615527 | 09_scan_raw.json | 全量扫描原始 JSON（attrs 原文、headers、npz、text head） |
| E-145fee9576d9 | README.md | 证据包说明/复现/限制 |
| —（脚本） | scripts/rem_scan.py、rem_headers.sh、rem_ytts_strings*.sh、rem_patch_decode.py、live_probe1.sh、live_probe2.sh、ttsbin_decode.py、build_evidence.py、make_manifest.py、rem_probe_rknn.py | 采集/解析脚本（见 manifest 的 12 条 scripts 条目） |

复现说明（全部 `recorded`；服务器/笔均只读，主机/密钥/IP 已脱敏）：

```sh
# 远端先导出：export ROOTFS_X=<rootfs_x 解包目录>
# 服务器解包树 rootfs_x（只读；脚本经 stdin 执行）
python3 - < scripts/rem_scan.py            # 101 文件 sha256 + RKNN attrs + npz/npy 头
sh -s < scripts/rem_headers.sh              # 头部 hexdump、行数、样例
sh -s < scripts/rem_ytts_strings.sh         # libytts.so 模型相关字符串
python3 - < scripts/rem_patch_decode.py     # patch.txt.bin XOR 0x41 解码
# 笔（只读；不要内联管道/引号进 ssh 参数）
sh -s < scripts/live_probe1.sh
sh -s < scripts/live_probe2.sh
```

> Tier 1 公开脱敏摘录：不含模型权重本体、固件镜像、密钥、完整 SN 或构建绝对路径。
