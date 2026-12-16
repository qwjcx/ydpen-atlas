---
id: L3-03
layer: L3
title: libyddal 平台层 · YDAL/YADAPTER/YDALCOMMON 与 ydhal
rubric: B
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 库/API · 16 个 libyddal_*.so + 5 个 libydhal_*.so 的 ELF 元数据、导出面、依赖图、ubus 关系与 HAL C ABI（静态解剖，深度 II）
owner: w3
reviewer: ""
evidence: evidence/L3-03/manifest.json
unknowns:
  - "深度为 II：仅静态解析，未在设备上运行或调用任何 API，未做 strace/ubus dump"
  - "库级符号边不等于类级调用图：business_core 导入 11 个 YBrightnessAdapter 成员是库级事实，类间调用方向为命名/跨卡推断"
  - "libydubus_sender.so 的未定义符号中无 ubus_*（NEEDED 含 libubus.so），其调用 ubus 的实际路径未从反汇编还原"
  - "ubus 对象注册表未抓取；YSOUNDPLAYER 只见于 L0-06 的 SoundPlayer 日志格式串，21 个库的字节串中未检出该对象名"
  - "common_soundplayer/soundrecord 的共享内存结构（MsgType 布局、shm 键名、信号量名）未从反汇编还原"
  - "版本差异未做：仅有 SNAP-2026-12-15 单一快照；21 库内未检出形如 version x.y.z 的版本串"
  - "反向依赖仅覆盖 DT_NEEDED；dlopen/dlsym 加载与 32 位/非 ELF 文件未覆盖"
  - "轻量 Itanium demangle 只恢复命名空间/类前缀，模板实参与 {S} 替换名未完全展开"
updated_at: 2026-12-15
---

# L3-03 · libyddal 平台层（rubric B 库/API）

> 对象：快照内 16 个 `libyddal_*.so`（`oem/YoudaoDictPen/output/libs/`）+ 5 个 `libydhal_*.so`（`usr/lib/`），共 21 个文件、8,102,088 字节。21/21 的 sha256 与 `inventory.json` 及服务器 `rootfs_x` 取回文件一致。【确证】（E-fabfcf50227e、E-6a9e02816174）
> 深度：**II（静态解剖）**。仅离线 ELF/字符串解析与全 rootfs 的 DT_NEEDED 只读扫描；未在笔上运行、未调用 API、未动态抓 ubus。按 SPEC §2.1 取 II。【确证】（E-decd43672648）

## 0. 一页结论

- 这是三层结构：**YDALBASEAPI（基础）→ YADAPTERAPI（适配）→ YDALAPI（业务模块）**；`YDALCOMMONAPI` 是跨进程能力接口（声音/录音/视频/资源），底部由 5 个 `libydhal_*` 提供 C ABI 的 HAL 实现。【确证】（E-32fa81a0e588、E-2cc98d99374d、E-e46a531ebbd7）
- 16 个 libyddal 的定义导出 **17,685** 符号、未定义导入 **3,589** 符号；DT_NEEDED 共 **468** 条，其中 **128** 条落在 21 库内部；跨库符号解析边 **68 对 / 677 个引用**。【确证】（E-fabfcf50227e、E-66452dea88bc、E-e46a531ebbd7）
- 顶层聚合：`libyddal_business.so`（2,026,552 B，4,874 导出）DT_NEEDED 直接列全其余 **20** 个 yddal/ydhal 库；`libyddal_business_core.so`（1,716,232 B，3,772 导出）直接列 16 个。【确证】（E-fabfcf50227e）
- 真实依赖（符号解析）比 DT_NEEDED 稀疏：`business_core → adapter_core` 120 个引用、`→ base_core` 86、`→ soundrecord` 49、`→ soundplayer` 15；`adapter_core → ydhal_devices` 19、`→ ydhal_ota` 2；`business → business_core` 41、`→ adapter` 7、`→ adapter_core` 10。【确证】（E-e46a531ebbd7、E-c3bca8d1e738）
- 反向依赖：全 rootfs 4,035 个普通文件、1,063 个 ELF64 中有 **61** 个直接 NEEDED yddal/ydhal（16 个 yddal 库 + `libydhal_devices.so` + **44 个外部消费者**：usr/bin 33、usr/lib 5、etc/miniapp 2、oem/secondary jsapi 1、oem 输出二进制 3）。【确证】（E-c7fa50b92d44）
- ubus 走两层垫片：`libyddal_base_ipc.so` 的 `YDALBASEAPI::YUbusSender/YUbusCenter` 只导入 `ydubus_sender_*`/`ydubus_center_*` 4 个 C 符号，转由 `libydubus_sender.so`/`libydubus_center.so`（NEEDED `libubus.so`）落到 libubus；21 库中无一直连 `ubus_*` 符号。【确证】（E-8092422b0e8f、E-52da2aff3eb1）
- HAL C ABI：`libydhal_devices.so` 导出 165 个 C 符号（`yd_hal_*_module_new/destroy`、`yd_hal_get_battery_info`、`ccamera_*`、lte/bt/wifi/audio 等），`libydhal_base` 23、`libydhal_comm` 28、`libydhal_logging` 3、`libydhal_ota` 19。【确证】（E-32fa81a0e588）

## 1. 快照、命中与口径

| 项 | 值 | 置信 |
|---|---|---|
| 快照 | SNAP-2026-12-15（system_a 解包树 `rootfs_x` + `inventory.json`） | 【确证】 |
| 库数量 | 21 = 16 libyddal + 5 libydhal；字节合计 8,102,088 | 【确证】 |
| 格式 | 21/21：ELF64、小端、`e_type=ET_DYN(3)`、`e_machine=183(AArch64)` | 【确证】 |
| SONAME | 21/21 等于文件名，无版本后缀 | 【确证】 |
| RPATH/RUNPATH | 21/21 均无 | 【确证】 |
| DT_FLAGS_1 | 21/21 = 0x1（NOW） | 【确证】 |
| 编译器标记 | 16 个 yddal 均含 `GCC 11.3.0`；`libyddal_base_core` 另含 `GCC 9.3.0`（Buildroot 2018.02-rc3）；5 个 ydhal 无 GCC 串 | 【确证】（E-0be0ff962f3b） |
| 计数口径 | 导出 = `.dynsym` 中已定义且有名（FUNC+OBJECT+其他，含 WEAK）；导入 = 未定义且有名（含 WEAK） | 【确证】（E-d703e3079872） |
| 复现 | 取回 21 库 → `evidence/L3-03/` 各脚本（见 README 与 §11） | 【确证】（E-decd43672648） |

