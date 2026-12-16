---
id: C2
type: chapter
layer: cross
title: "扫描→OCR→翻译→TTS"
rubric: 跨层
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: "跨层综合：从扫描头按键/取帧、OCR、文本后处理、查词与离线/在线翻译，到结果渲染、TTS/ASR；覆盖 L0–L7 的静态证据、只读运行态映射与协议线索"
owner: w10
reviewer: ""
evidence: []
unknowns:
  - "扫描头按键（KEY_OPEN 134）与 SC2356 供电/出流状态之间没有动态因果证据：sensor 在开机 probe 期已上电并出流，CaptureFrame 亦为常驻进程（L0-04/L0-07）"
  - "JSHeadCameraProxy 8 方法到 CaptureFrame 的 IPC、共享内存段名与帧格式/帧率未取得直接证据（L0-04）"
  - "未执行 OCR 推理：无图像输入/识别文本样例，10 个模型的实际路由与失败回退未验证（L6-05）"
  - "rec-flow 输出类维 23247 与 cfg 绑定 label.skq.23377（23376 行）的关系未知（C-001）"
  - "离线翻译的三条模型路径（localdict/NMT、Transformer c2e/e2c、Qwen2 LLM）之间的选择条件与优先级未知（L6-01/L6-02/L6-08）"
  - "未执行 TTS 合成或在线 TTS：6 音色选择、tts.bin 读音覆盖、离线/在线切换条件均未验证（L6-04/L7-04）"
  - "在线翻译/扫描问答的实际签名器、完整请求字段与错误恢复未抓包；扫描问答 /ws/scanner 端点存在 C-100 证据冲突（L7-01/L7-04）"
  - "ASR 的离线/在线选择、语音输入回到扫描问答后的文本流未实测（L6-03/L7-04）"
  - "L5-16/L5-04 等应用页面的 JS→native 调用为 atom 共现与静态桥推断，未打开小程序录屏或抓包（L5-04/L5-16）"
  - "数字口径：模型 I/O shape、按键 code 等细节在 numbers.json 未单列；见 §4 Proposal（未修改共享源）"
updated_at: 2026-12-16
---

# C2 · 扫描→OCR→翻译→TTS

> 本章是全库的跨层综合，不是新的证据桶。结论回指已收桶卡（L0–L7）与各桶公开证据 E-ID；涉及运行时序的箭头，除明确标注日志/只读 proc 证据外，均按【推断】处理。快照为 SNAP-2026-12-15，设备只读补采发生在 2026-12-16。

**一句话结论**：这台词典笔的“扫描→OCR→翻译→TTS”不是一条由单一应用或单一引擎完成的链，而是 **常驻取帧进程 CaptureFrame + miniapp 进程内多套推理/词典库 + SoundPlayer/SoundRecord 双守护进程 + 云端回退** 的组合；每一段都有明确的二进制/模型证据，但**没有任何一段端到端运行抓包**，故整体深度为 **II**（静态解剖）。【确证：L0-04/L2-04/L3-04/L6-05/L6-08；未知：端到端运行】

## 0. 一页速览

1. **按键不等于已证实的“扫描头上电键”**：Orange 的头部键是 input3/led_control 的 KEY_OPEN（code 134），经 libydhal_devices.so + hal_key_config.json 进入上层；但 SC2356 是在内核 probe 期由 __sc2356_power_on 上电并开流，CaptureFrame 又是开机常驻服务。按键是否切换 sensor 电源/重开流，未验证。【确证：按键节点/驱动；推断/未知：按键→电源因果】〔L0-04 §5.2、L0-07 §7.3〕
2. **取帧侧拥有独立且明确的硬件面**：全机 36 个 video 节点，扫描头 A 路占 18 个；CaptureFrame（PID 483 采样）持 /dev/video22（rkisp-vir0 mainpath）与 23（selfpath）；rkaiq_3A_server 另持多路 3A/统计节点。CaptureFrame 字符串含 GetShareMem/UnlinkShareMem/oid_push_frame/check_OID，但 IPC 段名和帧格式未取到。【确证：节点/fd；推断：共享内存输出；未知：格式/帧率】〔L0-04 §5.3、§6.3〕
3. **OCR 完全在 miniapp 进程内完成**：libYoudaoStitch.so（导入 12 个 yocr_* 符号）→ libyocr.so（57 个公开入口）→ librknnrt.so → RKNPU；rk3562.cfg 引用 12 个互异 .rknn 名（在盘 10 + 缺失 2），/oem/YoudaoDictPen/output/ocr/ 共 22 文件、151,583,154 B，10 个 .rknn.encrypt 仍含明文 RKNN attrs。【确证：符号/文件/cfg；未知：实际识别】〔L6-05 §1/§4/§7，L3-04 §4.1，E-915406d1dde9、E-49e47edc7873、E-a63f4c2127ca〕
4. **文本后处理主要是解码与补丁，而非独立模型**：libyocr 导出 decode_greed_skq/decode_greed/decode_formula/decode_handwritten，使用 label.skq.23377（23,376 行，含 1 个空格条）、ocr_patch.bin（词首/词中补丁）、conver.list（123 行 LaTeX→符号）、formula_decode_table（8,293 行）与 formula_v1.1.6.npz（105 个 npy）；libYoudaoStitch 另引 Haar 级联 cascade_0507.xml 与 stroke_table.txt（12,565 行）。具体调用次序未反编译/未运行。【确证：符号/表；推断：后处理次序】〔L6-05 §5–§8，L3-04 §4.1，L3-05 §0〕
5. **查词走本地词典引擎，不依赖 OCR 模型**：libyddal_business_core 的 YDictQueryConnectionPrivate::{loadDictFile,lookUp,lookUpWithFuzzyKey} → libyddal_base_dict 的 YQueryDictEngine → YOfflineDictParser/YFirstDictParser + libfuzzy_search。 /userdisk/uresource/localdict 实测 117 项 / 1,928,240,634 B，100 个 .dat（65 完整 + 35 patch）；4 个全量样本的 29/29 逻辑块已离线解通（XOR 流 + zlib）。【确证：调用边/清单/解码；未运行查词】〔L3-08 §5，L6-07 §0，E-870ab9615217、E-c9f411493cf4〕
6. **机器翻译存在“词典 + 两套离线模型 + 在线回退”四类资源**：本地 localdict（含 patchV2.bin）之外，/oem/.../nmt/ 有 Transformer NMT（c2e 21 文件、e2c 3 文件，YBB 明文/混淆容器）与 Qwen2 系 LLM 三件套（llmModel/model.npz 273,048,446 B、628 个张量、24 层、108,968 词表、4-bit AWQ 样式）；在线侧有 fanyidan.youdao.com/fanyidanapi 与 fanyiegg-test。哪类输入走哪条路径是最大未知。【确证：文件/符号/串；未知：路由与输出】〔L6-01 §1–§5，L6-02 §3–§8，L5-04 §7，E-9d1be2bbbd1d、E-ce16adce3924〕
7. **TTS 主力是离线 RKNN，声音由 SoundPlayer 统一送出**：JSSoundPlayerProxy（21 成员）→ libyddal_common_soundplayer/ubus YSOUNDPLAYER → SoundPlayer → libytts.so（10 导出）→ librknnrt.so；tts/ 共 101 文件 / 424,073,714 B，含 30 个明文 RKNN（6 音色 ×5）与 69 个前端文件。在线流式 TTS 另有 stream_tts（2 个环境端点）与 /ws/tts、/zhiyun/tts 等分支，何时切换未知。【确证：符号/模型/端点；未知：音色选择与回退】〔L6-04 §3–§7，L3-04 §4.2，L4-01/02，L7-04 §5〕
8. **语音输入旁路是独立录音服务**：SoundRecord 进程映射 libyasr2.so，离线模型目录 7 文件 / 75,516,315 B（wenet 293 张量、12 层 encoder、2 层 decoder、4-gram KenLM），日志有 InitASR time_use=1425；在线 ASR 另有 12 条 wss 端点。它不经过 libytts，结果回到问答/翻译的 JS 层。【确证：库/模型/日志；未知：选择与返回时序】〔L6-03 §0/§8，L6-08 §5.2，L7-04 §5.5〕

