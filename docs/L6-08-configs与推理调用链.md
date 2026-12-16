---
id: L6-08
layer: L6
title: configs与推理调用链
rubric: D
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: "模型与数据 · 跨模型 configs 与推理调用链：OCR/ASR/TTS/NMT-LLM/Transformer NMT/vhuman/localdict 的配置文件路径与字段、配置引用者（ELF 串/DT_NEEDED）、上游调用链、进程/线程/共享内存要点、rknn/librknnrt/RKNPU 边界"
owner: w8
reviewer: ""
evidence: evidence/L6-08/manifest.json
unknowns:
  - "深度为 II：未调用任何引擎 API、未执行推理，无 prompt→译文 / 音频→文本 / 文本→音频 / 图像→文本 的受控输入输出样例"
  - "transformer_c2e / transformer_e2c 目录名在本次 670 个 ELF 串中 0 命中；c2e model.cfg、e2c model.dat 与 libmini-nmt / libqwen2translate / libmini-llm 的最终绑定未证（仅 libyddal_base_nmt 含 /oem/.../nmt/ 与 /llmModel/ 串）"
  - "llmModel/model.cfg 的 num-threads=8、asr conf 的 am_thread_num=3、tts conf 的 acoustic_thread=1 / vocoder_thread=1、vhuman 的 workers_num=2 是否被引擎实际用于线程池规模，未运行验证"
  - "yd_dbus_session.conf 在本次 670 ELF 与 etc/usr 脚本文本中 0 引用，实际使用方未知"
  - "SoundPlayer 字符串引用的 configs/soundeffect/se_speaker_mode.conf 与 se_bass_mode.conf 不在快照/inventory（soundeffect 0 命中），运行期是否存在及作用未知"
  - "configs/bf.bin (192 B)、youdao_afe_lim.bin (160 B)、audiogain/youdao_player_lim.bin (115 B) 为单字节混淆二进制，未解出明文格式/字段"
  - "libyddal_base_dict.so 的词典路径来自调用方；localdict 的新旧路径优先级与运行期解析未实测；patchV2.bin 在快照外（/userdisk 侧）"
  - "本次 /proc 采样只证明库被映射，不证明调用时序/推理已发生；采样时 ResourceManager 未运行，因此其引擎映射未覆盖"
  - "speechasr.json / poemrecite.json 为 79/87 B 的 appKey+appSecret 二元组（值已 [REDACTED]），消费点与实际生效条件未知"
  - "libmini-nmt.so 串含 NPU model implementation required / NPU model not initialized，但它无 librknnrt.so DT_NEEDED、未在 miniapp/SoundPlayer 之外映射；该 NPU 分支是否可达未知"
updated_at: 2026-12-15
---

# L6-08 · configs 与推理调用链（rubric D）

> 对象：rootfs_x 解包树（SNAP-2026-12-15）中 7 组模型的配置与引用链 + `oem/YoudaoDictPen/output/configs/` 服务/运行配置 + `etc/miniapp/resources` 运行资源；笔上只读 `/proc` 单次采样交叉。证据入口 `evidence/L6-08/manifest.json`。
> 深度：**II（静态解剖）**。全部结论为配置原文、ELF 串/DT_NEEDED、符号/日志引用与一次只读 `/proc` 采样；未运行推理，按 SPEC §2.1 不取 III。【确证】

## 0. 一页结论

1. **配置入口 26 个**（模型 7 组 + 服务/运行配置 + miniapp 资源，含 1 个缺失引用与 1 个无 conf 目录）：配置原文 sha256 与 L6-01..05 既有证据逐项一致（如 asr conf `1e210e30…`、tts conf `a4557751…`、vhuman conf `b11df4bb…`、llmModel cfg `72d64a40…`）【确证】（E-10f90105bd55、E-aaad066e5266）
2. **配置的真实根只有三处**：`oem/YoudaoDictPen/output/{ocr,asr,tts,nmt,vhuman,configs,localdict}`、`etc/miniapp/resources/`、`oem/secondary/etc/miniapp/resources/`；`localdict` 是指向 `/userdisk/uresource/localdict` 的软链【确证】（E-10f90105bd55；L6-07）
3. **RKNN 引擎只有 3 个（+1 包装）**：`libyocr.so`、`libytts.so`、`libvhumanoffline.so` 的 DT_NEEDED 含 `librknnrt.so`（另有包装库 `libYoudaoStitch.so` 的 DT_NEEDED 11 项含 `librknnrt.so`+`libgomp`（G6 Q-2 实测）；它引用 OCR 符号，不改变 3 引擎计数）；`libyasr2.so`、`libmini-llm.so`、`libmini-nmt.so`、`libqwen2translate.so`、`libfuzzy_search.so` 均不依赖 librknnrt【确证（NEEDED）/推断（CPU 运行）】（E-de70cfbfba31）
4. **进程边界**：OCR、NMT/LLM、vhuman、localdict 的引擎在 **miniapp**（pid 260，47 线程）内；ASR 在 **SoundRecord**（pid 798，14 线程）；TTS 在 **SoundPlayer**（pid 366，10 线程）；采样时 ResourceManager 未运行【确证（映射）/未知（ResourceManager）】（E-946f98f79e91）
5. **配置→库的绑定由 ELF 串直接钉住**：`rk3562.cfg`→libyocr/libYoudaoStitch；`conf.json`→libyasr2/libytts/libvhumanoffline；`/model.cfg`→libmini-llm；`cfg.json`/`local_packages.json`→libfalcon；4 份 zlog 与 3 份 lim/bf 配置分别由 SoundPlayer/SoundRecord/ResourceManager/business_core/libfalcon/libyddal_adapter 精确引用【确证】（E-de70cfbfba31、E-1264180701ac）
6. **NMT 目录→库仍有两义性**：`transformer_c2e`/`transformer_e2c` 目录名 0 字面命中；libmini-nmt 串 `model.npz`，libmini-llm 串 `/model.cfg`，libqwen2translate 串 `model.dat`，libyddal_base_nmt 串 `/oem/.../nmt/`+`/llmModel/`；最终哪个库消费哪个目录【未知】【确证（串）/未知（绑定）】（E-de70cfbfba31）
7. **线程/共享内存**：miniapp↔SoundPlayer 1 段 33,816 B；miniapp↔SoundRecord 2 段 ×16,416 B；miniapp↔pid 521 3 段合计 10,491,456 B；另有 80 B 1 段（cpid 301/已退出）；7 段合计 **10,558,184 B** 与 numbers `l4_07_sysv_shm_bytes_live` 一致；`/dev/shm` 14 个 `sem.*` 与 `l4_07_dev_shm_sem_files_live=14` 一致【确证】（E-946f98f79e91）

---

## 1. 范围、数据源与方法