## 2. 清点：21 个库全表

「被 NEEDED」= 全 rootfs 中 DT_NEEDED 直接列名该库的其他 ELF 数（不含自身；E-c7fa50b92d44 统计）。全部 SHA-256 与 SONAME 见 E-fabfcf50227e / E-6a9e02816174。【确证】

| 库 | 字节 | sha256[:12] | 导出 | 导入 | NEEDED 总数 | 其中 21 库内 | 被 NEEDED |
|---|---|---|---|---|---|---|---|
| libyddal_adapter.so | 247,824 | 7e69b35c81ca | 528 | 195 | 40 | 11 | 5 |
| libyddal_adapter_core.so | 464,832 | 5de9e0bb67ba | 1092 | 190 | 26 | 8 | 10 |
| libyddal_base.so | 968,704 | 295335c048e4 | 2122 | 385 | 26 | 7 | 6 |
| libyddal_base_controls.so | 14,064 | 104eae645736 | 2 | 12 | 6 | 1 | 18 |
| libyddal_base_core.so | 1,126,672 | 9bb76133b57c | 2717 | 458 | 23 | 5 | 17 |
| libyddal_base_dict.so | 71,576 | bd9f4c8d8e5f | 102 | 90 | 25 | 6 | 4 |
| libyddal_base_ipc.so | 422,384 | fa66966d965f | 911 | 233 | 13 | 2 | 18 |
| libyddal_base_log.so | 30,616 | 6a8233bd1021 | 45 | 64 | 6 | 1 | 24 |
| libyddal_base_nmt.so | 153,512 | 9bbc147ccc7f | 342 | 130 | 28 | 7 | 4 |
| libyddal_business.so | 2,026,552 | ea4f9da4ece7 | 4874 | 470 | 65 | 20 | 2 |
| libyddal_business_core.so | 1,716,232 | c49e2c065bb5 | 3772 | 612 | 47 | 16 | 3 |
| libyddal_common_resourcemanager.so | 161,688 | 7c4cc15cf244 | 294 | 91 | 24 | 6 | 5 |
| libyddal_common_soundplayer.so | 83,864 | 823b0be54be1 | 114 | 77 | 29 | 10 | 4 |
| libyddal_common_soundrecord.so | 108,456 | 862e9f5dc0be | 222 | 85 | 29 | 10 | 4 |
| libyddal_common_videoplayer.so | 26,520 | fd2383d18235 | 39 | 37 | 29 | 10 | 4 |
| libyddal_db.so | 145,304 | 5ac71f754c96 | 271 | 94 | 25 | 6 | 7 |
| libydhal_base.so | 33,288 | d7c83e4c2f4a | 23 | 59 | 2 | 0 | 38 |
| libydhal_comm.so | 18,048 | 6a28f7f717fc | 28 | 34 | 2 | 0 | 19 |
| libydhal_devices.so | 266,192 | 4e7474b42742 | 165 | 244 | 16 | 2 | 42 |
| libydhal_logging.so | 5,760 | ef4033c9b05d | 3 | 13 | 3 | 0 | 31 |
| libydhal_ota.so | 10,000 | e930168ec70f | 19 | 16 | 4 | 0 | 14 |

补充事实：【确证】

- `libyddal_business.so` 的 65 条 DT_NEEDED 中，21 库内 20 条（其余 45 条为 FFmpeg/cpr/curl/ssl/quickjs/falcon 等第三方或上层库）。【确证】
- 4 个叶层 ydhal 库（base/comm/logging/ota）的内部 NEEDED 为 0；`libydhal_devices.so` 仅列 `libydhal_comm.so`、`libydhal_base.so`。另有 `libydhal_devices → libydubus_sender.so`、`libydhal_ota → libydubus_sender.so`、`libydubus_sender → libydhal_base.so`（E-52da2aff3eb1）。【确证】
- DT_NEEDED 含链接行带出的冗余依赖（如 `libyddal_base_controls.so` 仅 2 个导出却被 18 个文件 NEEDED）；不能用它直接断言调用关系。【确证/推断】

## 3. 分层架构（由符号面重建）

```
L5 调用者   libjsapi_export(_core) │ SoundPlayer │ SoundRecord │ ResourceManager │ libfalcon/miniapp │ hal-* CLI
             │                      │ (ubus 服务端/媒体)                 │
L4 业务模块  YDALAPI::*  libyddal_business.so (31 个二级名) + libyddal_business_core.so (50 个)
             │ 业务：YTTS/YCcCamera/YOta/YAudio/YScreenCast/YBattery/YAppUpdater…
             │ 核心：YSettingManager/YOCRManager/YRecordCenter/YGlobalLookupWord/YCapture/YSoundPlayer/YBrightness…
L3 跨进程接口 YDALCOMMONAPI::*  common_soundplayer / soundrecord / videoplayer / resourcemanager
             │ (共享内存 + 信号量 + ubus，见 §6)
L2 适配层    YADAPTERAPI::*  adapter_core (11 个适配类) + adapter (6 个媒体/会话适配类)
             │ adapter_core: YBrightness/YBluetooth/YWifi/YGsensor/YVolume/YHeadSet/YButtonEvent/YOta/YSystemInfo/YDevice/YOcr
             │ adapter: YAudioOutput/YRecordAdapter/YFollowAdapter/YFollowWebsocket/YPin/YBattery/YFfmpeg
L1 基础层    YDALBASEAPI::*  base_core(工具/HTTP/Timer/ThreadPool/LogSpy) · base(WebSocket/编解码/YApplication)
             │               base_ipc(Shm/Ubus) · base_log(日志) · base_controls(特性开关) · base_dict(词典) · db(SQLite) · base_nmt(离线翻译)
L0 HAL       libydhal_devices / ydhal_base / ydhal_comm / ydhal_logging / ydhal_ota （C ABI yd_hal_* / ydubus_sender_*）
             │ libydhal_devices → libydubus_sender、libasound、libcam_media、librga …
             内核/驱动（sysfs、/dev/input、/dev/video*、ALSA、sys_config 等，详见 L0 卡）
```