## 1. 端到端总览

~~~text
[物理/内核层 L0/L1/L2]
  头部键 led_control(KEY_OPEN 134) ──► libydhal_devices + hal_key_config.json
         │ (按键事件分发中间段未动态实证)
         ▼
  JSButtonEventModuleProxy.onHeadButtonPress/Release ──► JSGlobalProxy.startScan / setIsOpenScan
         │
         ▼
[扫描头 A: SC2356 5-0030] ── csi2-dphy0 ── mipi0-csi2 ── rkcif-mipi-lvds ── rkisp-vir0
         ▲ (开机 probe 已 __sc2356_power_on；按键是否控制电源未知)
         │ V4L2 / rkcif / rkisp
  rkaiq_3A_server (3A)     CaptureFrame (guardian_run 常驻，video22/23)
                                   │ 字符串: GetShareMem / oid_push_frame / check_OID
                                   ▼ 帧/OID 输出（共享内存？格式未知）
[应用层 L4/L5: /usr/bin/miniapp (QuickJS + falcon + libjsapi)]
  JSHeadCameraProxy (headCamera, 8 方法) ──► 应用 JS 扫描/结果页
         │
         ├─► libYoudaoStitch.so ──► libyocr.so ──► librknnrt.so ──► RKNPU
         │        (反向导入 12 个 yocr_*)      │ rk3562.cfg → 10 个 .rknn.encrypt
         │                                    └─ label.skq.23377 / ocr_patch / formula_*
         │
         ├─► 查词: libyddal_business_core ─► libyddal_base_dict ─► YOffline/YFirstDictParser
         │                                  └─► libfuzzy_search        ▲
         │                                                           └─ localdict (100 .dat)
         │
         ├─► 翻译: libyddal_base_nmt (YAsyncLocalTranslator)
         │        ├─ libmini-nmt.so ◄── transformer_c2e / transformer_e2c
         │        └─ libqwen2translate.so ─► libmini-llm.so ─► llmModel/{model.cfg,npz,tokenizer}
         │
         └─► 结果页 JS（Vue2 渲染）──► JSSoundPlayerProxy / JSStreamTTSProxy
                                    │
[音频服务层 L2/L0-06]              ▼
  SoundPlayer (guardian_run; PID 343 采样) ──► libytts.so (tts_init/push_text/tts_get_wave)
         │                                      ├─ conf.json: 6 音色 × 5 RKNN
         │                                      └─ frontend/ 69 文件 + tts.bin(127 B)
         │ PCM (或在线流式音频)
         ▼
  libydhal_devices (hal-audio) ──► libasound 定制 1.2.4 ──► speexrate 48k → rockaa → softvol
         └─► hw:0,0 ──► RK817 codec ──► speaker / HP

[云端回退 L7]
  fanyidan.youdao.com/fanyidanapi  ◄── 小语种翻译在线路径 (test: fanyiegg-test)
  openapi.youdao.com/stream_tts/stream_tts ◄── JSStreamTTSProxy / YStreamTTSModule
  hardware-wrapper-server.youdao.com/ws/tts ◄── 拍照朗读 wrapper
  dictpen-server(.youdao.com)/zhiyun/tts ◄── 查词问答 requestOnlineTTS
  wss://openapi.youdao.com/stream_* / voice wrapper ◄── 在线 ASR (SoundRecord)

[语音输入旁路 L6-03]
  JS record-service / libyddal_common_soundrecord ──► SoundRecord (PID 780 采样)
       └─ libyasr2.so (CPU ncnn+KenLM) / 在线 ASR 12 端点 ──► 文本回 JS 问答/翻译
~~~

**读图约定**：【确证】箭头只表示存在二进制/符号/字符串级依赖；除注明日志或 /proc 事实外，不表示已观测到一次真实调用。图中 ? 或未标注的中间段为核心未知。【确证：方法约定】

## 2. 分阶段详解

### 2.1 阶段表（谁→谁 / 输入输出 / 关键数字 / 证据 / 置信）

| 阶段 | 谁 → 谁 | 输入 → 输出 | 关键数字 | 证据桶 / E-ID | 置信 |
|---|---|---|---|---|---|
| 0 触发 | 头部键 led_control → libydhal_devices → 上层 JSAPI | 物理按下 → KEY_OPEN 事件 / 扫描状态 | 头部键 code 134；Orange 仅 3 按键角色 | L0-07 §7.3；L4-01 §3 | 确证节点；推断分发 |
| 1 取帧 | SC2356 → rkcif/rkisp → CaptureFrame → 共享缓冲 → JSHeadCameraProxy | 光信号 → V4L2 帧 → OID 裁剪/共享内存 | 全机 36 video；扫描头 18；window 496×360@184,192 | L0-04 §5.2–§6；E-82aa6fe7b835 | 确证节点/映射；推断 IPC |
| 2 OCR | miniapp → libYoudaoStitch → libyocr → librknnrt → RKNPU | 图像（cv::Mat）→ 检测/段落/识别 → 字符序列 | 10 模型；22 文件 151,583,154 B；cfg 12 名 | L6-05；L3-04 §4.1；E-a63f4c2127ca | 确证模型/cfg；未知推理 |
| 3 文本后处理 | libyocr 解码器 + libYoudaoStitch + 上层字符串工具 | logits/框 → 文本 + 切分/公式/笔顺 | label 23,376；pro 23377；flow 23247；表 8,293/123/12,565 | L6-05 §5–§8；L3-05 §0；L4-01 §3 | 解码符号确证；次序推断 |
| 4 查词 | libyddal_business_core → libyddal_base_dict → parser + fuzzy | 词/句字符串 → 释义 JSON / 建议 | localdict 117 项 1.93 GB；100 .dat；4 样本 29/29 块 | L3-08 §5；L6-07 §0；E-d6c9088f1ae7 | 调用边确证；未运行 |
| 5 翻译 | libyddal_base_nmt → libmini-nmt / libqwen2translate→libmini-llm；或在线 API | 源句/方向 → 译文（离线或在线） | nmt 27 文件 394,350,285 B；LLM 628 张量/24 层/108,968 词 | L6-01；L6-02；L6-08 §5.4–§5.5 | 文件/符号确证；路由未知 |
| 6 渲染 | app JS/Vue2 → 结果页组件 → JSSoundPlayerProxy | 结果对象 → 页面文本/列表/音频触发 | 小语种翻译 8 页；查词问答 3 页 | L5-04 §2/§6；L5-16 §2/§5/§6 | atom 确证；未运行 |
| 7 TTS | JS → 音频服务 → SoundPlayer → libytts → ALSA | 文本/SSML → 音素 → mel → PCM → 扬声器 | 101 文件 424,073,714 B；30 RKNN；6 音色 | L6-04 §3–§7；L3-04 §4.2；L0-06 | 符号/数据确证；未合成 |
| 8 语音旁路 | 录音服务 → SoundRecord → libyasr2 / 在线 ASR | PCM → 文本 → 问答/翻译 | 7 文件 75,516,315 B；InitASR 1425 ms | L6-03；L7-04 §5.5 | 日志/端点确证；端到端未知 |

### 2.2 阶段 0：按下扫描键与扫描头电源