- **快照面**：服务器只读 `rootfs_x`（SNAP-2026-12-15）。本轮新采：配置原文与 sha256、670 个 ELF 的配置串/DT_NEEDED、17 个关键 ELF 的 NEEDED 过滤、配置串上下文。【确证】（E-aaad066e5266、E-de70cfbfba31、E-1264180701ac）
- **运行面**：笔上只读 `ssh … 'sh -s'` 一次采样：`ps`、`/proc/<pid>/{comm,exe,cmdline,maps,fds,task/*/comm}`、`/proc/sysvipc/shm`、`/dev/shm`。只读、未调用引擎、未改设备状态。【确证】（E-946f98f79e91）
- **扫描口径**：670 个 ELF 候选 = `oem/YoudaoDictPen/output/libs` + `etc/miniapp/jsapis` + `oem/secondary/etc/miniapp/jsapis` + `usr/lib` + `usr/bin` + 4 个指定二进制（miniapp/SoundPlayer/SoundRecord/ResourceManager）。【确证】（E-de70cfbfba31）
- **交叉引用**：L0-01（NPU/RKNPU）、L3-03（libyddal 分层与声音跨进程）、L3-04（8 引擎库与反向依赖）、L4-01/L4-02（JSAPI 类表）、L4-07（IPC/线程/共享内存）、L6-01..07（各模型细节）。【确证】
- **不可达项**：无推理输入输出样例；无 openat/strace；无真实加载顺序；无 ResourceManager 进程样本。【未知】

---

## 2. 配置总表

### 2.1 模型配置（7 组）【确证】（E-10f90105bd55、E-aaad066e5266）

| 模型 | 配置（rootfs_x 相对） | 字节 | sha256（前 12） | 格式/规模 | 加载者证据 | 明细桶 |
|---|---|---:|---|---|---|---|
| OCR | `oem/YoudaoDictPen/output/ocr/rk3562.cfg` | 1,030 | `d5e42df54b7e` | JSON；7 键；12 个互异 .rknn 名 | libyocr.so、libYoudaoStitch.so 串 | L6-05 |
| ASR | `oem/YoudaoDictPen/output/asr/conf.json` | 2,302 | `1e210e300889` | JSON；system 3 键 + models[0] + options 38 项 | libyasr2.so 串 `conf.json`；SoundRecord 日志 `Start LoadConf` | L6-03 |
| TTS | `oem/YoudaoDictPen/output/tts/Fontsyd/model/conf.json` | 8,647 | `a45577518f00` | JSON；6 音色 × 5 rknn；20 options | libytts.so 串 `conf.json`；SoundPlayer 串 `/oem/…/tts/Fontsyd/model` | L6-04 |
| vhuman | `oem/YoudaoDictPen/output/vhuman/conf.json` | 2,294 | `b11df4bb8540` | JSON；models[0] 22 options + video_stage 10 + rtmp_stage 6 | libvhumanoffline.so 串 `conf.json`；libjsapi_export.so 串 `/oem/…/vhuman` | L6-06 |
| NMT-LLM | `oem/YoudaoDictPen/output/nmt/llmModel/model.cfg` | 64 | `72d64a407595` | key=value 3 行 | libmini-llm.so 串 `/model.cfg`；SimpleConfig::loadFile（L3-04）【推断】 | L6-01 |
| Transformer NMT c2e | `oem/YoudaoDictPen/output/nmt/transformer_c2e/model.cfg` | 341 | `555e58a82319` | key=value 14 键 | 目录名 0 串命中；libyddal_base_nmt 串 `/oem/…/nmt/`【推断】 | L6-02 |
| Transformer NMT e2c | 无 model.cfg | — | — | 仅 model.bin / model.dat / checklist | libqwen2translate 串 `model.dat`（归属推断） | L6-02 |
| localdict | 无 conf | — | — | 117 项数据 + tts.bin | libyddal_base_dict 由调用方传路径 | L6-07 |

补充：`transformer_c2e/checklist` 1,307 B、sha256 `36ad937f…`（md5 清单 20 条）；`llmModel/tokenizer.txt` 2,029,087 B、sha256 `b709b235…`（216,730 行 = 4 头 + 108,968 词表 + 107,758 merges）。【确证】（E-aaad066e5266；L6-01/L6-02）

### 2.2 服务 / 运行配置（`oem/YoudaoDictPen/output/configs/`）【确证】（E-10f90105bd55、E-aaad066e5266、E-1264180701ac）

| 文件（相对 configs/） | 字节 | sha256（前 12） | 精确路径串命中者 | 要点 |
|---|---:|---|---|---|
| `zlog_miniapp.conf` | 394 | `9762bdd59ae8` | libfalcon.so、libyddal_business_core.so | zlog 文本；strict init=true；WARN→syslog+stdout |
| `zlog_soundplayer.conf` | 398 | `234c2dea2b26` | SoundPlayer | 同上（rotate lock=/tmp/zlog_soundplayer.lock） |
| `zlog_soundrecord.conf` | 398 | `b52abbaeff26` | SoundRecord | 同上（rotate lock=/tmp/zlog_soundrecord.lock） |
| `zlog_resourcemanager.conf` | 402 | `aa26561cd546` | ResourceManager | 同上（rotate lock=/tmp/zlog_resourcemanager.lock；402 B） |
| `yd_dbus_session.conf` | 645 | `54861d0dfa32` | **0 命中** | D-Bus session：listen `unix:tmpdir=/tmp`、policy 全放行；使用方【未知】 |
| `poemrecite/poemrecite.json` | 87 | `98cec8c5a72c` | SoundRecord | 仅 appKey/appSecret 两键；值已 [REDACTED] |
| `speechasr/speechasr.json` | 79 | `1eb60e3bb720` | SoundRecord | 仅 appKey/appSecret 两键；值已 [REDACTED] |
| `bf.bin` | 192 | `706fbccc5de8` | libyddal_adapter.so | 单字节混淆二进制；明文未解【未知】 |
| `youdao_afe_lim.bin` | 160 | `8451e483b2f0` | libyddal_adapter.so | 单字节混淆二进制；AFE 限幅（语义推断）【未知】 |
| `audiogain/youdao_player_lim.bin` | 115 | `f6a5f4f22492` | SoundPlayer | 单字节混淆二进制；播放增益限幅（语义推断）【未知】 |
| （缺失）`soundeffect/se_speaker_mode.conf`、`se_bass_mode.conf` | absent | — | SoundPlayer 串（精确路径） | 快照/inventory `soundeffect` 0 命中【未知】 |

### 2.3 miniapp 资源（libfalcon.so 加载）【确证】（E-10f90105bd55、E-1264180701ac）