- 上述分层与域划分来自导出命名空间与符号引用（E-2cc98d99374d、E-e46a531ebbd7）；把某一层叫「L0/L1…」是本卡为叙述所加，不是厂商命名。【推断】
- 命名空间四个正统前缀：`YDALAPI::`（业务）、`YADAPTERAPI::`（适配）、`YDALCOMMONAPI::`（跨进程接口）、`YDALBASEAPI::`（基础）。【确证】（E-93ebe9601651）
- HAL 层全部用 C ABI（无 C++ 命名空间）：`yd_hal_*`、`ota_*`、`ydubus_sender_*`、`hal_logger_*`、`ringbuff_*` 等。【确证】（E-32fa81a0e588）

### 3.1 各库角色（证据：NEEDED + 导出命名空间 + 字符串）

| 库 | 角色（推断） | 关键导出/成员 | 置信 |
|---|---|---|---|
| libyddal_business_core.so | 核心业务模块层 | `YDALAPI::YSettingManagerModule`(127 行)、`YCapture`(78)、`YOCRManager`(56)、`YRecordCenter`(51)、`YGlobalLookupWordModule`(51)、`YSystemInfoModule`(39)、`YHttpCommonParams`(36)、`YLoginModule`(29)、`YBluetoothModule`(26)、`YSoundPlayerModule`(23) 等 50 个二级名 | 【确证】符号；【推断】分层 |
| libyddal_business.so | 应用向业务模块层（聚合 20 库） | `YDALAPI::YTTSPLAYER`(60)、`YOtaModule`(24)、`YAudioModule`(16)、`YUploadAppLogModule`(14)、`YScreenCastModule`(9)、`YAppStoreModuleImp`(10)、`YAppUpdaterModule`(8)、`YCcCameraModule`(6)、`YPinModule`(6)、`YBatteryModule`(6)、`YVideoPlayerModule`(6)、`YResourceModule`(6)、`YSpeechAsrManager`(6)、`YHistoryRecord`(6)、`YCteiReporter`(5) 等 31 个二级名 | 【确证】 |
| libyddal_adapter_core.so | HAL 适配器（核心外设） | 11 个适配类：`YSystemInfoAdapter`(44)、`YBluetoothAdapter`(26)、`YWifiAdapter`(20)、`YGsensorAdapter`(19)、`YBrightnessAdapter`(15)、`YOtaAdapter`(15)、`YVolumeAdapter`(13)、`YHeadSetAdapter`(10)、`YButtonEventAdapter`(10)、`YDeviceAdapter`(9)、`YOcrAdapter`(8) | 【确证】 |
| libyddal_adapter.so | 媒体/会话适配器（依赖 adapter_core） | `YFollowWebsocket`(22)、`YFollowAdapter`(18)、`YRecordAdapter`(16)、`YAudioOutput`(13)、`YPinAdapter`(9)、`YFfmpeg`(8)、`YBatteryAdapter`(7) | 【确证】 |
| libyddal_base_core.so | 基础工具（asio/nlohmann/breakpad 静态并入） | `StrUtils`(70)、`YHttpManager`(27)、`FileUtils`(23)、`YLogSpy`(23)、`YTimer`(15)、`YBase64Utility`(14)、`YThreadPool`(12)、`YEnvironment`(10)、`YBaseTask`(9)、`YDatabaseTask`(9)、`YCompress`(6)、`YShell`(5) 等 32 个 | 【确证】 |
| libyddal_base.so | WebSocket/压缩/音频编码/应用生命周期 | `YWebSocket`(19)、`YTimeTracker`(15)、`YAudioEncryption`(10)、`YUrlCode`(9)、`YFlacEncode`(8)、`YSpeexEncode`(8)、`YApplication`(8)、`YSpeedTest`(7)、`YPingCheck`(6)、`YZlib`(5)、`YThreadCond`(1) | 【确证】 |
| libyddal_base_ipc.so | 共享内存 + ubus 包装 | `YShmSync`(6)、`YShmAsync`(6)、`YUbusSender`(6)、`YUbusCenter`(5)、`sem_helper`(1) | 【确证】 |
| libyddal_base_log.so | 日志门面 | `YLogger`(4)、`PerfTracker`(8)、`BootTimeTrack`(2)；NEEDED `libydhal_logging.so` | 【确证】 |
| libyddal_base_controls.so | 仅 2 个导出（特性位） | `FT::InitFeature`、`FT::s_supportFeatures`；NEEDED `libydhal_devices.so` | 【确证】 |
| libyddal_db.so | SQLite 封装 | `YDatabaseManager`(4+)、`YQueryResult`(4)、`SQLite::Database`(24)、`SQLite::Table`(16) | 【确证】 |
| libyddal_base_dict.so | 离线词典引擎 | `YQueryDictEngine`、`YOfflineDictParser`、`YFirstDictParser` | 【确证】 |
| libyddal_base_nmt.so | 本地翻译封装 | `YAsyncLocalTranslator`(`YAsyncLocalTranslatorPrivate`)；NEEDED `libmini-nmt`/`libmini-llm`/`libqwen2translate`/`common_resourcemanager` | 【确证】 |
| libyddal_common_* | 跨进程能力接口（见 §4.3） | 4 个 `YDALCOMMONAPI` 接口 | 【确证】 |
| libydhal_devices.so | HAL 设备总库 | 165 个 C 导出（见 §4.4）；NEEDED `libydhal_comm`、`libydhal_base`、`libydubus_sender`、`libasound`、`libcam_media`、`librga`、`libjpeg`、`libcjson`、`libwpa_client`、ssl | 【确证】 |
| libydhal_base.so / comm / logging / ota | HAL 基础/环形缓冲/日志/OTA | 23 / 28 / 3 / 19 个 C 导出（见 §4.4） | 【确证】 |