- 【确证】Orange 的物理按键角色只有 3 个：电源 rk805-pwrkey→KEY_POWER(116)、Home adc-keys→KEY_HOME(102)、头部键 led_control→KEY_OPEN(134)；input-event-daemon 的 [Keys] 全部注释，按键语义走 libydhal_devices.so 读取 /usr/configs/hal_key_config.json，按 /dev/input/by-path/%s 打开设备。【确证】〔L0-07 §7.3、§8；numbers l0_07_orange_hal_key_roles=3〕
- 【确证】libydhal_devices.so 被 /usr/bin/miniapp 映射，miniapp 同时持有 event0/2/3/4/8；JSButtonEventModuleProxy 有 51 个成员（4 方法、45 信号、2 生命周期），头部事件为 onHeadButtonPress/onHeadButtonRelese、onHeadCameraPreviewButton*，isHeadButtonPressed 可查询状态。【确证：库/成员；推断：运行调用】〔L0-07 §7；L4-01 §3 JSButtonEventModuleProxy〕
- 【确证】JSGlobalProxy 侧另有 startScan、startAlmondMultiScan、setIsOpenScan、addUseOcrAppId/deleteUseOcrAppId、disableCapAndOcr 等扫描/Ocr 门控方法，以及 onOcrStart/onOcrResultChanged/onOcrComplete/onOcrStop、onScanWordResultChanged/onTranslateFinished 等 36 个信号；JSGlobalProxy 共 172 成员（119 方法、2 异步、36 信号、2 生命周期、13 其它）。【确证：符号；推断：按下→startScan】〔L4-01 §3 JSGlobalProxy；E-b258c1f7a568〕
- 【确证】SC2356（front，i2c 5-0030，DT smartsens,sc2356）在开机后 0.407–0.667 s 经 csi2-dphy0/mipi0-csi2/rkcif-mipi-lvds/rkisp-vir0 探测成功；dmesg 有 __sc2356_power_on（0.637123 s）、sensor id 0XEB15、9 modes、默认非 HDR 496x360、link freq 648,000,000 Hz、pclk 81/121.5 MHz；2.910304 s 窗口 496x360@184,192；2.939 s stream[0] start streaming，2.956 s 进入 QUICK_STREAM_ONLY 等命令。【确证】〔L0-04 §5.2，E-82aa6fe7b835；numbers camera_head_video_nodes=18、video_nodes_total=36〕
- 【推断/未知】sensor 由 avdd/dovdd/dvdd 三路 regulator 与 pwdn-gpios 支撑，probe 告警（缺 reset-gpios、无 sleep pinstate、window overflow）未阻断出流；CaptureFrame 与 rkaiq_3A_server 在开机后常驻并保持节点打开，因此**现有证据更支持“按键仅触发上层扫描流程/预览状态”，不支持“按下才给 SC2356 上电”**；按键是否切换 sensor 电源或 QUICK_STREAM 命令未验证。【推断/未知】〔L0-04 §5.2–§6；L2-04 进程表〕

### 2.3 阶段 1：CaptureFrame 取帧与交给上层

- 【确证】CaptureFrame 由 /usr/bin/runCapFrame 经 guardian_run 启动；采样时 PID 483、62,040 B，打开 /dev/video22（rkisp_mainpath）与 /dev/video23（rkisp_selfpath）；映射 librkcam.so.1.0、libcam_media.so、librga.so.2.1.0、libsensor.so、OpenCV 3.4.15（core/imgproc）、librknnrt.so、libydhal_*。【确证】〔L0-04 §5.3；E-f95166c8c987〕
- 【确证】CaptureFrame 字符串含 /dev/video%d、GetShareMem、UnlinkShareMem、oid_push_frame、camera_set_first_frame、check_OID、[YD-CAP] ... CaptureFrame run with sensor=%s, mp=%s, sf=%s、Camera video_param [OID]: %dx%d, top=%d, left=%d, width=%d, height=%d、/tmp/sensor.conf、/tmp/.3A_not_init、/userdata/DictPenData/CapData/NotOidData/%02d.yuyv。【确证：字符串】〔L0-04 §5.3〕
- 【推断】其职责是扫描头取流、OID 区域裁剪、向共享缓冲推送帧，并在非 OID/失败时把 YUYV 帧落到 CapData；GetShareMem/UnlinkShareMem 与 oid_push_frame 指向共享内存式帧传递。**帧的像素格式（除 YUYV 失败样本串外）、分辨率、帧率、共享段名、与 miniapp 的同步机制均未取到**。【推断/未知】〔L0-04 §5.3、§6.3〕
- 【确证】上层 headCamera 模块（libjsapi_export_core.so，1,210,280 B）有 8 个成员：startCaptureHeadCamera、stopCaptureHeadCamera、controlCameraPreview、setImageDataBuffer、releaseImageDataBuffer、getOIDWidth、getOIDHeight、OnGCCollect；还有 onDrawHeadCameraFrame/notifyHeadCameraViewStatus 回调串。库内**没有** /dev/video、CaptureFrame、ShareMem、rkaiq、oid_push 字面量，故方法到节点的中间 IPC 为【推断】。【确证：成员/缺失；推断：IPC】〔L0-04 §6.1；L4-01 §3 JSHeadCameraProxy；E-8b9fcd748b7e〕
- 【确证】OpenCV 双栈并存：miniapp 因 LD_LIBRARY_PATH 先取 /oem/YoudaoDictPen/output/libs 的 3.4.3（4 模块 9,690,352 B），CaptureFrame 落 /usr/lib 的 3.4.15（6 模块 5,530,488 B）。这条差异会影响后续图像算子一致性，但本链未验证实际算子结果。【确证：maps/库版本；未知：影响】〔L3-05 §0；numbers l3_05_opencv_343_modules=4、l3_05_opencv_3415_modules=6〕

### 2.4 阶段 2：OCR 模型加载与推理

- 【确证】OCR 调用面在 miniapp 进程：libjsapi_export_core.so 对 libyocr.so 有 NEEDED 无直接导入；libyddal_business_core.so NEEDED libYoudaoStitch.so；libYoudaoStitch.so 未 NEEDED libyocr.so 却导入 12 个 yocr_* 符号；三个库（yocr/YoudaoStitch/rknnrt）在 miniapp maps 同时出现，全局符号解析可行。【确证：NEEDED/导入/maps；推断：动态解析】〔L3-04 §4.1、§5；E-5172d5af18f3、E-336ba9b56381〕
- 【确证】libyocr.so 9,865,008 B，已定义 1,730 / 未定义 332，公开入口 57；关键导出包括 YOCR::init_dictpen_model、YOCR::recognize(cv::Mat const&, bool, float)、decode_greed_skq、decode_greed、decode_formula、decode_handwritten、select_net、setThreadNum，以及 C 包装 yocr_init_dictpen_model/yocr_recognize/yocr_enable_formula/...；NEEDED 含 OpenCV 3.4.3 core/imgproc、librknnrt.so、zlib、stdc++、gomp 等 11 项。【确证】〔L3-04 §4.1，E-c4e8cafc9d15；L6-08 §4〕
- 【确证】rk3562.cfg 共 7 个键、列出 12 个互异 .rknn 文件名：在盘 10 个，另 2 个 ocr_model_standard（标签 label.skq.23500）不在盘；在盘 10 个为 detect、parag-fp16、formula_det、rec-pro×3、rec-flow×3、torn-line；/oem/.../ocr/ 共 22 文件（10 模型 + 12 非模型），151,583,154 B。10 个模型全部含明文 RKNN attrs（编译器 1.5.1b18），.encrypt 并非整文件密文；加密边界仍未知。【确证：文件/cfg/attrs；未知：载入解密】〔L6-05 §1/§4/§5；numbers ocr_models_on_disk=10、ocr_models_referenced_by_cfg=12、ocr_dir_files_total=22；E-915406d1dde9、E-a63f4c2127ca、E-49e47edc7873〕
- 【确证】模型路由与典型 I/O（attrs）：detect [1,3,160,832]→[1,160,832,2]；parag [1,3,160,832]→[1,2730,6]；formula_det [1,3,96,1280]→[1,5,2520]；rec-pro 输入 [1,1,32,320/640/1280]、输出 [1,23377,1,80/160/320]；rec-flow 输入 [1,1,32,320/640/1600]、输出 [1,23247,1,40/80/200]；torn-line [1,1,32,640]→[1,1]。pro 输出类维 23,377 与 label.skq.23377 的 23,376 条 + 隐含 blank(0) 规则吻合；flow 输出类维 23,247 与 cfg 绑定标签不一致（C-001 open）。【确证：shape/绑定；推断：blank；未知：flow 标签来源】〔L6-05 §4–§6；numbers ocr_rec_pro_classes=23377、ocr_rec_flow_classes=23247、ocr_label_entries=23376〕
- 【确证】精度线索：parag/formula_det 的输出量化 dtype 为 float16；其余 rec/detect/torn-line 的 quant_tab 多为 asymmetric_quantized，文件名含 int8；formula_v1.1.6.npz 是 float32 transformer 权重存档（105 npy）。位宽未经 rknn_query 实测，均按【推断】处理。【确证字段/推断位宽】〔L6-05 §4、§9〕
- 【未知】未执行 OCR 推理，无输入图/输出文本；libYoudaoStitch 的两库 md5 与 version.info 不一致（C-003）；cfg 两个缺失模型和 flow 类维冲突是否影响运行，均无动态证据。故本阶段深度停留在 II。【确证：未运行】〔L6-05 §9、§10；conflicts C-001/C-002/C-003〕