| 文件 | 字节 | sha256（前 12） | 引用者 | 要点 |
|---|---:|---|---|---|
| `etc/miniapp/resources/cfg.json` | 734 | `ab2a55442e73` | libfalcon.so | screen 960×266 / direction 270 / tp 270；fb0；debugger、crash_report enable；image/file cache |
| `etc/miniapp/resources/env.json` | 4 | `d914176fd50b` | 未命中 | 内容 `{}` |
| `etc/miniapp/resources/local_packages.json` | 567 | `3f92fd415e5a` | libfalcon.so | version 4.8.7；PackageList 2 项（桌面 8080222437664451、查词翻译 8080252464522508） |
| `oem/secondary/etc/miniapp/resources/local_packages.json` | 8,594 | `df95109dd22d` | libfalcon.so | secondary 预设包清单（与 primary 分域） |
| `etc/miniapp/resources/local_deviceinfo.json` | 92 | `fc8dafb84305` | 未命中 | product_key/product_secret/device_name/device_secret 均空串（无凭据） |

---

## 3. 配置字段详解

### 3.1 OCR：`rk3562.cfg`（7 键，12 个模型名）【确证】（E-aaad066e5266；L6-05 §5）

- 键：`det_model`、`paragraph_model`、`formula_model`、`ocr_model_standard`(2 项)、`ocr_model_standard_label`(2)、`ocr_model_pro`(3)、`ocr_model_std_lite`(3)、`ocr_model_pro_label`(3)、`ocr_model_std_lite_label`(3)、`torn_line`；型号全部以 `.rknn.encrypt` 结尾（标准档 2 个旧名为 `.rknn`）。【确证】
- 路由结果：12 个互异模型名 = 在盘 10 + 不在盘 2（`ocr_model_standard` 两模型与其标签 `label.skq.23500` 均不在盘）；`label.skq.23377` 被 pro/std_lite 共 6 次引用（23,376 行）。【确证】
- std_lite（flow）输出类维 23,247 与绑定词表 23,376 不一致的语义【未知】（L6-05 U）。【确证字面/未知语义】

### 3.2 ASR：`conf.json`（system 3 键 + models[0] + options 38 项）【确证】（E-aaad066e5266；L6-03 §4）

- `system.am_thread_num="3"`、`system.log_level="info"`、`system.options=[]`。【确证】
- `models[0]`：name `wenet-quant-12elayers`、lang `cn`、model_type `pipeline`；normalize/ctc/encoder/decoder 四键同指 `model-weight.npz`；`encoder_extra_cnn_model_rootdir=cnnblock`；`words_file=words.txt`；`output_interface_format=zhushou`。【确证】
- options 38 项关键值：`quant=true`、`beam=4`、`layers=12`、`hdim=256`、`sosid=eosid=11638`、`num_bins=80`、`sample_rate=16000`、`ctc_weight=0.5`、`search_type=ctc`（日志实际打印 `kPrefixBeamSearch`）、`do_rescore=true`、`do_decoder=true`、`do_lm=true`、`lm_type=ngram`、`lm_model_file=cn6en4_common6_dictpen2_aladdin2_prune_0_00000001_pc_quantize_20220623.4gram.bin`、`lm_weight=0.5`、`force_ep_utt_ms=8000`、`normal_ep_tail_sil_ms=3000`、`do_hotwords=false`、`do_homophone=false`。【确证字面；语义为推断】
- 配置引用但盘上缺失：`TLG.fst`、`hotwords.txt`、3 个 `homophone/*.tsv`；日志出现两行 `[FATL] empty file path`（L6-03）。【确证缺失/影响未知】

### 3.3 TTS：`Fontsyd/model/conf.json`（6 音色 × 5 rknn）【确证】（E-aaad066e5266；L6-04 §3）

- `system.model_date=2024.06.28`、`model_description=v1.0.11_3562`、`system.options={frontend_thread:"rv1106_128m_p6_df39ccdc1", online:"1"}`；`frontend_thread` 值仅记录，语义【未知】。【确证字面/未知语义】
- `models[]` 6 项：cn/youxiaoqin、cn/youxiaopi、en/youxiaoke、jp/youxiaoying、ko/youxiaoshan、en/youxiaokai；每项键 `lang`、`tone`、`input_scale=0.0`、`mask_scale=0.0`、`encoder_path`、`encoder_path1`、`encoder_path2`、`decoder_path`、`voc_path`、`options[20]`；30 个 rknn 路径 30/30 在盘。【确证】
- 20 options（各音色同值）：`volume=1`、`lang_speed=1.1`、`acoustic_thread=1`、`vocoder_thread=1`、`encoder_output_len=256`、`do_open_am_streaming=0`、`am_streaming_chunk_size=50`、`am_streaming_left_context=10`、`am_streaming_right_context=10`、`am_streaming_last_chunk_minimum_len=25`、`voc_chunk_size=100`、`voc_chunk_step=100`、`hop_size=384`、`chunk_begin_frame=20`、`chunk_end_frame=20`、`chunk_size_to_next=20`、`tst_set_model=1`、`tst_speed=0.75`、`tst_pitch=0`、`enable_set_big_core=true`。【确证】
- `libytts.so` 另含固定串 `/oem/…/localdict/tts.bin`（实际指向 `/userdisk/uresource/localdict/tts.bin`，127 B，live sha256 `7596083ad563…`，XOR 0x41 后为 zh 两音色的读音/声调覆盖项；是否被读取/生效条件【未知】）。【确证】（L6-04 §6）

### 3.4 vhuman：`conf.json`（ASR 同构 + 视频阶段）【确证】（E-aaad066e5266；L6-06 §4）

- `system.am_thread_num="3"`、`log_level="info"`、`options=[]`；models[0]：`wenet-quant-12elayers`、cn、pipeline、四权重键同指 `model-weight-hash.npz`、`encoder_extra_cnn_model_rootdir=cnnblock`、`words_file=words.txt`（盘上 vhuman/ 无 words.txt，缺失）。【确证】
- options 22 项：与 ASR 同为 quant=true/beam=4/layers=12/hdim=256/sosid=eosid=11638/num_bins=80/sample_rate=16000/ctc_weight=0.5/feat_left_ctx=3/feat_chunk_size=64/search_type=ctc；差异：`do_rehash_keys=true`、`max_cache_chunk_size=80`、`do_rescore=false`、`do_decoder=false`、无 LM/TLG 项（推断为纯 CTC 精简配置）。【确证字面/推断语义】
- `video_stage` 10 键：debug=false、modeltype=rknn、`wav2lip_model_file=vhuman_96x96_fp16.rknn`、`frame_weight_file=frames_weight_h256_w256.npz`、mel_input_shape=1x1x256x4、img_input_shape=1x6x96x96、output_shape=1x3x96x96、max_batch=1、infer_input_img_size=96、start_push_min_wait_ms=500。【确证】
- `rtmp_stage` 6 键：debug=false、workers_num=2、video_pusher_img_width=256、video_pusher_img_height=256、destroy_delay_millsec=500、movie_quality_crf=15。【确证】

### 3.5 NMT-LLM：`llmModel/model.cfg`（3 键，64 B）【确证】（E-aaad066e5266；L6-01 §2.1）