## 4. 导出面（分组全表）

全量导出 **17,685** 行（含修饰名、demangled、type/bind/size/value）在 E-debce3d0ef07；命名空间直方图 E-93ebe9601651；类级统计 E-2cc98d99374d。imports 全表 3,589 行在 E-887cea881fcf。【确证】

### 4.1 命名空间总量（按导出符号条数）

| 命名空间 | 承载库（条数） | 置信 |
|---|---|---|
| `YDALAPI::` | business 31 个二级名 / business_core 50 个（类 + Internal::*Private 实现类 + 自由函数） | 【确证】 |
| `YADAPTERAPI::` | adapter_core 18 / adapter 9（含 Internal::*Private 与少量全局函数） | 【确证】 |
| `YDALCOMMONAPI::` | common_soundplayer 2（YSoundPlayerInterface 24 行、WriteShmTask 6 行）、common_soundrecord（YSoundRecordInterface 53 行、Private 54 行）、common_resourcemanager（YResourceManagerInterface 22 行、Private 15 行）、common_videoplayer（YVideoPlayer 5 行） | 【确证】 |
| `YDALBASEAPI::` | base_core 32 / base 14 / base_ipc 7 / base_log(PerfTracker/YLogger/BootTimeTrack) / base_nmt(observer) / 各库 observer 模板 | 【确证】（E-2cc98d99374d） |
| C ABI | 5 个 ydhal 库的 `yd_hal_*`、`ota_*`、`hal_logger_*` 等（§4.4） | 【确证】 |

### 4.2 YDALAPI 模块清单（公开二级名，括号为导出条数）

- **libyddal_business.so（31）**：YAppStoreModuleImp(10)、YAppUpdaterModule(8)、YAudioModule(16)、YBatteryModule(6)、YCameraInfo(10)、YCameraUtils(4)、YCcCameraModule(6)、YCcCameraModulePrivate(5)、YChineseNumberHelper(4)、YCteiReporter(5)、YCteiReporterPrivate(7)、YHistoryRecord(6)、YMimeUtil(5)、YOtaModule(24)、YPinModule(6)、YRapidJsonHelper(4)、YResourceModule(6)、YScreenCastModule(9)、YSortStringRule(12)、YSpeechAsrManager(6)、YTTSPLAYER(60)、YUploadAppLogModule(14)、YVideoPlayerModule(6)、YZipManager(2)、ZhToPY(8)、cmime_string_chomp、cmime_util_get_mimetype、get_code_point、split、split_name、observer(5)。【确证】
- **libyddal_business_core.so（50）**：YAppHelper(11)、YBluetoothModule(26)、YBrightnessModule(17)、YButtonEventModule(9)、YCapture(78)、YControlsManager(9)、YControlsManagerPrivate(9)、YCurrentAppID(2)、YDictQueryConnection(16)、YFalconStackManagerModule(11)、YFalconStackManagerModuleCallback(9)、YFalconStackManagerModuleCallbackPrivate(9)、YFalconStackManagerModulePrivate(11)、YGlobalLookupWordModule(51)、YGlobalModule(7)、YGsensorModule(16)、YGsensorModulePrivate(20)、YHeadCamera(21)、YHeadSetModule(12)、YHttpCommonParams(36)、YKeyEventTranslator(12)、YLogManagerModule(15)、YLoginModule(29)、YLoginModulePrivate(19)、YNetTranslateEngineGlobal(19)、YOCRManager(56)、YPlayerError(4)、YRapidJsonHelper(2)、YRecordCenter(51)、YSettingManagerModule(127)、YSoundPlayerModule(23)、YStartupModule(5)、YSystemInfoModule(39)、YToastModule(7)、YUploadFileManager(6)、YVolumeModule(13)、YWifiModule(19)、StrHelper(5)、c_autoLoad_suffix、c_sFailedOcrPath、c_sFailedOidPath、camera_img_info、camera_mode_sem、camera_share_info、getBaseUrl、s_translateUrlRaw、setEnvValue、share_resource_init、share_resource_uninit、watch_wakeupEnable。【确证】
- 单例模式：`Instance()` 出现在 business 13 个类、business_core 24 个类、adapter_core 11 个适配类、adapter 6 个类、base 8 个类、base_ipc 2 个类、common 4 个接口（chained 见 E-3800052f0c45）。【确证】

### 4.3 YADAPTERAPI 与 YDALCOMMONAPI

- **adapter_core（11 个适配类）**：YBluetoothAdapter、YBrightnessAdapter、YButtonEventAdapter、YDeviceAdapter、YGsensorAdapter、YHeadSetAdapter、YOcrAdapter、YOtaAdapter、YSystemInfoAdapter、YVolumeAdapter、YWifiAdapter；另有 `btInfo`、`_pInstance`、`g_bIsAlready`、`getCurrentTimeHM`、`getLocalTimeWithMs`、`getFileNameByTimeset`、`hal_gsensor_orient_callback` 等辅助符号。【确证】
- **adapter（6 个核心类 + 辅助）**：YAudioOutput、YBatteryAdapter、YFfmpeg、YFollowAdapter、YFollowWebsocket、YPinAdapter、YRecordAdapter、StreamInfo、bfNormalCallback。【确证】
- **YSoundPlayerInterface（common_soundplayer，24 行导出）**：Instance、playFile、playMedia、playTts、playStreamTts、playOnlineAudio、playAudioDataFromMemory、writeMsg、getDuration、setPlaySpeed、setPlayTTSParam、switchTtsAutoPronType、quickStop、stop、initShareMemSem、registerSoundPlayerStatusReceivedCallback、onHeadSetStatusChanged、onNetWorkChanged、onSoundPlayerStatusChanged、toString（另含 ctor/dtor/类型信息）。【确证】（E-2cc98d99374d）
- **YSoundRecordInterface（common_soundrecord，53 行）**：Instance、setSpeechParam、setSpeechInfo、startSpeechService/stopSpeechService、startSpeechShortService/LongService、startSpeechAsrTrans(Service)、startRecord/stopRecord、startFollow/stopFollow、startPoemRecite(Service)、startCaptService/stopCaptService、startRemoteWkp/stopRemoteWkp、setUseYDOnlineASR、setUseYDOnlineCAPT、setPoemReciteAppKeyAndSecret、fetchSpeechServiceState 等；内部 `Internal::YSoundRecordInterfacePrivate` 54 行。【确证】
- **YResourceManagerInterface（22 行）** 与 **YVideoPlayer（5 行）**：资源管理、视频播放的跨进程接口。【确证】