### 2.5 阶段 3：文本解码、拼接与后处理

- 【确证】label.skq.23377 实测 23,376 行、222,541 B，序号 1..23376 连续，第 8074 行为空格条目；23,377 是含隐含索引 0（blank）的类别数。【确证行数；推断 blank】〔L6-05 §6.1，E-c3ca5cc3012f〕
- 【确证】libyocr.so 的字符串引用 /rk3562.cfg、/conver.list、ocr_patch.bin、formula_cnn_v1.1.6.bin/.param、formula_decode_table_v1.1.6.txt，并含 Word Start Patches/Word Middle Patches/Patch with start %d, middle %d 与 yocr_ncnn 符号；因此词首/词中切分补丁、公式 LaTeX 命令替换与公式解码属于识别后处理的一部分。【确证：串/符号；推断：处理顺序】〔L6-05 §7、§8；L3-04 §4.1〕
- 【确证】conver.list 123 行（LaTeX→符号，如 \times→×）；formula_decode_table_v1.1.6.txt 8,293 行；formula_cnn_v1.1.6.param 为 23 层 ncnn 网络；stroke_table.txt 12,565 行；cascade_0507.xml 是 OpenCV Haar 级联（30×30、10 stages）。libYoudaoStitch.so 引用了 cascade_0507、stroke_table、stitchImages、ydstitch_load_ocr_big；具体调用函数与用途仍为【推断/未知】。〔L6-05 §6–§7，E-69bd939ba791〕
- 【推断】libYoudaoStitch.so 更可能是“多帧图像拼接/OID 候选/笔画表”编排层，libyocr 负责检测→段落→公式/识别解码；OpenCV 3.4.3 的 matchTemplate/connectedComponents/kmeans 等 64 个 cv 引用与 libyocr 的 22 个 cv 引用支持这一分工，但未反编译控制流。【推断】〔L3-05 §0；L3-04 §4.1〕
- 【确证】上层另有 JSStrUtilsProxy（3 方法：createUuid、guessTextLanguage、trimPunctuation）与 libyddal_base_dict 的 lowerString/OpenCC 相关库；它们可能承担大小写、标点与语言猜测，但是否在扫描链调用、调用顺序为何，未证实。OpenCC 配置文件在快照中未出现，实际启用的转换【未知】。【确证：API/库；未知：调用点】〔L4-01 §3 JSStrUtilsProxy；L3-08 §0/§5〕

### 2.6 阶段 4：查词与本地词典检索

- 【确证】查词主链为 libyddal_business_core.so（YDictQueryConnectionPrivate::{loadDictFile,loadPatchDictFile,lookUp,lookUpWithFuzzyKey}）→ libyddal_base_dict.so（YQueryDictEngine::{open,lookUp,lookUpReturnFuzzyKey,hasWord}）→ YOfflineDictParser::queryDefinition / YFirstDictParser::lookUp；模糊候选走 libfuzzy_search.so 的 fuzzy_search_init/init_use_cache/exec，该库被 miniapp、SoundPlayer、SoundRecord 三进程映射。【确证：调用边/maps】〔L3-08 §5，E-d6c9088f1ae7；L3-04 §4.8〕
- 【确证】/oem/YoudaoDictPen/output/localdict 软链到 /userdisk/uresource/localdict；实测 117 项 / 1,928,240,634 B = 100 个 .dat（65 完整 + 35 patch，1,906,955,549 B）+ 6 个数字命名 + 6 个 .verify + 5 个其他（IrregularWords、patch.bin、patchV2.bin、tts.bin、word-frequency.txt）。L3-08 的“37 个 patch”与全量 35 个 .dat patch 的差异已登记 C-085/C-086。【确证】〔L6-07 §0/§2；numbers l6_07_entries=117、l6_07_dat_full=65、l6_07_dat_patch=35；E-870ab9615217、E-c18a5ad0c637〕
- 【确证】.dat 头同构：u64 4100、u64 0x4000000000000060、u32 51200、100 个互异字典 id（6000–6413）、配置串 index1Size=<n>&configInfo=$configInfo$_<epoch_ms>；样本按固定流 buf[i]^=((i*7)%0x8897)&0xff + zlib 解压，4 个样本 29/29 逻辑块、JSON 记录全部解析成功；libyddal_base_dict 的 decodeXORDefault/decode 反汇编与流式 XOR 对应。【确证：字节/算法；推断：运行函数对应】〔L6-07 §0/§3；E-c9f411493cf4、E-7973b07b759d〕
- 【确证】解析出的 JSON 至少含 details/phonics/guide 三类 schema，字段见 antonyms/meanings/pinyin/synonyms、phonics[].sound、guideVoice/phoneme/text；每条块首有 datVersion。输入词的查词结果排序/多词典命中/拼音候选由 lowerString 与 fuzzy 搜索配合，但未实跑。【确证：样本 schema；未知：排序】〔L6-07 §0/§3〕
- 【推断】libyddal_base_nmt.so 还引用 /oem/.../localdict/patch.bin、patchV2.bin 的 loadNmtPatch 字符串，运行日志（L5-04 记录，另一进程）出现 =nmt=updatePatch=.../localdict/patchV2.bin；这说明 patchV2.bin（2,001,653 B）可能同时服务离线翻译/词典补丁。其内容和应用顺序未解码。【确证：串/日志；未知：内容】〔L6-02 §8.2；L5-04 §7.3；numbers l6_07_other_bytes=6445611〕

### 2.7 阶段 5：机器翻译（离线 NMT/LLM 与在线分支）