- 全文三行：`model-path=model.npz` / `tokenizer-path=tokenizer.txt` / `num-threads=8`；无层数/维度/头数量化参数字段。【确证】
- 配置由 libmini-llm.so 读取：该库串含 `model.cfg`、`/model.cfg`、`SimpleConfig has no entry` 与符号 `SimpleConfig::loadFile`（L3-04）；`num-threads=8` 是否生效【未知】。【确证串/推断绑定/未知】

### 3.6 Transformer NMT：c2e 有 cfg、e2c 无 cfg【确证】（E-aaad066e5266；L6-02 §4.1）

- c2e 14 键：`model-path=model-140000-qsh64`、`src-vocab=en.vocab`、`tgt-vocab=en.vocab`、`beam-width=1`、`num-frequent-words=1000`、`num-candidate-words=4000`、`bpe_codec_file=cnen.codec`、`lang_resource_path=lang_resource`、`use-placeholder=true`、`placeholder-count=5`、`bpe_exclude_voc_file=bpe_exclude.voc`、`use-target-case-label=true`、`tgt-case-vocab=truecase.vocab`、`version=20220322`；cfg 值不带 `.bin` 而后缀补齐规则未证。【确证字面/未知解析】
- e2c 仅 `model.bin`、`model.dat`、`checklist`（2 条 md5），无 model.cfg；路由参数【未知】。【确证缺失】
- `nmt/` 合计 27 文件（llmModel 3 + c2e 21 + e2c 3），c2e 53,283,520 B 模型、lang_resource 14 文件 3,633,205 B（L6-02）。【确证】

### 3.7 localdict：无 conf 的数据目录【确证】（E-aaad066e5266；L6-07）

- `oem/YoudaoDictPen/output/localdict` 是软链 → `/userdisk/uresource/localdict`；快照外，117 项（100 .dat + 6 数字命名 + 6 .verify + 5 其他），无配置文件；libyddal_base_dict 通过 `YQueryDictEngine::open/reopen` 接收路径（L3-08/L6-07）。【确证】
- `libyddal_base_nmt.so` 含 `/oem/…/localdict/patch.bin` 与 `patchV2.bin` 串；L5-04 日志见 `[YAsyncLocalTranslatorPrivate] [loadNmtPatch] =nmt=updatePatch=/oem/…/localdict/patchV2.bin`【确证串/日志】；补丁是否属 localdict 数据统一管理【未知】。
- `libytts.so` 读 `localdict/tts.bin`（127 B，live 与 L6-07 目录内 tts.bin 哈希一致）。【确证】（L6-04/L6-07）

---

## 4. 谁引用谁：ELF 串与 DT_NEEDED

### 4.1 配置串命中（670 ELF 扫描）【确证】（E-de70cfbfba31）

| 配置/串 | 命中文件（只列业务相关） |
|---|---|
| `rk3562.cfg` | `oem/…/libs/libYoudaoStitch.so`、`oem/…/libs/libyocr.so` |
| `conf.json` | `libvhumanoffline.so`、`libyasr2.so`、`libytts.so` |
| `model.cfg` / `/model.cfg` | `libmini-llm.so` |
| `model.npz` | `libmini-nmt.so` |
| `llmModel` | `libyddal_base_nmt.so` |
| `transformer_c2e` / `transformer_e2c` | **0 个 ELF** |
| `localdict` | `libyddal_base_nmt.so`、`libyddal_business.so`、`libyddal_business_core.so`、`libyddal_common_resourcemanager.so`、`libytts.so`、`usr/bin/ota_download`、`ResourceManager` |
| `tts.bin` / `patch.txt.bin` | `libytts.so` |
| `patchV2.bin` | `libyddal_base_nmt.so` |
| `cfg.json` / `local_packages.json` | `usr/lib/libfalcon.so` |
| 精确 `/configs/zlog_miniapp.conf` | `libfalcon.so`、`libyddal_business_core.so` |
| 精确 `/configs/zlog_soundplayer.conf` | `SoundPlayer` |
| 精确 `/configs/zlog_soundrecord.conf` | `SoundRecord` |
| 精确 `/configs/zlog_resourcemanager.conf` | `ResourceManager` |
| `/configs/bf.bin`、`/configs/youdao_afe_lim.bin` | `libyddal_adapter.so` |
| `/configs/audiogain/youdao_player_lim.bin` | `SoundPlayer` |
| `poemrecite.json`、`speechasr.json`、`longspeechasr.json` | `SoundRecord` |
| `librknnrt.so` / `rknn_init` / `rknn_run` / `rknn_query` | `libyocr.so`、`libytts.so`、`libvhumanoffline.so`、`libYoudaoStitch.so`（+ 非引擎：librknnrt 自身、libyscreen_class.so、CaptureFrame、rknn_common_test、rknn_server、SoundPlayer 对 librknnrt.so 的串） |
| `youdao_afe_lim` / `youdao_player_lim` | `libyddal_adapter.so`、`libyddal_business.so`、对应的 libyoudao_*_lim.so、两 jsapi_export、SoundPlayer、SoundRecord |
| `/oem/…/tts/Fontsyd/model` | `SoundPlayer` |
| `/oem/…/vhuman` | `libjsapi_export.so`（secondary） |
| `/oem/…/nmt/`、`/llmModel/` | `libyddal_base_nmt.so` |

### 4.2 DT_NEEDED 过滤（17 个关键 ELF）【确证】（E-de70cfbfba31）

| 对象 | NEEDED 总数 | 其中引擎/运行时相关 |
|---|---:|---|
| libyocr.so | 11 | **librknnrt.so**、libgomp.so.1 |
| libytts.so | 10 | **librknnrt.so** |
| libyasr2.so | 7 | libgomp.so.1（**无 librknnrt**） |
| libmini-nmt.so | 5 | 无（z/m/gcc_s/c/ld） |
| libqwen2translate.so | 6 | libmini-llm.so |
| libmini-llm.so | 5 | 无（**无 librknnrt**） |
| libvhumanoffline.so | 23 | **librknnrt.so**、libgomp.so.1 |
| libfuzzy_search.so | 4 | 无 |
| libyddal_base_nmt.so | 28 | libmini-nmt.so、libmini-llm.so、libqwen2translate.so、common_resourcemanager、base_core/controls/ipc/log |
| libyddal_base_dict.so | 25 | libfuzzy_search.so、base_core/controls/ipc/log |
| libyddal_business_core.so | 47 | libyocr、libYoudaoStitch、libmini-nmt、libmini-llm、libqwen2translate、libyddal_base_nmt、libyddal_base_dict、libfuzzy_search、common_soundrecord/soundplayer/videoplayer、adapter_core 等 |
| libyddal_common_soundrecord.so | 29 | adapter_core、base_core/controls/ipc/log |
| libyddal_common_soundplayer.so | 29 | adapter_core、base_core/controls/ipc/log |
| SoundPlayer | 46 | **libytts.so、librknnrt.so**、libfuzzy_search.so、libyoudao_afe_lim.so、libbf.so、libyddal_adapter/base/db/base_core/controls/ipc/log |
| SoundRecord | 45 | **libyasr2.so**、libfuzzy_search.so、libyoudao_afe_lim.so、libbf.so、libyddal_adapter/base/db/base_core/controls/ipc/log（**无 librknnrt**） |
| ResourceManager | 25 | base_core、base_controls、base_ipc、base_log |
| usr/bin/miniapp | 27 | libyddal_base_log.so（其余第三方/系统） |