### 4.4 HAL C ABI 导出（E-32fa81a0e588）

| 库 | C 导出数 | 代表 |
|---|---|---|
| libydhal_devices.so | 165 | `yd_hal_{screen,audio,key,led,motor,gsensor,camera,ccamera,battery,rtc,store,wifi,bt,quectel,lte,activator,pedestal}_*`、`yd_hal_get_battery_info`、`yd_hal_fake_keys_event`、`yd_lte_handler_*`、`ccamera_*`、`amixer_c{get,set}`、`lte_*`、`gsensor_*`、`ubus_sender_method(3)` |
| libydhal_base.so | 23 | `youdao_hal_config_{init,get,deinit}`、`youdao_load_sys_config`、`youdao_safe_powerdown`、`youdao_safe_reboot`、`youdao_set_adb`、`youdao_set_mtp_readonly`、`youdao_get_platform_version`、`youdao_console_run`、`file_read/file_write`、`str_encode/str_decode`、`set_all_fd_cloexec` |
| libydhal_comm.so | 28 | `GetShareMem`、`sharering_*`、`ringbuff_*`、`cv_sharering_data_put`、`rk_sharering_data_put`、`malloc_lock/free_unlock`、`measure_*` |
| libydhal_logging.so | 3 | `hal_logger_init`、`hal_logger_print`、`hal_logger_cleanup`（NEEDED `libzlog.so.1.2`） |
| libydhal_ota.so | 19 | `yd_ota_handler_new/destory`、`ota_init/uninit`、`ota_checkVersion`、`ota_startDownload`、`ota_getDownloadProgress`、`ota_startInstall`、`hal_ota_sender`、`ota_action_str` |

## 5. 依赖关系（谁链接谁）

### 5.1 链接期（DT_NEEDED）

- 21 库内部直接边 **128** 条（E-66452dea88bc）；全 468 条 NEEDED 中其余 340 条指向第三方/上层库（libstdc++、libc、ssl、curl、cpr、opencc、FLAC/speex、ffmpeg、sqlite、libubus、libydubus_* 等）。【确证】
- 内部边密集的库（21 库内直接 NEEDED 数）：business 20、business_core 16、adapter 11、common_soundplayer/soundrecord/videoplayer 各 10、adapter_core 8、base 7、base_nmt 7、base_dict 6、base_core 5、common_resourcemanager 6、db 6、ydhal_devices 2、base_ipc 2、base_controls 1、base_log 1。【确证】
- `libyddal_business.so` 是唯一聚合全部其余 20 库的节点；`libyddal_business_core.so` 只缺 adapter/db/base/business 四条边。【确证】
- `libyddal_base_controls.so` 仅导出 2 个符号、仅需 `libydhal_devices`，却被 18 个文件 NEEDED —— 典型的链接行带出依赖，不代表被调用。【确证】（E-66452dea88bc）

### 5.2 符号解析边（更接近真实调用；E-e46a531ebbd7）

68 对库、677 个符号引用。关键边（consumer ← provider : 引用数）：

| 边 | 引用数 | 代表符号 |
|---|---|---|
| business_core ← adapter_core | 120 | YBrightnessAdapter 11、YVolumeAdapter 9、YWifiAdapter 16、YGsensorAdapter、YHeadSetAdapter、YOtaAdapter、YButtonEventAdapter、YSystemInfoAdapter、YDeviceAdapter、YOcrAdapter、YBluetoothAdapter |
| business_core ← base_core | 86 | YDALBASEAPI::StrUtils/FileUtils/YHttpManager/YTimer/… |
| business_core ← soundrecord | 49 | YSoundRecordInterface::startSpeechService/startSpeechAsrTrans/stopSpeech/… |
| business_core ← base_ipc | 26 | YDALBASEAPI::YUbusSender/YUbusCenter/YShm* |
| business_core ← soundplayer | 15 | YSoundPlayerInterface::Instance/playTts/playStreamTts/playFile/stop/… |
| business_core ← base_dict | 8 | 词典查询类 |
| business_core ← base_nmt | 2 | 本地翻译 |
| business ← business_core | 41 | YWifiModule、YLoginModule、YRecordCenter、YHeadSetModule、YHttpCommonParams、YSystemInfoModule、YSoundPlayerModule、YSettingManagerModule… |
| business ← base_core / base / adapter_core / adapter / base_ipc | 40 / 11 / 10 / 7 / 9 | 基础工具与媒体适配 |
| adapter ← base_core / base / adapter_core / base_ipc / ydhal_devices | 23 / 13 / 3 / 8 / 6 | YFfmpeg/YRecordAdapter/YAudioOutput/YFollowAdapter |
| adapter_core ← base_core / base_ipc / base_log / ydhal_devices / ydhal_ota / ydhal_base | 14 / 3 / 4 / 19 / 2 / 6 | yd_hal_*_module_new/destroy、yd_ota_handler_* |
| base ← base_core / base_ipc | 20 / 2 | YWebSocket/YApplication 等 |
| db ← base_core / base_ipc | 6 / 3 | 数据库管理器 |
| common_soundplayer ← base_core / base_ipc | 7 / 3 | YShmSync、YUbusCenter |
| common_soundrecord ← base_ipc | 5 | YUbusSender::sendMessage |
| ydhal_devices ← ydhal_base / ydhal_comm | 11 / 6 | HAL 公共基础 |
| ydhal_comm ← ydhal_base | 1 | — |

（全边与符号清单：E-e46a531ebbd7；摘录：E-de181a154355）【确证】符号级事实；【推断】这些边对应类间调用。

### 5.3 反向依赖（谁用到这一层；E-c7fa50b92d44）