- 【确证】“小语种翻译”应用（appid 8001657101235091）暴露 JSTranslatorProxy 32 个导出方法/信号，包括 enableOcr/disableOcr/resetOcr/startOnlineOcr/onlineOCRFinished、submitSentence/offLineSubmitSentence/submitSentenceFinished、getLanguageList/isJaKoOffline、收藏与反馈方法；JS 侧 atom 有 translator/getTranslatorManager，并有 startOnlineOcr → onlineOCRFinished、submitSentence → submitSentenceFinished 等桥接名。【确证：符号/atom；推断：调用关系】〔L5-04 §5.2、§6.2〕
- 【确证】离线翻译调度层为 libyddal_base_nmt.so（153,512 B，28 条 NEEDED，导出 YAsyncLocalTranslator::Instance/clearLocalNmtQueue/localTransThreadFunc/loadNmtPatch 等）；其字符串含 /oem/YoudaoDictPen/output/nmt/、/llmModel/、c2e、e2c、=localAiTrans=init=before/after、=localAiTrans=qwen=run before=newScan=prompt=、<|im_start|>assistant、<|im_end|>；NEEDED 直连 libmini-nmt.so、libqwen2translate.so、libmini-llm.so。miniapp maps 同时含这三库，但只证明加载。【确证：库/串/maps；推断：调度】〔L6-02 §8.2–8.3；L6-01 §5；E-9d1be2bbbd1d、E-ce16adce3924〕
- 【确证】Transformer NMT：/oem/.../nmt/transformer_c2e/ 21 文件 59,980,780 B（含 model.cfg 341 B、model-140000-qsh64.bin 53,283,520 B、en.vocab.bin 76,296 offset、cnen.codec.bin 64,000 offset、truecase.vocab.bin 144 offset、lang_resource 14 文件 3,633,205 B）；transformer_e2c/ 3 文件 59,291,908 B（model.bin 57,735,936 + model.dat 1,555,880）；checklist c2e 20/20、e2c 2/2 MD5 通过。模型为 YBB/YBBENCI 容器，e2c 与 c2e 权重层名/张量精度未展开；libmini-nmt.so 仅 5 NEEDED（z/m/gcc_s/c/ld），无 librknnrt。【确证：文件/头/NEEDED；未知：张量位宽/调用】〔L6-02 §3、§5–§8；numbers l6_02_nmt_dir_files=27、l6_02_nmt_dir_bytes=394350285〕
- 【确证】Qwen2 系 LLM：llmModel/ 3 文件 275,077,597 B：model.cfg 64 B（model-path=model.npz、tokenizer-path=tokenizer.txt、num-threads=8）、model.npz 273,048,446 B（628 个 NPY、24 层、hidden 1024、vocab 108,968、intermediate 2816、168 组 qweight/qzeros/scales、4-bit 分组 128、o_proj 64、int8 embedding、rope_theta 1,000,000）、tokenizer.txt 2,029,087 B（216,730 行 = 4 头 + 108,968 词表 + 107,758 merges）。libqwen2translate.so → libmini-llm.so 使用 MiniLLM::run、GPTModel、AWQFullyConnect、SelfAttLayers::KVCache；两库均无 librknnrt NEEDED，推断为 CPU 推理（未实测）。【确证：文件/张量/NEEDED；推断：CPU】〔L6-01 §1–§5；numbers l6_01_npz_entries=628、l6_01_vocab=108968〕
- 【推断/未知】四类资源的分工：localdict 主要用于词/词典（及 patch），libmini-nmt 负责小语种离线句子翻译，qwen2translate/mini-llm 负责带 prompt 的翻译/生成；但**哪种语言/文本长度/在线状态触发哪条路径、Transformer 与 Qwen2 的优先级、是否级联或回退，均无运行证据**。libmini-nmt.so 同时有 NPU model implementation required 串，但无 librknnrt 依赖，是否走 NPU 未知。【推断/未知】〔L6-01 §5；L6-02 §8；L6-08 §5.4–5.5〕
- 【确证】在线翻译：小语种翻译应用字符串含生产 https://fanyidan.youdao.com/fanyidanapi、测试 https://fanyiegg-test.youdao.com/fanyidanapi、反馈 lunafeedback.youdao.com/feedback/add、路径 /dictPlurilingualsearch、/ocr_coco、/get_word_head；并导入 YEnvironment::usingTestUrl/usingDevUrl。扫题/拍照等场景还有 wss://hardware-wrapper-server... 等。签名可能由 YHttpManager/主程序通用层完成；L7-02 识别出 libyddal_business_core 的 mysticTime MD5 签名器（字段含 deviceSn/keyid/key/sign），但该应用在线请求具体使用哪套签名未确认。【确证：端点/开关/签名器存在；未知：具体通道】〔L5-04 §7.1；L7-01 §3–§8；L7-02 §6；L7-03 §4–§6〕
- 【确证】USE_TEST_URL/USE_TEST_URL_<feature> 通过环境变量存在性切换；快照现场进程未见设置，默认走生产（L7-03）。在线请求的完整字段/签名算法/错误码只做了静态重建，未抓包。【确证：开关；未知：实发请求】〔L7-03 §3–§6〕

### 2.8 阶段 6：结果页与渲染路径

- 【确证】“小语种翻译”有 8 个页面：index、page 壳、BilingualPage、NetworkPage、ResultDetail、PolyPhonePage（DictTypePolyPhone）、KoChDetailPage（韩中）、ChKoDetailPage（中韩）；页面使用 Vue 2 编译产物（render/staticRenderFns、$falcon、$service_proxy），实现模块与 atom 对应关系见 L5-04 §2。结果页 atom 含 resultObject、bilingualObject、sentencepairArray、webTransData、playSentenceSound、playOnlineAudioByMoreTransApp 等。【确证：页面/atom；未知：实际渲染】〔L5-04 §2、§4、§6.2〕
- 【确证】扫描/查词问答应用（appid 8001684209830578）只有 3 页 + 1 个 service：index、question、inputAudio、services/universalscan；JSUniversalScanProxy 15 成员中，JS 可调 9 个（queryScanTypeResult/queryFirstResult/querySubResult/startWebScoket/stopWebScoket/sendQuestion/requestOnlineTTS/clearTTSFiles/feedback），回调 5 个。wrapper → $service_proxy → services/universalscan → 原生模块 universal_scan 的链路为 static 推断。【确证：模块/方法；推断：服务桥】〔L5-16 §2、§5、§6〕
- 【确证】问答页状态 atom 包含 firstQuestionPage/aiLoading/autoPlayAudio/needRestart/ttsUuid/streamMode/errorMessage/quesObj 等；结果返回通过 onFirstQueryResultFinished、onSubQueryResultFinished、onWebSocketResultFinished、onTtsResultFinished 回调 JS。【确证：atom/方法】〔L5-16 §5.2、§4〕
- 【未知】扫描结果是进入“查词结果页”“翻译结果页”还是“问答页”，取决于入口应用与用户选择的扫描类型；没有录屏/页面栈日志。渲染输出、列表滚动、发音按钮点击→TTS 的时序均未实测。【未知】〔L5-04 §13；L5-16 §0；L5-02 §0〕

### 2.9 阶段 7：TTS（离线 libytts 与在线流式回退）