- 结论：**RKNN 计算面 = OCR / TTS / vhuman**；**CPU 面 = ASR（ncnn+KenLM）、NMT/LLM、localdict/模糊搜索**。【确证 NEEDED/推断执行面】
- `libjsapi_export_core.so` 与 `libjsapi_export.so` 各自 NEEDED 全部 21 个 yddal 库（L3-03）；两库亦 NEEDED libyocr/libmini-nmt/libqwen2translate/libmini-llm（L3-04）。【确证】

---

## 5. 端到端调用链（app → JSAPI → yddal → 引擎 .so → rknn/rknnrt/RKNPU）

> 约定：箭头 = 链接/符号/串级证据；`→` 的“调用次序”除注明日志外均为【推断】。JS 侧入口多为 app 内 JS 或全局 JSAPI 信号，具体调用点未做运行抓取【未知】。

### 5.1 OCR（miniapp 进程）【确证（库/串）/推断（次序）】

```text
小程序 JS / falcon 扫描流程（结果显示为 JSGlobalProxy 信号：onOcrStart / onOcrResultChanged / onOcrComplete / onOcrStop；方法 addUseOcrAppId / disableCapAndOcr）【确证符号】
  └─ libjsapi_export_core.so ──NEEDED──> libyocr.so（无直接符号导入，L3-04）
libyddal_business_core.so ──NEEDED──> libYoudaoStitch.so ──UND 12 个 yocr_*──> libyocr.so
  └─ libyocr.so [串 rk3562.cfg；NEEDED librknnrt.so]
        ├─ 路由：rk3562.cfg → 10 个 *.rknn.encrypt（detect/parag/formula_det/rec-pro×3/rec-flow×3/torn-line）
        ├─ rknn_init / rknn_query / rknn_inputs_set / rknn_run / rknn_outputs_get / rknn_destroy → librknnrt.so
        │     → /dev/dri/renderD129 → RKNPU driver 0.9.1（L0-01）
        └─ ncnn 符号（formula_cnn…）+ formula npz/查表 + 加密装载符号（L6-05）
```

- 运行态：miniapp pid 260 maps `libyocr.so`、`libYoudaoStitch.so`、`librknnrt.so`（4 段）；rknn 路径为 `/oem/YoudaoDictPen/output/libs/librknnrt.so`。【确证】（E-946f98f79e91）
- JS 直调类：core 16 类中无独立 `JSOcrProxy`；OCR 触发入口（扫描/应用 JS）未在本次核实【未知】。【确证类表/未知入口】

### 5.2 ASR（SoundRecord 进程）【确证（符号/日志/映射）/推断（次序）】

```text
小程序 JS（录音服务 record-service: JSSpeechProxy / libjsapi_record.so；L5-10）
  └─ YSoundRecordInterface（libyddal_common_soundrecord.so）→ YUbusSender/Center + YShmSync（SysV shm + 命名 sem）
        → SoundRecord 进程（pid 798，14 线程；线程名 SoundRecord×3、UbusCenter×4、RecordAdapter_…）
              ├─ DT_NEEDED + 12 个 ydasroffline:: 导入 → libyasr2.so
              │     ├─ InitASR(dir) → LoadConf(dir/conf.json) → InitMem → InitASREngine（日志逐步）
              │     ├─ model-weight.npz（293 npy：encoder 12L / decoder 2L+r2l / CTC；f32 6 / i16 57 / i8 230）
              │     ├─ cnnblock/model.param + model.model（ncnn f32；日志确认加载）
              │     ├─ words.txt（11,639 token，sos/eos 11638）
              │     └─ 4gram.bin（KenLM v5）；ASRStart/AcceptWaveform/WaitASREnd/ASREnd
              └─ 在线面：SetUseYDOnlineASR + speechasr.json（appKey/appSecret，值脱敏）+ WebSocket（见 L7）
```

- CPU 证据：libyasr2.so 的 NEEDED 仅 `libgomp,z,stdc++,m,gcc_s,c,ld`（无 librknnrt）；SoundRecord 进程 maps 无 librknnrt；采样时 SoundRecord 打开的 fd 含 `asr/cn6en4_common6_…_20220623.4gram.bin`。【确证】（E-de70cfbfba31、E-946f98f79e91）
- SoundRecord 日志（L6-03，2026-12-15 14:46）：`Start LoadConf. /oem/…/asr/` → `success load model` → `LoadNcnnParam/Model … cnnblock` → `SearchType::kPrefixBeamSearch` → `Loading ngram language model` → `InitASR time_use = 1425`。【确证】（L6-03 E-099bd1fad1ff）
- 线程：conf `am_thread_num=3`；日志有 `start decode_thread_func` / `decode_ready=false` / `accept_sample_ready=false`；采样见 `SoundRecord` 同名线程 ×3（与 3 的吻合为观察，是否即 am_thread_num 线程池【未知】）。【确证/推断】

### 5.3 TTS（SoundPlayer 进程）【确证（符号/串/映射）/推断（次序）】

```text
JSSoundPlayerProxy（core：playTts / playStreamTts / stop …）
  └─ YDALAPI::YSoundPlayerModule（libyddal_business_core.so）→ YSoundPlayerInterface（libyddal_common_soundplayer.so）
        → YShmSync + YUbusCenter/YUbusSender → SoundPlayer 进程（pid 366；线程含 sp_read_shm、sp_data_monito、YAudioOutput…）
              ├─ NEEDED + 导入 6 个 tts_* → libytts.so（8,328,928 B；10 个导出）
              │     ├─ tts_preInit / tts_init → conf.json（initConf；encoder_path/…/voc_path）
              │     ├─ 6 音色 × 5 rknn = 30 个（在盘 30/30）
              │     ├─ rknn_init/query/inputs_set/run/outputs_get/release/destroy → librknnrt.so
              │     ├─ frontend：.fst / MeCab/Darts / 6 个量化 npz（230 npy）/ .mnn.bin.* / rule / engdict*.dat / patch.txt.bin / matrix.bin
              │     └─ localdict/tts.bin（127 B XOR 0x41）
              └─ 在线候选：串 https://openapi.youdao.com/ttsapi；conf system.options online=1；是否/何时启用【未知】
```