- 扫描口径：`rootfs_x` 4,035 个普通文件，解析 1,063 个 ELF64 的 DT_NEEDED；命中 61 = 17 个被扫对象（16 yddal + `libydhal_devices`）+ **44 个外部消费者**。【确证】
- 外部消费者分类：`usr/bin` 33、`usr/lib` 5（`libfalcon.so`、`libquickjs.so`、`libJQuickBase.so`、`libjsapi_proxy.so`、`libydubus_sender.so`）、`etc/miniapp/jsapis/libjsapi_export_core.so`、`etc/miniapp/messageknife/libgetdevicename.so`、`oem/secondary/etc/miniapp/jsapis/libjsapi_export.so`、`oem/YoudaoDictPen/output/{SoundPlayer,SoundRecord,ResourceManager}`。【确证】
- **JS 桥是最大的消费者**：`libjsapi_export_core.so` 与 `libjsapi_export.so` 的 DT_NEEDED 各自列出全部 21 库（21/21）；`libjsapi_export_core.so` 共 66 条 NEEDED。【确证】
- **媒体进程**：`SoundPlayer`（NEEDED 列表含 `libyddal_adapter`、`libyddal_adapter_core`、`libyddal_base`、`libyddal_db`、`base_core`、`base_ipc`、`base_log`、`base_controls` 与全部 5 个 ydhal）；`SoundRecord` 同型；`ResourceManager` 需要 `base_core`、`base_controls`、`base_ipc`、`base_log`、`ydhal_*`。【确证】
- **只取日志/HAL 的库**：`libfalcon.so` DT_NEEDED 含 `libyddal_base_log.so`、`libydhal_logging.so`、`libydhal_devices.so`；`libquickjs.so`、`libJQuickBase.so`、`libjsapi_proxy.so` 仅需 `libyddal_base_log.so` + `libydhal_logging.so`；`miniapp` 需上述 3 个。`libyddal_business_core.so` 的 DT_NEEDED 含 `libfalcon.so`（单向）；而 `libfalcon.so` 自身只列 `libyddal_base_log.so`、`libydhal_logging.so`、`libydhal_devices.so`，不反向依赖 business_core → 耦合方向为 business_core→falcon。【确证】
- `usr/bin` 33 个消费者以 `hal-*` CLI 为主（hal-audio/screen/key/led/gsensor/camera/ccamera/battery/rtc/store/wifi/bt/lte/quectel/motor/pedestal/press/activator…）加 `ota_mgr`/`ota_download`/`update_engine`/`safepowerdown`/`sys_config`/`wifi-manager`/`bt-manager`/`CaptureFrame` 等。【确证】

## 6. 与 ubus 的关系

【确证】以下均为符号/DT_NEEDED 级事实（E-52da2aff3eb1、E-8092422b0e8f、E-e46a531ebbd7）：

1. **libubus.so**（30,552 B，SONAME `libubus.so`，NEEDED `libubox.so`）导出 31 个符号、其中 28 个 `ubus_*`（`ubus_connect`、`ubus_add_object`、`ubus_invoke_fd`、`ubus_register_event_handler` 等）。
2. **libydubus_center.so**（10,080 B）导出 3 个：`ydubus_center_init`、`ydubus_center_deinit`、`ydubus_center_exit`；未定义导入含 `ubus_connect/free/reconnect/register_event_handler/remove_object` 5 个。NEEDED `libubus.so`/`libubox`/`libblobmsg_json`。
3. **libydubus_sender.so**（14,288 B）导出 4 个：`ydubus_sender_init`、`ydubus_sender_deinit`、`ydubus_sender_send_event`、`ydubus_sender_test`；NEEDED 含 `libubus.so`、`libblobmsg_json`、`libubox`、`cjson` 与 **`libydhal_base.so`**；其 `.dynsym` 未定义符号中没有 `ubus_*`（调用路径未知，见 unknowns）。
4. **YDALBASEAPI 包装（libyddal_base_ipc.so）**：导出 `YUbusSender::Instance/sendMessage(int,const char*)`（6 行）与 `YUbusCenter::Instance`（5 行）；未定义导入恰为 `ydubus_center_init`、`ydubus_center_deinit`、`ydubus_sender_init`、`ydubus_sender_send_event` 4 个。NEEDED `libydubus_center.so`、`libydubus_sender.so`。
5. **上层使用**：`business_core` 导入 `YDALBASEAPI::YUbusSender::Instance/sendMessage`、`YUbusCenter::Instance`；`common_soundplayer` 导入 `YUbusCenter::Instance`；`common_soundrecord`、`common_resourcemanager`、`adapter` 导入 `YUbusSender::...`。字符串含 `UBUSCENTER->m_onSecondaryStartupStatusChanged->connect`、`UBUSCENTER->m_onCapFrameStatusChanged->connect`（business_core）与 `@@@ === defined(IPC_UBUS)`（common_soundplayer）。
6. **HAL 侧**：`libydhal_devices.so` 导入 `ydubus_sender_init/send_event/deinit`，`libydhal_ota.so` 导入 `ydubus_sender_send_event`。
7. **没有库直接调用 ubus_***：21 库的未定义符号中无任何 `ubus_*`；但 `business`、`business_core`、`common_soundplayer`、`common_soundrecord`、`common_videoplayer` 的 DT_NEEDED 各含 `libubus.so`（冗余链接）。【确证】
8. **ubus 对象名**：`YSOUNDPLAYER->stop()`、`ubus call YSOUNDPLAYER->stop()` 等只出现在 SoundPlayer 日志/格式串（L0-06 实测日志；证据见 evidence/L0-06/out8_maps_logs.txt、out9_static_analysis.txt）；本卡对 21 库做字节串搜索 **未**检出 `YSOUNDPLAYER`。→ 对象名属服务端（SoundPlayer 二进制）侧注册语义。【确证】日志；【推断】对象名即 SoundPlayer 注册的 ubus 对象。

### 6.1 声音跨进程链（L0-06 交叉确认）