- 【确证】上层播放经 JSSoundPlayerProxy（21 成员）：12 个 JS 方法（play、playBase64、playFile、playMediaSection、playOnlineAudio、playOnlineAudioByMoreTransApp、playStreamTts、playTts、quickStop、setPlayTTSParam、stop、switchTtsAutoPronType）+ 7 个信号（onMediaDurationChange/.../onTtsDataStarted/onTtsError）+ 2 生命周期；libjsapi_export_core.so 直接导入 YDALAPI::YSoundPlayerModule::*。【确证：成员/导入】〔L4-01 §3/§6；L0-06 §4〕
- 【推断】JSSoundPlayerProxy → libyddal_common_soundplayer.so（YDALCOMMONAPI::YSoundPlayerInterface）→ ubus 对象 YSOUNDPLAYER → SoundPlayer 进程；SoundPlayer 日志有 ubus call YSOUNDPLAYER->stop()，但未对播放请求逐步 strace，故完整分派为【推断】。〔L0-06 §5；L3-06 §1〕
- 【确证】SoundPlayer（开机经 runSoundPlayer/guardian_run；PID 343 采样）NEEDED 并导入 libytts.so 六符号：tts_preInit/tts_init/push_text/tts_get_wave/synth_stop/tts_release；libytts.so 8,328,928 B、10 个导出 FUNC；SoundPlayer 同时映射 librknnrt.so、libasound.so.2.0.0、libspeex.so.1.5.1、FFmpeg 4.4.1 系、两个限幅库与 lim 配置；/proc/343/fd 曾见 frontend/latex_rule.txt。仅证明加载，不证明已合成。【确证：符号/maps/fd】〔L3-04 §4.2，E-1290f578173d、E-d2fd87328755；L6-04 §7；L3-06 §1〕
- 【确证】TTS 数据目录 /oem/YoudaoDictPen/output/tts/ 共 101 文件 / 424,073,714 B：30 个 .rknn（6 音色 ×{encoder×3, decoder×1, vocoder×1}，191,336,261 B）+ 69 个 frontend 文件（232,728,471 B）+ conf.json 8,647 B + ko_youxiaoshan/file 335 B；30/30 RKNN 明文 attrs，23 个由 1.5.1b18、7 个由 1.4.3b3 编译。【确证】〔L6-04 §2–§4；numbers l6_04_tts_files_total=101、l6_04_tts_bytes_total=424073714、l6_04_tts_voices=6；E-a2b2ea43da88〕
- 【确证】30 个模型的 attrs 显示 encoder 输入 phoneme[1,L] int64 + text_mask[1,L] bool（仅 en_youxiaoke 另有 spkid[1,L]）→ encoder_output[1,L,256] + duration[1,L]；decoder extended_encoder_output[1,256,256] + mel_mask[1,512] → melspec[1,40960]；vocoder [1,80,1,140] → [1,1,1,53760]；conf 取 6 音色×5 路径；前端有 13 个 OpenFST、MeCab/Darts 词典、6 个量化 NPZ（230 npy）。文件名含 24k，推断 vocoder 输出约 24 kHz，53760 样本约 2.24 s（推断，未实测）。【确证：shape/文件；推断：采样率/时长】〔L6-04 §4–§5；numbers l6_04_tts_npz_arrays=230、l6_04_tts_hop_size=384、l6_04_tts_rknn_compilers〕
- 【确证】libytts.so 读取 localdict/tts.bin；设备只读探针该文件 127 B，逐字节 XOR 0x41 后可解出 zh 两音色相关的音素串（zh\0youxiaopi... / zh\0youxiaoqin...）；frontend/patch.txt.bin（968 B）同为 XOR 0x41，推断为读音修正表。两者提示 TTS 前端可能带音色级读音覆盖，但读取函数与触发条件未知。【确证：字节/哈希；未知：调用】〔L6-04 §6；L6-07 §0；E-3ba5267fbc4b、E-85a6b6e6b717〕
- 【推断】输出 PCM（tts_get_wave(short*, int, float)）进入 SoundPlayer 音频输出链：libydhal_devices（hal-audio，唯一直接调 ALSA 的厂商库）→ 定制 libasound 1.2.4；asound.conf 播放链为 default→speaker→plug→hook_speaker_ctrl(Playback Path=HP)→soft_resample_spk(48 kHz, speexrate)→rockaa→spk_softvol→hw:0,0；rk817 codec 输出到喇叭/耳机。运行态混音器曾被采到 Playback Path=OFF、Master Playback Volume=30,30，不代表合成成功。【确证：库/配置/控件；推断：TTS→PCM 路由】〔L0-06 §5–§6；L3-06 §1；numbers l0_06_mixer_controls=49〕
- 【确证】在线流式 TTS 是独立实现：JSStreamTTSProxy（模块 streamTTS，7 成员：playTts/requestTts/stop + onPlayStatusChanged/onRequestTtsResult + 生命周期）→ YDALAPI::YTTSPLAYER::YStreamTTSModule::*（libyddal_business.so）；端点 prod wss://openapi.youdao.com/stream_tts/stream_tts、inner/test wss://speech-stream-tts.inner.youdao.com/stream_tts。握手用 YZhiyunSign::signOpenApiParams（appKey/salt/curtime/signType=v3/sign(sha256)），上行字段 requestId/messageId/sessionId/extraInfo/voice/STREAM_TTS 与 {"text":"%s"}，下行 result.code/msg/requestId/sessionId/taskId/finish/hasError/errorCode/text，事件含 request_tts_start/progress/end/error/interrupted、play_*。【确证：串/反汇编映射；未知：实发】〔L4-02 §4.9/§5.3；L7-04 §5.1；E-9e260a82e4c9、E-f5d7db5658bd〕
- 【确证】另两条在线 TTS：① 拍照朗读走 libbusiness_photograph_reading.so 的 YTTSCreaterModule/YYouDaoStreamTTS → wss://hardware-wrapper-server.youdao.com/ws/tts（参数 ttsSource/voiceName/voiceEncoding，ttsAudioFrame JSON + 二进制音频；30 s 超时）；② 查词问答 requestOnlineTTS → YUniversalScanManager::getOnlineTTS → YTTSManager → dictpen-server(.youdao.com)/zhiyun/tts，落盘 ttsAudios/、dayi_tts_audio.mp3。libytts.so 还带 https://openapi.youdao.com/ttsapi 串、conf online=1，但未证明何时启用。【确证：端点/字段；未知：切换】〔L7-04 §5.2–§5.3；L6-04 §7；L5-16 §5.3；L5-24 §5.2/§7〕
- 【未知】离线 libytts 与在线 streamTTS、/zhiyun/tts、/ws/tts 的选择条件、重试、失败回退和音色映射均无运行证据；onTtsError 是否触发回退未验证。【未知】〔L6-04 §7；L7-04 §5；L5-16 §6〕

### 2.10 阶段 8：在线 ASR（语音输入旁路）

- 【确证】录音/ASR 走独立 SoundRecord 进程（采样 PID 780/798，两轮；14 线程；guardian_run 启动），映射 libyasr2.so，不映射 librknnrt；libyasr2.so 17,578,016 B，公开 ydasroffline:: API 18 个（InitASR/InitASREngine/LoadConf/ASRStart/ASREnd/AcceptWaveform/WaitASREnd/SetUseYDOnlineASR 等），SoundRecord 直接导入 12 个。【确证】〔L6-03 §0；L3-04 §4.3；L6-08 §5.2〕
- 【确证】离线 ASR 数据 /oem/.../asr/ 7 文件 / 75,516,315 B：model-weight.npz 47,084,051 B（293 张量，encoder 12 层 + decoder 2 层 + CTC，f32/i8/i16 混合）、4gram.bin 23,562,001 B（KenLM v5，order=4，11558 个词 hash 段）、cnn.onnx 2,371,161 B、cnnblock/model.model 2,370,568 B、model.param 401 B、words.txt 125,831 B（11,639 token，sos/eos=11638）、conf.json 2,302 B（38 options，sample_rate=16000，num_bins=80，beam=4，ctc_weight=0.5）。运行日志记 InitASR time_use=1425、kPrefixBeamSearch 与 4gram.bin 加载成功。【确证：文件/日志】〔L6-03 §4–§8；E-099bd1fad1ff〕
- 【确证】在线 ASR 由 SetUseYDOnlineASR 与 speechasr.json 驱动，端点 12 条（openapi stream_shortasropenapi/stream_speech_trans/stream_asropenapi/stream_lipo，chat WS，hardware-wrapper /ws/asr、/ws/speech 等）；参数含 appKey/salt/curtime/sign/signType、rate=16000。凭据值不公开。【确证：端点/字段；未知：实际通道】〔L7-04 §5.5；L6-03 §0；numbers l7_04_asr_wss_endpoints=12〕
- 【推断】语音输入页（inputAudio）经 record-service（falcon://8001670668055425/record-service）录音 → SoundRecord 离线/在线 ASR → 文本返回问答或翻译；该路径不是扫描主链的必经段，且无端到端抓包。【推断】〔L5-16 §6.2；L6-08 §5.2；L7-04 §5.5〕

## 3. 关键交接与失败分支