- 运行态：SoundPlayer pid 366 maps `libytts.so`(4 段)、`librknnrt.so`(4 段，路径 `/oem/YoudaoDictPen/output/libs/librknnrt.so`)、`libfuzzy_search.so`、`libyoudao_afe_lim.so`、`libbf.so`、`libyddal_base_ipc.so`；采样无 conf/model fd 打开。【确证】（E-946f98f79e91）
- 边界：JS `streamTTS`（JSStreamTTSProxy → YDALAPI::YTTSPLAYER::YStreamTTSModule，L4-02）与离线 `libytts.so` 不是同一实现；二者何时切换【未知】（L6-04 §7）。【确证】
- 线程：conf `acoustic_thread=1`、`vocoder_thread=1`；SoundPlayer 采样线程名 `sp_read_shm`（共享内存读）与 `sp_data_monito`（监控）见其名；是否对应 conf 线程池【未知】。【确证字面/未知】

### 5.4 NMT-LLM（miniapp 进程）【确证（NEEDED/映射/串）/推断（绑定）】

```text
JSGlobalProxy.translate（core 方法名 token 命中；另有 isAsrLocalEnabled / getUseLLMStatus / setUseLLM）
  └─ libyddal_business_core.so → libyddal_base_nmt.so（YAsyncLocalTranslator；localTransThreadFunc；串 /oem/…/nmt/、/llmModel/、c2e、e2c）
        ├─ libqwen2translate.so ──NEEDED+5 符号导入──> libmini-llm.so
        │        └─ libmini-llm.so [串 /model.cfg、model.cfg、model-path、tokenizer-path；SimpleConfig]
        │              └─ llmModel/{model.cfg → model.npz 628 npy（24 层/1024/2816/108,968）、tokenizer.txt}
        └─ 直连 NEEDED libmini-nmt.so（Transformer NMT，见 5.5）与 libmini-llm.so
```

- `libmini-llm.so` 无 librknnrt NEEDED（仅 libstdc++/libm/libgcc_s/libc/ld）→ 计算在 CPU【推断，未实测】（L6-01 §1.3）。【确证 NEEDED/推断】
- 运行态：miniapp pid 260 maps `libyddal_base_nmt.so`、`libqwen2translate.so`、`libmini-llm.so`、`libmini-nmt.so`（各 4 段）。【确证】（E-946f98f79e91）
- `libyddal_base_nmt.so` 反向 NEEDED 消费者 4 个（business_core、business、core jsapi、secondary jsapi；L6-02）。【确证】
- 线程：`YAsyncLocalTranslatorPrivate::localTransThreadFunc`（导出符号）与 conf `num-threads=8`；采样 miniapp 线程名中未出现与 llm 同名线索【未知】。【确证符号/未知】

### 5.5 Transformer NMT（miniapp 进程）【确证（符号/串）/推断（目录归属）】

```text
libyddal_base_nmt.so
  ├─ libmini-nmt.so [NEEDED 5：z/m/gcc_s/c/ld；导出 Init/CheckData/Destroy/interrupt/updatePatch/TranslatorParas；
  │     串 YBBENCI、model.npz、trans.codec、/Dic/jieba.dict.utf8、NPU model implementation required]
  │     ← 由 base_nmt 导入 6 符号；消费 transformer_c2e/（14 键 model.cfg + model-140000-qsh64.bin + 词表/codec/lang_resource）【推断】
  └─ libqwen2translate.so [串 YBBENCI、model.dat、MINI-LLM-PATCH、patch-sentence-table]
        ← 由 base_nmt 导入 5 符号；消费 transformer_e2c/model.dat 或 llmModel/patch【推断】
```

- `transformer_c2e`/`transformer_e2c` 目录名 0 ELF 命中；`libyddal_base_nmt` 的 `/oem/…/nmt/` 前缀是唯一目录级线索 → 目录到库的最终归属【未知】（L6-02 §8.3）。【确证检索/未知】
- `libmini-nmt.so` 的 NPU 串（`NPU model implementation required`/`NPU model not initialized`）存在但无 librknnrt NEEDED/映射 → 本快照是否走 NPU 路径【未知】。【确证串/未知】

### 5.6 vhuman（miniapp 进程）【确证（NEEDED/映射/串）/未知（调用）】

```text
libjsapi_export.so（secondary；vhuman_module_init_jsapis；串 /oem/…/vhuman、/tmp/vhuman_tmp_pcm_file.pcm）
  └─ JSProxyVHuman（9 方法：start/stop/startVideoEngine/stopVideoEngine/interruptVideo/setBackgroundMode/setImageDataBuffer/sendMP3File/sendPCMFile）
        └─ 导入 12 个 vhumanoffline:: 符号 → libvhumanoffline.so（NEEDED 23：librknnrt.so、libgomp、gstreamer/ffmpeg…）
              ├─ conf.json → models[0] wenet（model-weight-hash.npz 204 npy，键名重排）+ cnnblock + words.txt（缺失）
              └─ video_stage → vhuman_96x96_fp16.rknn（mel_input 1x1x256x4 / img_input 1x6x96x96 → output 1x3x96x96）
                    + frames_weight_h256_w256.npz → rknn_* → librknnrt.so → NPU
```

- 运行态：`/proc/260`（miniapp）maps `libvhumanoffline.so` + `librknnrt.so`；无 vhuman 日志关键字（采样时刻），只证明加载【未知调用】。【确证映射/未知】
- JS 可达性：预设 .amr / JS 中 `vhuman` 字面仅 conf.json（L6-06）；调用方【未知】。【确证扫描/未知】

### 5.7 localdict（miniapp 进程）【确证（符号/映射/路径）/推断（运行）】

```text
libyddal_business_core.so（YDictQueryConnectionPrivate：loadDictFile/loadPatchDictFile/lookUp/lookUpWithFuzzyKey）
  └─ libyddal_base_dict.so（YQueryDictEngine::open/reopen/lookUp/hasWord）
        ├─ YOfflineDictParser / YFirstDictParser（readHeader / loadIndex2 / loadData / decodeXOR → zlib；L6-07 解通 29/29 块）
        └─ libfuzzy_search.so（fuzzy_search_init / init_use_cache / has_cache / exec）
数据：oem/…/output/localdict → /userdisk/uresource/localdict（117 项；无 conf）
旁路：libyddal_base_nmt.so 串 localdict/patchV2.bin（loadNmtPatch）；libytts.so 读 localdict/tts.bin
```

- 运行态：miniapp maps `libyddal_base_dict.so`、`libfuzzy_search.so`；SoundRecord/SoundPlayer 也 maps `libfuzzy_search.so`。【确证】（E-946f98f79e91）
- 快照外数据未在本次重采（L6-07 已采 117 项/4 样本）。【确证边界】
- 路径解析：libyddal_business_core 串另有旧路径 `/userdisk/resource/localdict/…`（L3-08）；实际选路【未知】。【确证串/未知】

---

## 6. 进程、线程与共享内存（本次只读采样）

### 6.1 进程与线程【确证】（E-946f98f79e91；采样时刻 pid）