`JS JSSoundPlayerProxy → YDALAPI::YSoundPlayerModule（business_core，api_classes.tsv 计 23 行；导入 YSoundPlayerInterface 15 个符号）→ YDALCOMMONAPI::YSoundPlayerInterface（common_soundplayer）→ [共享内存 + 信号量 `YShmSync` + ubus `YUbusCenter/YUbusSender`] → SoundPlayer 进程 → libydhal_devices`hal-audio` → libasound``。【确证】符号/NEEDED；【推断】运行期连线（L0-06 记录 `ubus call YSOUNDPLAYER->stop()` 与 `SoundPlayer startup` 日志）。

## 7. 关键调用链（符号级重建）

1. **亮度/熄屏**：`libjsapi_export(_core)`（JSBrightnessProxy，L0-03）→ `YDALAPI::YBrightnessModule`（business_core 导出 17 行：Instance/getBrightness/setBrightness/screenOnOff/keepScreenOn/getScreenState/setCloseScreenTime/getCloseScreenTime/getTpUpdateStatus…）→ 导入 `YADAPTERAPI::YBrightnessAdapter` 11 个成员 → adapter_core 定义（15 行）→ adapter_core 导入 18 个 `yd_hal_*` 与 `yd_get_passphrase_by_ssid`（共 19 个来自 ydhal_devices，含 `yd_hal_screen_module_new/destory`）→ `hal-screen`/sysfs（L0-03 卡 evidence/L0-03/out8_libydhal_devices_strings.txt）。【确证】符号与 NEEDED；【推断】类级调用方向。
2. **拍照**：`JSCameraProxy`（libjsapi_export_core）→ `YDALAPI::YCcCameraModule`（**business**，6 行导出）→ ydhal_devices 的 `yd_hal_ccamera_module_new`/`ccamera_*`（L0-05 已列 165 个 C 导出中的相机族）→ `/dev/video*`。本卡的补充证据：business 导出 `YCcCameraModule`/`YCameraInfo`/`YCameraUtils`，business_core 另导出 `YHeadCamera`(21)；adapter_core 的 `YOcrAdapter`(8) 与 `YDeviceAdapter` 同列 avail。【确证】导出；【推断】链路（见 L0-05 卡）。
3. **语音/ASR 录音**：JS → `YDALAPI::YRecordCenter`/`YSpeechAsrManager` 及 `YSoundRecordInterface`（common_soundrecord，53 行导出；business_core 导入其中 49 个符号）→ YUbusSender/YUbusCenter + 共享内存 → SoundRecord 进程 → ydhal_devices `hal-audio` → ALSA。【确证】符号/NEEDED；【推断】运行期。
4. **OTA**：`YDALAPI::YOtaModule`（business 24 行）→ `YADAPTERAPI::YOtaAdapter`（adapter_core 15 行；导入 `yd_ota_handler_new/destory` 2 个）→ `libydhal_ota.so` 19 个导出 → `ydubus_sender_send_event` 上报；外部消费者 `ota_mgr`/`ota_download`/`update_engine` 直接 NEEDED ydhal_ota。【确证】符号；【推断】运行期。
5. **通用控制面**：`YDALAPI::*` 模块 → `YADAPTERAPI::*` 适配器 → `yd_hal_*` → sysfs/`/dev/input`（hal-key/gsensor/led 等 CLI 与 miniapp 也直接 NEEDED ydhal_devices）。【确证】符号；【推断】调用方向。

## 8. 字符串证据与数据格式

- 字符串规模：21 库可打印串（len≥4）计数见 E-22d6243154bf；主题命中 ubus 100、sound 497、adapter 1003、ydal 7433、ipc 107（每库最多摘 120 条；E-8f2aa424335a）。【确证】
- **共享内存 IPC 格式**：`libyddal_base_ipc.so` 导入 `shmget/shmat/shmctl/shmdt/sem_open`，导出 `YShmSync::YShmSync(const char*,int,int)`、`read/write` 与 `YShmAsync`；字符串含 `YShmSyncPrivate::semaphoreV`、`m_shm->semWrite == SEM_FAILED`、`m_shm->semRead == SEM_FAILED`、`DALShmSync`、`YShmSyncPrivate::read lock begin`。→ 共享内存头含信号量字段（Sync 使用命名信号量，Async 用 shm 内 semaphore）。【确证】符号/字符串。（E-44a3392e1781）
- **soundplayer 写共享内存任务**：`YDALCOMMONAPI::WriteShmTask`（run 与 ctor(const MsgType&, const char*, size_t, char*, int)），内部调用 `YDALBASEAPI::YShmSync::write`；导入 `YShmSync` 构造。→ 以 MsgType 标记的消息写共享内存（MsgType 布局未还原，unknown）。【确证】符号；【推断】用途。
- **JSON**：base_core/business/business_core 导出 `nlohmann::basic_json`/rapidjson 相关符号，base_ipc、adapter、adapter_core 导出 rapidjson 内部符号；结合 ubus/blobmsg 垫片 NEEDED `libblobmsg_json.so`。→ ubus 事件负载很可能是 JSON 文本（未抓到实际报文）。【确证】符号；【推断】负载格式。
- **特征串**：`common_soundplayer` 字符串含 `@@@ === defined(IPC_UBUS)`（编译期宏分支痕迹）；adapter_core 含 `ubus_color`、`::notifyDeviceEvent ubus_color:`；`libydal_base_ipc` 含 `init ydubus_center_init ret:`、`ydubus_center_handler object_name=`、`init ydubus_center_init`。【确证】（E-8092422b0e8f、E-3bd2ebdddc75）

## 9. 版本差异

- 仅单一快照 SNAP-2026-12-15：无法做历史版本 diff；21 库均无 SONAME 版本后缀，可打印串中未检出 `version x.y.z` 形态的库版本号（regex 扫描）。【确证】本快照；【未知】历史版本。
- 快照内差异：16 个 yddal 的 `.comment` 均为 `GCC 11.3.0`（Buildroot `-g2da3584d01`）；`libyddal_base_core` 额外含 `GCC 9.3.0 (Buildroot 2018.02-rc3)`（混入的第三方目标文件）；5 个 ydhal 无 GCC `.comment`（被 strip 或非 GCC 编译）。【确证】（E-0be0ff962f3b）
- 库规模差异（同快照）：最大 `libyddal_business.so` 2,026,552 B / 4,874 导出；最小 `libydhal_logging.so` 5,760 B / 3 导出；`libyddal_base_controls.so` 仅 2 导出。【确证】

## 10. Proposal（numbers.json / glossary / conflicts 提案，未改源文件）

Proposal: numbers.json 新增 `l3_03_libs_total = 21`、`l3_03_libs_yddal = 16`、`l3_03_libs_ydhal = 5`、`l3_03_libs_bytes_total = 8102088`（source: evidence/L3-03/elf_meta.json；method: 21 个 .so 字节求和；snapshot SNAP-2026-12-15；sha256 21/21 与 inventory.json 一致）。
Proposal: numbers.json 新增 `l3_03_exports_defined = 17685`、`l3_03_imports_undefined = 3589`（source: elf_meta.json；method: .dynsym 有名符号按 st_shndx 分流求和）。
Proposal: numbers.json 新增 `l3_03_dt_needed_total = 468`、`l3_03_dt_needed_internal = 128`、`l3_03_sym_edge_pairs = 68`、`l3_03_sym_edge_refs = 677`（source: elf_meta.json / sym_edges.json；method: DT_NEEDED 过滤 21 库名；消费者未定义符号 ∩ 其他库已定义符号）。
Proposal: numbers.json 新增 `l3_03_revdep_hits = 61`、`l3_03_revdep_external = 44`、`l3_03_revdep_elf_scanned = 1063`（source: revdeps_rootfs.tsv；method: rootfs_x 4035 文件 walk，PT_DYNAMIC→DT_STRTAB+DT_NEEDED，筛 yddal/ydhal）。
Proposal: numbers.json 新增 `l3_03_external_by_dir = {usr/bin:33, usr/lib:5, etc/miniapp:2, oem/secondary:1, oem_output_binaries:3}`（source: revdeps_rootfs.tsv；口径同上，外部=排除 16 yddal + libydhal_devices 自身引用）。
Proposal: numbers.json 新增 `l3_03_hal_c_exports = {devices:165, comm:28, base:23, ota:19, logging:3}`（source: hal_exports.tsv；method: (C) 组计数）。
Proposal: glossary 收录「YDAL 平台层」= 16 个 libyddal_*.so 与 5 个 libydhal_*.so 的合称（本卡范围）；四个命名空间前缀 `YDALAPI` / `YADAPTERAPI` / `YDALCOMMONAPI` / `YDALBASEAPI`（待整合编辑裁定）。
Proposal: conflicts.md 无新增（numbers.json 快照中无本桶既有条目；未发现与现有条目矛盾）。

## 11. 证据索引（均在本卡 manifest.json）

| E 编号 | 文件 | 内容 |
|---|---|---|
| E-fabfcf50227e | elf_meta.json | 21 库 ELF 元数据（sha256/大小/sections/SONAME/NEEDED/符号计数） |
| E-6a9e02816174 | lib_table.tsv | 21 库总表 |
| E-debce3d0ef07 | exports_all.tsv | 导出符号全表（17,685 行） |
| E-887cea881fcf | imports_all.tsv | 未定义导入全表（3,589 行） |
| E-e46a531ebbd7 / E-c3bca8d1e738 | sym_edges.json / .tsv | 68 对跨库符号边（677 引用） |
| E-66452dea88bc | dep_graph.json | 128 条内部 DT_NEEDED 边、直接入边、外部消费者 |
| E-c7fa50b92d44 | revdeps_rootfs.tsv | 全 rootfs 反向依赖（61 行） |
| E-93ebe9601651 | namespaces.tsv | 命名空间直方图 |
| E-2cc98d99374d | api_classes.tsv | 类级导出统计 |
| E-3800052f0c45 | api_inventory.txt | 类清单/HAL 导出/Instance 统计 |
| E-32fa81a0e588 | hal_exports.tsv | 5 个 ydhal 库 C 导出全表 |
| E-52da2aff3eb1 | ydubus_shim.txt | ydubus_sender/center、libubus 探针记录 |
| E-8092422b0e8f / E-44a3392e1781 / E-93367d60df9a | strings_ubus/ipc/sound.txt | ubus、共享内存、声音主题字符串（构建路径已脱敏） |
| E-8f2aa424335a / E-22d6243154bf | strings_topics.json / strings_counts.tsv | 主题命中（每库上限 120）与字符串计数 |
| E-3bd2ebdddc75 / E-aef4084f3df0 / E-41e3af53a36d | strings_adapter/strings_ydal/strings_yadapter_ns.txt | 适配器/YDAL 字符串摘录 |
| E-de181a154355 | chain_excerpt.txt | 跨层调用链符号摘录 |
| E-0be0ff962f3b | build_markers.txt | GCC 构建标记 |
| E-decd43672648 | README.md | 复现步骤与口径 |
| E-d703e3079872 / E-9a094956dd70 / E-dd3845eed126 / E-0613e721f38e / E-88ff1b1542c9 / E-a25d3db9e0ea / E-b07d616ef83d / E-16dbc43925b1 / E-0da7e245ce6b | 各 .py | 复现脚本 |

外部证据文件（不属本 manifest，引用其证据路径；E 编号见对应桶 manifest）：evidence/L0-03/out8_libydhal_devices_strings.txt（ydhal_devices backlight/screen/input 字符串）、evidence/L0-03/out9_yddal_brightness_strings.txt（business_core YBrightnessModule 字符串）；evidence/L0-06/out8_maps_logs.txt（SoundPlayer 日志/YSOUNDPLAYER）、evidence/L0-06/out9_static_analysis.txt（静态复算）。

## 12. 覆盖说明与未知

- 覆盖：21/21 库的 ELF 头/节/动态段、导出/导入全表、字符串主题摘录、21 库内部 DT_NEEDED 与符号边、全 rootfs 4035 文件 DT_NEEDED 反向扫描、3 个 ubus 垫片库的导出/依赖。
- 未覆盖/未知：见 front-matter `unknowns`（深度 II、类级调用方向未反汇编、libydubus_sender 的 ubus 调用路径、ubus 对象表未 dump、共享内存 MsgType 布局、版本历史、dlopen、模板 demangle 完整性）。