| # | 交接/失败点 | 现状与分支 | 证据 | 置信 |
|---:|---|---|---|---|
| 1 | 按键→扫描启动 | onHeadButtonPress、startScan 等方法/信号存在；没有 JS 调用顺序与 ubus 分发日志；[Keys] 注释说明不走 input-event-daemon | L0-07 §7；L4-01 §3 | 确证节点；推断链路 |
| 2 | 按键→sensor 电源/开流 | 3 路 regulator、pwdn-gpios、probe 期 __sc2356_power_on 与 QUICK_STREAM_ONLY 已证；按键是否控制这些状态未知 | L0-04 §5.2/§6 | 确证电源路径存在；因果未知 |
| 3 | OID 未就绪/取帧失败 | 串 /tmp/.3A_not_init、/tmp/sensor.conf、CapData NotOidData/%02d.yuyv；上层如何提示未知；CapData/FailedOcr 历史文件存在但内容是用户/运行数据，不展开 | L0-04 §5.3；X-01 | 确证路径；分支未知 |
| 4 | 图像→OCR 无文本/失败 | JS 信号有 onShowNoResultText、onShowOcrImgResult、onOcrStop、onScanErrorChanged；拍照朗读 UI 有「未识别到任何中文、英文内容」「识别中…」；扫描问答/翻译的实际提示未统一验证 | L4-01 §3；L5-24 §2；L5-29 §9.1 | 确证信号/文案；未运行 |
| 5 | OCR 模型缺失/类维不一致 | rk3562.cfg 2 个 standard 模型与 label.skq.23500 不在盘；rec-flow 输出 23,247 与绑定 23,376 行标签不一致；是否回退到 pro/报错未知（C-001/C-002） | L6-05 §5–§6；conflicts C-001/C-002 | 确证差异；运行影响未知 |
| 6 | 词典未命中/模糊检索 | YQueryDictEngine::lookUpReturnFuzzyKey、libfuzzy_search 存在；querySuggest* 为联想路径；查词问答反馈 feedback 存在；未命中后是否走网络未知 | L3-08 §5；L5-16 §5.2 | 确证符号；未知策略 |
| 7 | 离线翻译不适用/无网络 | 小语种翻译页面有「请联网后再试」「此功能需要联网使用」等文案；isJaKoOffline 提示日/韩离线；其余语种是否强制在线未验证 | L5-04 §2/§6.2；L7-03 | 推断为主 |
| 8 | 在线请求失败（签名/网络） | usingTestUrl/usingDevUrl 切测试域；小语种翻译含 onlineOCRFinished、反馈回调；扫描问答 feedback；无 HTTP/WSS 抓包，错误码与重试未定；scanner /ws/scanner 端点存在 C-100 证据冲突 | L7-03 §4；L7-04 §4.3；conflicts C-100 | 未知 |
| 9 | TTS 合成失败/超时 | onTtsError 信号存在；在线 wrapper 有 TTS request timeout after 30 seconds、WebSocket connection timeout、Invalid ttsAudioFrame；/zhiyun/tts 有 ttsBase64/tts_file_path/ttsAudios 分支；是否回退离线未知 | L4-01 §3；L7-04 §5.1–5.3 | 确证串；回退未知 |
| 10 | 守护进程崩溃/异常 | guardian_run 14 实例，fork→exec→wait，退避仅 sleep(1) 后重启，无上限；miniapp 崩溃计数 >5 且槽位非 _r 时会 clear/reboot（L2-04）；与单次扫描失败的关系未验证 | L2-04；numbers l2_04_guardian_run_instances=14 | 确证进程模型；业务影响未知 |
| 11 | 在线 ASR 断线 | A2/A3 有 onError → reconnectTimer；A1 有 audio.end；其余通道错误分支见 L7-04 §5.5；无抓包 | L7-04 §5.5 | 确证串；未运行 |
| 12 | 设备重启后的数据/日志 | 根 / erofs 只读、/userdata p11 与 /userdisk p12 可写；localdict 在 /userdisk，TTS patch 与日志在 /userdata，故两者分属不同持久化面；具体更新触发未追踪 | L1-04；L6-07 §0 | 确证挂载；更新机制未知 |

**安全与脱敏口径**【确证】：本章只描述结构、符号与端点，不复制任何凭据值、完整 SN、密钥或本机/构建路径；在线通道出现的 appKey/appSecret、speechasr.json、speechasr/speechasr.json 等只记字段名与配置位置。speechasr.json 等凭据文件按 L6-08 已脱敏，本章不引用值。【确证：L6-08/L7-02/L7-04】

## 4. 数字口径、冲突与 Proposal

- **已对齐 numbers.json 的核心数字**（本章引用值均与当前源一致）：ocr_models_on_disk=10、ocr_models_referenced_by_cfg=12、ocr_dir_files_total=22、ocr_label_entries=23376、ocr_label_space_index=8074、ocr_rec_pro_classes=23377、ocr_rec_flow_classes=23247、l6_04_tts_files_total=101、l6_04_tts_bytes_total=424073714、l6_04_tts_voices=6、l6_07_entries=117、l6_07_total_bytes=1928240634、l6_02_nmt_dir_files=27、l6_02_nmt_dir_bytes=394350285、l6_01_npz_entries=628、l6_01_vocab=108968、video_nodes_total=36、camera_head_video_nodes=18、l3_04_engine_libs=8、l3_04_engine_libs_bytes=57250288。【确证：numbers.json】
- **冲突台账已登记、本章不裁定**：C-001（rec-flow 23247 vs label 23376/23377）、C-002（ocr_model_standard×2 与 label.skq.23500 不在盘）、C-003（version.info 的 libyocr/libYoudaoStitch md5 漂移）、C-085/C-086（L3-08 37 patch/117 项分类 vs L6-07 全量 35 patch/五类清单）、C-100（扫描问答 /ws/scanner 在公开证据中 0 命中，L7-04 仅见 /ws/chat 线索）。【确证：conflicts.md；均 open】
- **Proposal（未修改 numbers.json / coverage.json / glossary.md / conflicts.md / SPEC.md）**：
  - Proposal: numbers.json 可补记 l0_07_head_key_code=134、l0_07_power_key_code=116、l0_07_home_key_code=102（当前只有按键角色数，没有 code 键；数值来自 L0-07 §7.3 与位图）。
  - Proposal: numbers.json 可新增 ocr_model_io_specs 摘要键（detect/parag/formula_det/pro×3/flow×3/torn-line 的输入输出 shape；来源 L6-05 §4），避免章节/卡片各自抄写 10 行 shape。
  - Proposal: numbers.json 可新增 l6_04_tts_rknn_bytes=191336261、l6_04_tts_frontend_bytes=232728471（当前 l6_04_tts_bytes_total 已合入，但分项未单列；来源 L6-04 §2）。
  - Proposal: conflicts.md 的 C-100 若最终裁定 /ws/scanner 为过期卡文，应同步修订 L7-04 §4.3 与本章（本章已按 open 处理，不把该端点作为既定事实）。

## 5. 未解问题（≥6 条）