| 进程（exe） | pid | comm | 线程数 | 线程名（采样） | 映射引擎库（4 段/个） | rknn 路径 |
|---|---:|---|---:|---|---|---|
| /usr/bin/miniapp | 260 | miniapp | 47 | miniapp×多、UbusCenter、SoundPlayer_1、lookupThread、threadpool_1/2/3、asio_for_ws、asio_for_timer、AppUpdater、WinInputLoop、homeKey/powerKey/headKey、volume_ctrl、delay_close_au | librknnrt、libyocr、libYoudaoStitch、libvhumanoffline、libmini-llm、libmini-nmt、libqwen2translate、libyddal_base_nmt、libyddal_base_dict、libfuzzy_search、libyddal_base_ipc、libyddal_common_soundrecord/soundplayer、libyoudao_afe_lim、libbf | oem/…/libs/librknnrt.so |
| /oem/…/SoundPlayer | 366 | main | 10 | main、asio_for_ws、asio_for_timer、audSycThread、delay_close_au、volume_ctrl、YAudioOutput、MediaPlayer_1、sp_data_monito、sp_read_shm | librknnrt、libytts、libfuzzy_search、libyddal_base_ipc、libyoudao_afe_lim、libbf | oem/…/libs/librknnrt.so |
| /oem/…/SoundRecord | 798 | main | 14 | main、SoundRecord×3、UbusCenter×4、RecordAdapter_、asio_for_ws×2、asio_for_timer、delay_close_au、volume_ctrl | libyasr2、libfuzzy_search、libyddal_base_ipc、libyoudao_afe_lim、libbf（**无 librknnrt**） | — |
| ResourceManager | 未运行 | — | — | — | — | — |

- 守护关系：`guardian_run … runSoundPlayer`（346）、`runSoundPlayer` sh（349）、`SoundPlayer`（366）；`guardian_run … runSoundRecord`（762）、`runSoundRecord` sh（765）、`SoundRecord`（798）；miniapp 无 guardian（pid 260）。【确证】
- 与 L4-07（另一时点 04:41，miniapp/SoundPlayer/SoundRecord 线程 51/11/20）不同：pid 已变化（222/343/780 → 260/366/798 系另一轮运行），**采样时点不同不作冲突**；本卡只记本次样本。【确证/推断】
- `UbusCenter` 线程语义来自 L4-07（YUbusCenterPrivate 构造脱管 std::thread，pthread_setname_np("UbusCenter") 后跑 uloop+ubus）；本次在 SoundRecord 见 4 条、miniapp 见 1 条【确证（线程名）/推断（角色）】。
- `SoundPlayer_1`（miniapp 线程名）与 `lookupThread` 的职责未反汇编【未知】。

### 6.2 共享内存（SysV）与命名信号量【确证】（E-946f98f79e91；/proc/sysvipc/shm、/dev/shm）

| shmid | size (B) | cpid | lpid | nattch | 解读（推断） |
|---:|---:|---:|---:|---:|---|
| 0 | 33,816 | 260 (miniapp) | 366 (SoundPlayer) | 2 | miniapp↔SoundPlayer 双向/单段（YShmSync） |
| 1 | 80 | 301 | 1363 | 1 | 已退出创建者的残留段 |
| 2 | 16,416 | 260 | 798 (SoundRecord) | 2 | 录音 1 段 |
| 3 | 16,416 | 260 | 798 | 2 | 录音 2 段（成对） |
| 4 | 4,096 | 260 | 521 | 2 | miniapp↔pid 521（L4-07 记 CaptureFrame 持有段；本段身份未取） |
| 5 | 4,285,984 | 521 | 260 | 2 | 同上 |
| 6 | 6,201,376 | 521 | 260 | 2 | 同上 |

- 合计 7 段 / 10,558,184 B，与 numbers `l4_07_sysv_shm_segments_live=7`、`l4_07_sysv_shm_bytes_live=10558184` 一致；创建者分布（miniapp 4、pid 521 2、已退出 1）亦与 L4-07 口径一致。【确证】
- `/dev/shm` 14 个 `sem.*`（32 B）：`AudioOutputSemMutex/Read/Write`、`IsPlaying`、`Miniapp2SoundRecordSemRead/Write`、`SoundRecord2MiniappSemRead/Write`、`SoundPlayerSemRead/Write`、`ShareRing_434f4352`、`ShareRing_434f4944`、`camera_mode`、`camera_reinit`；与 `l4_07_dev_shm_sem_files_live=14` 一致。【确证】
- 机制（承 L4-07）：libyddal_base_ipc 用 SysV `ftok/shmget/shmat/shmdt/shmctl` + 命名信号量（sem_open/sem_timedwait/sem_post）；`YShmSync`（同步读写）与 `YShmAsync`（shm 内 semaphore）；消息带 MsgType，头部布局【未知】；SoundRecord 关键串含 `/userdata/shm/SoundRecord2Miniapp`、`/userdata/shm/Miniapp2SoundRecord`（0 字节 ftok 键路径，推断）。【确证符号/未知布局】
- 段↔名称一一对应未验证（同 L4-07 unknown）。【未知】

---

## 7. NPU / RKNN 要点汇总（承 L0-01）

- RKNPU：DT `npu@ff300000` compatible `rockchip,rk3562-rknpu`；驱动 `RKNPU` 0.9.1；设备节点经 DRM：`/dev/dri/card1`、`/dev/dri/renderD129`；6 档 OPP 300–800 MHz，governor `rknpu_ondemand`；无 `/dev/rknpu*`。【确证】（L0-01 §5）
- 用户态两份 librknnrt：`usr/lib/librknnrt.so` 4,892,656 B（sha256 `668b1e2e…`）与 `oem/…/libs/librknnrt.so` 4,892,776 B（sha256 `59f7b1a6…`）；本次采样 miniapp 与 SoundPlayer 的 maps 均指向 **oem 副本**（`/oem/YoudaoDictPen/output/libs/librknnrt.so`），部分回答 L0-01“实际加载哪一份”的未知（仅覆盖这两个进程）。【确证】（E-946f98f79e91；L0-01 §5.3）
- 走 RKNN 的引擎：libyocr（10 模型）、libytts（30 模型）、libvhumanoffline（1 模型）；libYoudaoStitch 含 rknn 串（是否另有 RKNN 调用未验证）【确证/未知】。
- 不走 RKNN：libyasr2（ncnn cnnblock + KenLM CPU）、libmini-llm（AWQ 4-bit CPU）、libmini-nmt、libqwen2translate、libfuzzy_search【确证 NEEDED/映射；脱 CPU 推断】。
- 量化/精度摘要见各桶：OCR 10 模型 RKNN 1.5.1b18（L6-05）；TTS 30 模型（1.5.1b18×23 + 1.4.3b3×7，L6-04）；vhuman RKNN 1.5.0+1fa95b5c（L6-06）；ASR NPZ f32/i16/i8（L6-03）；LLM AWQ 4-bit + int8 embedding（L6-01）。【确证】（L6-01..06）

---

## 8. 数字口径与 Proposal

### 8.1 与 numbers.json 对齐