| ID | 未解问题 | 为何重要 / 需要的证据 |
|---|---|---|
| U1 | 头部键 KEY_OPEN 是否改变 SC2356 电源、复位或 QUICK_STREAM 状态？ | 决定“按键扫描”是否真正低功耗唤醒；需按键按下/松开时序的 dmesg、GPIO、V4L2 事件与 CaptureFrame 日志 |
| U2 | CaptureFrame 的共享内存段名、帧格式/分辨率/帧率，以及到 JSHeadCameraProxy 的完整 IPC 是什么？ | 决定能否在无侵入条件下重建取帧链路；需 /proc/483/fd、maps、strings 全量、共享内存名或受控 scan 日志 |
| U3 | libjsapi_export/libfalcon 如何把 headCamera 帧缓冲交给 libyocr？ | JSHeadCameraProxy 8 方法与 miniapp OCR 之间缺中间段；需动态调用链（strace/日志/断点） |
| U4 | OCR 的 10 个模型中 pro/flow/standard 实际如何选择、是否热切换、失败如何回退？ | 直接决定识别精度与失败分支；需 yocr 日志、模型加载顺序与 cfg 选择逻辑反汇编 |
| U5 | rec-flow 输出 23,247 类对应哪套标签？为何 cfg 绑定 23,376 行 label.skq.23377？ | C-001；需运行时模型输出或标签读取代码路径 |
| U6 | rk3562.cfg 缺失的 2 个 standard 模型是否已废弃？C-002/C-003 是否影响现网 OCR？ | 需版本清单/打包日志与一次实际 OCR 加载日志 |
| U7 | 文本后处理的实际顺序：解码→拼接→标点/大小写/语言判断→查词/翻译，还是先语言判断再选 OCR 模型？ | 需在 miniapp 侧取得调用日志或对 libYoudaoStitch/libyocr 做符号级动态追踪 |
| U8 | 离线翻译的决策树：localdict、Transformer c2e/e2c、Qwen2 LLM 各自适用哪些语言和文本长度？两套 NMT/LLM 是级联、并列还是回退？ | 需 YAsyncLocalTranslator 日志（localAiTrans/qwen/run）与受控输入-输出 |
| U9 | 在线翻译/反馈/OCR 实际由哪套签名器签名？请求字段与错误码是什么？ | 需抓包或脱敏协议样本；L7-02 只证明 mysticTime MD5 与 httpBridge 字段存在，未绑定到 fanyidan |
| U10 | 离线/在线 TTS 的切换条件、6 音色如何选择、tts.bin/patch.txt.bin 何时生效？ | 需一次播放日志、conf.json 读取顺序与声学模型输出样本 |
| U11 | /zhiyun/tts、stream_tts、/ws/tts 三条在线 TTS 路径分别服务哪些 app，是否存在自动回退？ | 需 SDK/JS 调用日志与失败注入实验（离线模型缺失或断网） |
| U12 | 离线 ASR 与在线 ASR 的选择条件、语音输入结果如何路由回问答/翻译？ | 需 speechasr.json 配置读取日志、SetUseYDOnlineASR 调用点、一次端到端语音输入样本 |
| U13 | 扫描问答 WS 的真实端点与握手签名是什么？/ws/scanner 是否是过期卡文（C-100）？ | 需实际连接日志/抓包或厂商端确认 |
| U14 | 结果页的完整路由：扫描后何时进查词、翻译、问答或拍照朗读？ | 需页面栈/导航日志；静态卡只能证明各 app 自身页面存在 |

## 6. 引用桶与证据索引

| 桶 | 本章使用内容 | 可回指证据（示例） |
|---|---|---|
| L0-04 摄像头A·扫描头 | SC2356、dphy/csi/rkcif/rkisp、36 video、CaptureFrame fd/串、JSHeadCameraProxy | E-82aa6fe7b835、E-f95166c8c987 |
| L0-06 音频 | RK817、ALSA 链、SoundPlayer/SoundRecord、JSSoundPlayerProxy | E-4342f92a58a4、E-1c3f7a9fa362、E-c92f1e776c4a |
| L0-07 传感器与按键 | KEY_OPEN、hal_key_config、libydhal_devices | 见卡 §7/§8（无本章直引 E） |
| L1-02 cmdline与模块 / L1-04 文件系统 | 内核 5.10.160、system_a 只读、userdata/userdisk 可写 | 见对应卡与 E 索引 |
| L2-03 run*服务 / L2-04 常驻进程 | guardian_run 14 实例、SoundPlayer/SoundRecord/CaptureFrame 启动 | 见对应卡；numbers l2_04_guardian_run_instances=14 |
| L3-04 引擎库 | 8 引擎、导出符号、NEEDED、miniapp/SoundPlayer/SoundRecord maps | E-5172d5af18f3、E-b4ba9c1d5fa0、E-336ba9b56381 |
| L3-05 图像库 | OpenCV 3.4.3/3.4.15 双栈、libyocr/libYoudaoStitch 的 cv 引用 | 见卡 §0 |
| L3-06 音频前端 | libasound 1.2.4、Speex/FFmpeg、lim、运行时 maps | E-c92f1e776c4a |
| L3-08 检索文本 | libyddal_base_dict、两套 parser、fuzzy_search、XOR/zlib | E-d6c9088f1ae7、E-e5eaf74168e9 |
| L4-01 JSAPI_core | JSGlobalProxy、JSButtonEvent、JSHeadCamera、JSSoundPlayer | E-b258c1f7a568、E-8b9fcd748b7e |
| L4-02 JSAPI_secondary | JSStreamTTS、JSCamera、JCVPlayer、YDAL 调用边 | E-eca3a0aa0068、E-b711cfa5905f、E-79497c4732a5 |
| L5-01 网易云音乐 | 对照：音乐播放走 MediaPlayerService/provider，不是 TTS 链 | 见卡 §6–§7 |
| L5-02 播放器 | soundPlayerManager、playTts/playMediaSection、SSML 串 | 见卡 §6–§9 |
| L5-04 小语种翻译 | 8 页面、JSTranslatorProxy 32 成员、离线日韩/在线 fanyidan | 见卡 §2/§6/§7；E-4fd28037a58a（端点） |
| L5-16 查词问答 | JSUniversalScanProxy 15 成员、question/inputAudio、requestOnlineTTS、/zhiyun/tts | 见卡 §5/§6/§10 |
| L5-24 拍照朗读 | libyocr/libYoudaoStitch 引用、wss /ws/tts、拍照朗读 TTS wrapper | 见卡 §5–§7 |
| L5-29 英语写作 | 扫描/多行 UI 文案（「识别中，请稍候...」）辅助对照 | 见卡 §9.1 |
| X-01 用户数据与持久化 | CapData / FailedOcr 是运行期数据面，不纳入扫描链逻辑 | 见卡 §0/相关小节 |
| L6-01 NMT-LLM | llmModel 三件套、628 张量、4-bit AWQ、MiniLLM 调用链 | E-9d1be2bbbd1d、E-6a2f8d3bb979、E-281bdcae94cb |
| L6-02 Transformer-NMT | c2e/e2c 文件与头部、YBB 容器、mini-nmt/base_nmt 链 | E-ce16adce3924、E-c918ebbb2a9d、E-2c597b82218f |
| L6-03 ASR | 7 文件、wenet/KenLM、InitASR 日志、在线 ASR | E-099bd1fad1ff、E-5cb57f3c745b |
| L6-04 TTS | 101 文件、30 RKNN、frontend、tts.bin、libytts 链 | E-a2b2ea43da88、E-874b8d939861、E-3ba5267fbc4b |
| L6-05 OCR | 22 文件、10 模型、cfg、标签/表、调用链 | E-915406d1dde9、E-49e47edc7873、E-a63f4c2127ca、E-cfe95303f841 |
| L6-07 localdict | 117 项、.dat 头、XOR+zlib、4 样本、patch/tts.bin | E-870ab9615217、E-c9f411493cf4、E-7973b07b759d |
| L6-08 configs与推理调用链 | 配置→库矩阵、OCR/ASR/TTS/NMT/localdict 端到端静态链、进程/线程 | E-10f90105bd55、E-de70cfbfba31、E-946f98f79e91 |
| L7-01 域名与端点 | fanyidan/openapi/dictpen/hardware-wrapper 端点；117 URL/70 主机 | E-e888e3dbb82c |
| L7-02 四套签名栈 | httpBridge 字段、xmly OAuth、mysticTime MD5（只描述，不含密钥） | 见卡 §2–§6 |
| L7-03 生产测试开关 | USE_TEST_URL/USE_DEV_URL 存在性切换、测试 URL 差集 | 见卡 §3–§6 |
| L7-04 协议细节 | 流式 TTS、wrapper /ws/tts、/zhiyun/tts、ASR 端点/字段/错误 | E-9e260a82e4c9、E-c9ae13db9d2d、E-f5d7db5658bd |

> 可解析性说明：本章 E-ID 均来自已收桶的公开脱敏 manifest（evidence/<bucket>/manifest.json）；未新建 evidence 目录，也未把 Tier 0 原始二进制/凭据写入文档。对未给出 E-ID 的桶，回指对应 docs/<bucket>-*.md 的章节与 manifest 别名即可。冲突项保持 open，待整合编辑裁定。