- 本卡引用的既有键值全部一致：`ocr_models_referenced_by_cfg=12`、`ocr_models_on_disk=10`；`l6_03_conf_options=38`、`l6_03_npz_entries=293`、`l6_03_npz_encoder_layers=12`；`l6_04_tts_voices=6`、`l6_04_tts_breakdown.rknn.files=30`、`l6_04_tts_files_total=101`；`l6_01_model_cfg_bytes=64`、`l6_01_npz_entries=628`、`l6_01_npz_layers=24`、`l6_01_hidden=1024`、`l6_01_vocab=108968`、`l6_01_intermediate=2816`、`l6_01_tokenizer_lines=216730`；`l6_02_nmt_dir_files=27`；`l6_06_conf_options=22`、`l6_06_conf_video_stage=10`、`l6_06_conf_rtmp_stage=6`；`l6_07_entries=117`；`l4_07_sysv_shm_segments_live=7`、`l4_07_sysv_shm_bytes_live=10558184`、`l4_07_dev_shm_sem_files_live=14`。【确证】
- `l4_07_live_threads_by_proc` = 51/11/20 为 04:41 时点样本；本次为 47/10/14（另一轮 pid），**不是冲突**，不写回 numbers 既有键。【确证/推断】

### 8.2 Proposal（不改 numbers.json / coverage.json / glossary.md / conflicts.md / SPEC.md）

- Proposal: numbers.json 新增 `l6_08_config_entries=26`（口径：evidence/L6-08/01_config_inventory.tsv 数据行数，模型 7 组 + 服务/运行 + miniapp 资源 + 缺失引用 + 无 conf 目录）
- Proposal: numbers.json 新增 `l6_08_elf_scanned=670`（口径：output/libs + 两处 jsapis + usr/lib + usr/bin + 4 目标二进制；evidence/L6-08/03_elf_config_refs.txt 首行）
- Proposal: numbers.json 新增 `l6_08_c2e_model_cfg_bytes=341`（口径：transformer_c2e/model.cfg stat；L6-02）
- Proposal: numbers.json 新增 `l6_08_live_threads_sample={"miniapp":47,"SoundPlayer":10,"SoundRecord":14}`（口径：W8 单次 /proc 采样 pid 260/366/798；volatile，不替代 l4_07 键）
- Proposal: numbers.json 新增 `l6_08_live_pids_sample={"miniapp":260,"SoundPlayer":366,"SoundRecord":798}`（同上；volatile）
- Proposal: numbers.json 新增 `l6_08_cfg_ref_matrix=21`（口径：01_config_inventory.tsv 26 行中 referenced_by 含引用者或推断线索的 21 行；其余 5 行为清单/无引用项）
- Proposal: conflicts.md 不新增（本次未发现数值矛盾；L4-07 线程数差异已按时点说明）

---

## 9. 未确认清单（与 front-matter 一致）

1. 【未知】深度 II：无任何推理 API 调用与输入输出样例。
2. 【未知】`transformer_c2e`/`transformer_e2c` 到 libmini-nmt / libqwen2translate / libmini-llm 的最终绑定（目录名 0 命中；需 openat/LD_DEBUG/反汇编）。
3. 【未知】各 conf 的线程数（num-threads=8 / am_thread_num=3 / acoustic_thread=1 / vocoder_thread=1 / workers_num=2）是否真被用于建线程池。
4. 【未知】`yd_dbus_session.conf` 使用方（0 引用）。
5. 【未知】`configs/soundeffect/*.conf` 两条引用在快照缺失的原因与运行期实际存在性。
6. 【未知】3 份混淆 .bin（bf / afe_lim / player_lim）明文格式。
7. 【未知】localdict 新旧路径优先级与本地词典调用次序。
8. 【未知】采样映射≠调用；ResourceManager 未运行。
9. 【未知】`speechasr.json`/`poemrecite.json`（凭据已脱敏）消费点与生效条件。
10. 【未知】libmini-nmt 的 NPU 串是否可达（无 rknnrt NEEDED）。

---

## 10. 证据索引（Tier 1，均解析到 `evidence/L6-08/manifest.json`）

| E ID | 文件 | 内容 |
|---|---|---|
| E-10f90105bd55 | `01_config_inventory.tsv` | 26 个配置/数据入口：路径/字节/sha256/引用者/要点 |
| E-aaad066e5266 | `02_config_contents.txt` | 配置原文摘录（sha256 表、miniapp 资源、zlog×4、yd_dbus_session、poemrecite/speechasr [REDACTED]、rk3562.cfg、两份 model.cfg、3 份 .bin hex、asr/tts/vhuman conf 全文） |
| E-de70cfbfba31 | `03_elf_config_refs.txt` | 670 ELF 的 36 个配置/模型/rknn 串命中表 + 17 个关键 ELF 的 DT_NEEDED 过滤 |
| E-1264180701ac | `04_elf_config_strings.txt` | 配置相关可打印串上下文（构建源码路径已脱敏） |
| E-946f98f79e91 | `05_pen_process_probe.txt` | 笔上只读：3 进程线程/映射/rknn 路径/4gram fd、SysV shm 7 段、/dev/shm 14 sem |
| E-8a2409ecb895 | `06_model_config_summary.json` | 7 引擎结构化汇总（conf/加载者/上游/进程/rknn/线程/模型 + NPU 运行时） |
| E-020ae7a3731a | `README.md` | 证据包说明、口径、复现 |
| E-cc5b194652ca | `scripts/build_evidence.js` | 生成 01/06/manifest（__dirname 相对） |
| E-459297474edc | `scripts/collect_configs.sh` | 服务器只读配置采集（argv 传 rootfs 根） |
| E-2f67460321a9 | `scripts/normalize_evidence.js` | 原始输出归一/脱敏 |
| E-ba6ca019ca05 | `scripts/probe_pen.sh` | 笔只读 /proc 采样（stdin sh -s） |
| E-70148f1a782d | `scripts/scan_config_refs.py` | ELF 配置串 + DT_NEEDED 扫描 |
| E-5f98d12b3594 | `scripts/scan_config_strings.py` | ELF 配置串上下文扫描 |

- Tier 0 说明：本次未保留模型/库二进制原始物；如需原始输出，按 SPEC §3 存 `vault_evidence_raw/L6-08/`（本包未落盘）。【确证】

---

## 11. 交叉引用

- 上游/引擎：docs/L3-03-libyddal平台层.md、docs/L3-04-引擎库.md、docs/L0-01-SoC与总线.md
- 接口/IPC：docs/L4-01-JSAPI_core.md、docs/L4-02-JSAPI_secondary.md、docs/L4-07-IPC线程模型.md
- 模型明细：docs/L6-01-NMT-LLM.md、docs/L6-02-Transformer-NMT.md、docs/L6-03-ASR.md、docs/L6-04-TTS.md、docs/L6-05-OCR.md、docs/L6-06-vhuman.md、docs/L6-07-localdict.md
- 应用/服务侧：docs/L5-04-小语种翻译.md、docs/L5-10-录音服务.md、docs/L5-24-拍照朗读.md、docs/L0-06-音频.md
