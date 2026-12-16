---
id: L4-01
layer: L4
title: JSAPI_core
rubric: B
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: "核心 JSAPI 库 libjsapi_export_core.so：16 个 JS*Proxy 类的完整成员表（合计 493 成员）、模块名→类→C++ 符号映射、加载/注册链、与 39 个预设 amr 包的词法使用面；静态快照 SNAP-2026-12-15"
owner: w4
reviewer: ""
evidence: evidence/L4-01/manifest.json
unknowns:
  - "未运行/未调用任何 JSAPI：方法→YDAL→服务/daemon→硬件的端到端运行链未验证（仅静态符号 + 8 个方法反汇编摘录）"
  - "apps 使用面只是 39 个 .amr 包 js.bin 的标识符 token 词法命中，未解析 QuickJS 字节码调用关系、未运行；命中不等于实际调用，app 自身同名属性也可能计入"
  - "模块字面量→类的绑定仅对 global/headCamera/systemInfo 三个 init 包装函数反汇编确认字面量引用；其余由 init 名/类名/字面量共现推断（部分有前序卡 L0-03/04/06/08 佐证），未逐函数反汇编"
  - "未在运行态确认 libfalcon 实际 dlopen 的 jsapi .so 集合、加载顺序与失败回退；仅确认加载器字符串/符号和 custom_init_jsapis 调用链"
  - "152 个信号按非 JQ 回调的 on* 成员函数 + JQSignal/JQObjectTemplate 模板符号归类；JS 事件名、参数与触发源未逐项反汇编/实测"
  - "13 个 other 成员（6 helper FUNC + 7 数据成员）是否暴露给 JS 未知；493 不是 JS 可调方法数（见 §2 Proposal）"
  - "JHeadSetInfoProxy 13 成员不计入 numbers 的 16 类/493 口径；次级库 libjsapi_export.so 的 10 类/122 成员细节归 L4-02"
  - "未覆盖 app 自带 libjsapi_*.so 的自定义类（属 L5 应用卡/L4-02）；未读取 .amr 内 manifest/cert 完整性信息"
updated_at: 2026-12-15
---

# L4-01 · JSAPI_core（rubric B）

> 对象：`/etc/miniapp/jsapis/libjsapi_export_core.so`（快照路径；本地只读副本 `libs/libjsapi_export_core.so`），1,210,280 B，sha256 `88ed844a911d7c0b318808fb6109fd8159563ebfba36978ecab678167c572535`。
> 方法：`libjsapi_export_core.so` 的 ELF/dynsym 全表 + 16 类成员分类 + 模块 init 链反汇编 + 服务器 rootfs_x 只读引用扫描 + 39 个预设 .amr 包 js.bin 词法扫描。未在设备上运行或调用任何 JSAPI。
> 深度：**II（静态解剖）**。rubric B 的「导出符号全表/分组全表、反向依赖、关键调用链、字符串证据、版本差异」按静态证据交付；不能 III 的原因：未执行 JS、未 strace/抓包，运行态调用链与参数实测不在本卡。

## 0. 一页结论

- 【确证】ELF 为 AArch64 ELF64 ET_DYN（e_machine=183），1,210,280 B，sha256 `88ed844a…2535`；`.dynsym` 有名符号 **3,189**（已定义 **2,776**、未定义 **413**），`DT_NEEDED` **66** 项，`SONAME=libjsapi_export_core.so`，无 RPATH/RUNPATH；与 `inventory.json` 条目 `s/h` 完全一致。[E-bece98cbd990][E-57927be13c54]
- 【确证】以 `_ZTV<len>JS*Proxy` 识别出 **16 个 JS*Proxy 类**；各类内去重成员名之和 **493**，与 `numbers.json` 的 `jsapi_core_classes=16`、`jsapi_core_methods=493` 以及 `sub_sys/methods.json` 对账 **0 差异**。构成为：JS 同步方法 **297** + JS 异步方法 **3** + 信号 **152** + 生命周期 **28** + 其它成员 **13** = 493。[E-57927be13c54][E-a4a1aad3cbca][E-e47bbd1012d8]
- 【确证】**493 是「16 类各自去重成员名之和」，不是 JS 可调方法数**：全 16 类合并去重后为 **448** 个不同成员名（19 个名被 ≥2 个类共享，如 `OnGCCollect`×16、`initObserver`×12）；真正可被 JS 调用的 JQ 回调方法为 **300** 个（297 同步 + 3 异步）。同步方法符号 297 条（去重名 279 个），有同步方法的类 15 个；第 16 类 `JSHttpBridgeProxy` 只有 1 个异步方法 `httpBridge`。[E-57927be13c54][E-a4a1aad3cbca]
- 【确证】另有第 17 个 `J*Proxy` vtable：`JHeadSetInfoProxy`（模块 `headSetInfo`，13 成员，不以 `JS` 开头），按 numbers note 不计入 16 类/493；其成员见 `verify_report.json`。[E-57927be13c54]
- 【确证】模块→类→C++ 符号：17 个 `*_module_init_jsapis` 符号（16 JS*Proxy + `headSetInfo_module_init_jsapis`）均存在，另有 `custom_init_jsapis` / `custom_init_jsapi_core`。`module_map.tsv` 给出 16 类 + JHeadSetInfoProxy 的模块字面量/类/init/vtable 映射。[E-b258c1f7a568][E-7b35bcb09f1f]
- 【确证】加载/init 链（静态）：`libfalcon.so` 含 `_ZN6JQuick20__load_custom_jsapisEPKc`、`/etc/miniapp/jsapis`、`libjsapi_`、dlsym 串 `custom_init_jsapis`；core 的 `custom_init_jsapis` @0xb080c（4 B）尾调 `custom_init_jsapi_core` @0xb0534（728 B），后者顺序 BL 17 个模块 init（wifi/lte/tel/bluetooth/brightness/volume/buttonEvent/systemInfo/global/sound_player/headSetInfo/logmanager/gsensor/userCenterCommon/str_utils/httpbridge，最后尾调 headCamera）。[E-7664d9f0eac0][E-8b9fcd748b7e]
- 【确证】关键方法直接调用（capstone，BL 目标已解析）：`JSSystemInfoProxy::setAdbEnable`→`YDALAPI::YSystemInfoModule::setAdbEnable(int)`；`getAdbEnable`→`YSystemInfoModule::getAdbEnable()`→`JQReturnValue::Set(bool)`；`JSBrightnessProxy::setBrightness`→`YBrightnessModule::setBrightness(int)`；`JSSoundPlayerProxy::play`→`YSoundPlayerModule::play(string,string,string,int)`；`JSWifiProxy::open/scan`→`YWifiModule::open()/scan()`；`JSStrUtilsProxy::guessTextLanguage`→`YDALBASEAPI::StrUtils::guessTextLang(string)`。[E-8b9fcd748b7e]
- 【确证】反向引用（服务器 rootfs_x 只读扫描 4,013 文件 / 1,068 ELF）：仅 3 个文件命中 `libjsapi_export_core`/`custom_init_jsapis`：core 自身；`oem/secondary/etc/miniapp/jsapis/libjsapi_export.so`（DT_NEEDED 含 core）；`usr/lib/libfalcon.so`（含 `custom_init_jsapis` 字节串，无 DT_NEEDED）。`usr/bin/miniapp` 的 NEEDED 只有 `libfalcon.so`、`libjsapi_proxy.so` 等，不直接 NEEDED core。[E-44125d325925][E-7664d9f0eac0]
- 【确证】版本差异：同法提取次级库 `libjsapi_export.so` 得 **10 类 / 122 成员**（与 numbers `jsapi_secondary_classes=10`、`jsapi_secondary_methods=122` 一致），与 core 的类名交集 **0**；次级库 DT_NEEDED 含 `libjsapi_export_core.so`。[E-52d71f0ba220][E-44125d325925]
- 【确证/推断】apps 使用面（词法，非运行）：扫描 39 个预设 .amr 包的 js.bin 标识符，38 个包至少命中 1 个 core 方法名；命中包数最多的是 `JSGlobalProxy` 37、`JSUserCenterCommonProxy` 21、`JSSoundPlayerProxy` 20、`JSSystemInfoProxy` 17、`JSTelProxy` 14、`JSHttpBridgeProxy` 9。例：`8001699004677776`（AI拍照）含 `releaseImageDataBuffer`；`8080282263329158` 含 `setAdbEnable`；`8080272425914438`（设置）含 `getAdbEnable` 与 `setAdbEnable`；`8001736586947101` 含 `btGetBattery/btGetColor/btGetInfo/isBtOpen/scanStart`。均为 token 命中，是否真实调用【未知】。[E-bfff0858d2b3]
- 【推断】端到端：`libfalcon` dlopen `/etc/miniapp/jsapis/*.so` → `custom_init_jsapis` → 模块 init → JQ 对象模板；JS 调方法 → `YDALAPI::Y*Module` → YDAL/YADAPTER/HAL/daemon → 硬件。后两段仅有符号/前序卡佐证，未动态验证。[E-8b9fcd748b7e]

## 1. 对象、哈希与 ELF 元数据

| 项 | 值 | 置信 |
|---|---|---|
| 设备路径 / 本地副本 | `etc/miniapp/jsapis/libjsapi_export_core.so` / `libs/libjsapi_export_core.so` | 【确证】 |
| 大小 / SHA-256 | 1,210,280 B / `88ed844a911d7c0b318808fb6109fd8159563ebfba36978ecab678167c572535` | 【确证】 |
| inventory 对账 | `etc/miniapp/jsapis/libjsapi_export_core.so` 的 `s/h` 一致，mode 0o755 | 【确证】 |
| ELF 头 | ELF64、小端、ET_DYN(3)、e_machine=183(AArch64) | 【确证】 |
| SONAME | `libjsapi_export_core.so` | 【确证】 |
| `.dynsym` | 3,189 条有名符号：已定义 2,776（GLOBAL/WEAK/UNIQUE），未定义 413 | 【确证】 |
| `DT_NEEDED` | 66 项 | 【确证】 |
| RPATH / RUNPATH | 无（0 条） | 【确证】 |
| 导出表 | `exports_defined.tsv` 2,776 行；`exports_grouped.tsv` 26 组 | 【确证】 |

- 证据：`elf_meta.json` [E-bece98cbd990]、`dynsym_named.tsv` [E-3282ae71750a]、`exports_defined.tsv` [E-34f2b4f60897]、`exports_grouped.tsv` [E-4a59a4e474b7]。
- 【确证】`DT_NEEDED` 关键业务依赖：`libfalcon.so`、`libjsapi_proxy.so`、`libquickjs.so`、`libJQuickBase.so`、`libyddal_business.so`、`libyddal_business_core.so`、`libyddal_adapter_core.so`、`libyddal_base.so`、`libyddal_base_core.so`、`libyddal_common_soundplayer.so`、`libyddal_common_soundrecord.so`、`libyddal_common_videoplayer.so`、`libyddal_db.so`、`libyocr.so`、`libYoudaoStitch.so`、`libmini-nmt.so`、`libmini-llm.so`、`libqwen2translate.so`、`libcurl.so.4`、`libcpr.so`、`libssl.so.1.1`、`libcrypto.so.1.1`、`libubus.so`、`libydhal_devices.so`、`libsqlite3.so.0` 等（全 66 项见 `elf_meta.json`）。
- 【确证】导出分组（`exports_grouped.tsv`，26 组）：`other_mangled` 885、`typeinfo` 698、`JQ` 459、`JSGlobalProxy` 178、`C_other` 80、`JSTelProxy` 65、`JSButtonEventModuleProxy` 56、`JSBlueToothProxy` 44、`JSystemInfoProxy` 32、`JSUserCenterCommonProxy` 28、`JSSoundPlayerProxy` 26、`JSWifiProxy` 26、`vtable` 24、`JSBrightnessProxy` 19、`JSLteProxy` 19、`JHeadSetInfoProxy` 18、`cpr` 18、`rapidjson` 18、`JSGsensornessProxy` 17、`JSLogManagerProxy` 13、`JSVolumenessProxy` 12、`YDALBASEAPI` 12、`JSHeadCameraProxy` 11、`JSStrUtilsProxy` 7、`C11FuncTask` 6、`JSHttpBridgeProxy` 5。
- 【推断】core 的 `DT_NEEDED` 含 `libfalcon.so`，而 `libfalcon.so` 的加载器用 dlopen 装载 jsapis 目录；静态形成「core→libfalcon」依赖边，实际装载由 libfalcon 发起（见 §7，未动态验证）。

## 2. 口径与复算

### 2.1 口径定义
- **JS*Proxy 类**：`_ZTV<len>JS<名>Proxy` 在 `.dynsym` 中出现；本库 16 个（另有 `JHeadSetInfoProxy` 不以 JS 开头，不计入）。【确证】
- **类成员名**：`_ZN<len><Class><len><member>E…` 的 Itanium 嵌套名第 2 段，按类去重，排除 ctor/dtor（C1/C2/C3/D0/D1/D2）。【确证】
- **JS 同步方法**：该成员存在 `…ER22JQFunctionCallbackInfo` 符号（注册模板 `JQFunctionTemplate::SetProtoMethod<Class>`）。【确证】
- **JS 异步方法**：该成员存在 `…ER19JQAsyncCallbackInfo` 符号（`SetProtoMethodAsync<Class>`）；本库 3 个：`JSGlobalProxy::getDirectorySize`、`JSGlobalProxy::httpGetOvermindConfig`、`JSHttpBridgeProxy::httpBridge`。【确证】
- **信号**：`on*` 成员函数且非 JQ 回调参数；类上可见 `JQObjectTemplate::Set<Class,…>` / `JQSignal::connect_member_magic<Class>` 模板符号。【确证】符号；【推断】具体 JS 事件语义。
- **生命周期**：`OnGCCollect`、`initObserver`（无参成员函数）。`OnGCCollect` 16 类全有；`initObserver` 12 类有（缺 JSHeadCameraProxy、JSHttpBridgeProxy、JSLogManagerProxy、JSStrUtilsProxy）。【确证】
- **其它**：非上述三类的成员（仅 JSGlobalProxy 13 项，见 §3）。【确证】

### 2.2 numbers.json 对照

| numbers 键 | 值 | 本卡复算 | 结果 |
|---|---:|---|---|
| `jsapi_core_classes` | 16 | 16 个 JS*Proxy vtable | 一致【确证】 |
| `jsapi_core_methods` | 493 | 16 类各自去重成员名之和 493（methods.json 0 差异） | 值一致；口径见 Proposal【确证】 |
| `jsapi_secondary_classes` | 10 | 10（以 JS 开头且有成员的 vtable 类；`JSProxy` 0 成员不计） | 一致【确证】 |
| `jsapi_secondary_methods` | 122 | 122（同法成员名之和） | 一致【确证】 |
| `l0_03_jsapi_proxy_classes` | 15 | 15 个类有同步 JQFunctionCallbackInfo 方法 | 一致（口径不同）【确证】 |
| `l0_08_js_wifi_proxy_items` | 21 | JSWifiProxy 21 | 一致【确证】 |
| `l0_08_js_bluetooth_proxy_items` | 39 | JSBlueToothProxy 39 | 一致【确证】 |
| `l0_08_js_lte_proxy_items` | 16 | JSLteProxy 16 | 一致【确证】 |

- 【确证】`sub_sys/methods.json` 的 `_system__libjsapi_export_core.so.classes`：16 类、493 名，与本卡逐类逐名比对 **0 差异**（`verify_report.json.methods_json.mismatches=[]`）。
- 【确证】本卡 493 的构成：`method` 297 + `method_async` 3 + `signal` 152 + `lifecycle` 28 + `other` 13 = 493。若只看 JQ 回调方法为 **300** 个；合并去重成员名 **448** 个。
- Proposal: numbers.json `jsapi_core_methods=493` 建议补注口径为「16 个 JS*Proxy 类各自去重成员名之和 = 297 同步方法 + 3 异步方法 + 152 信号 + 28 生命周期 + 13 其它；跨类合并去重名 448；JS 可调方法 300（297 同步 + 3 异步）」，值 493 不变，避免被读作「493 个 JS 可调方法」。
- Proposal: numbers.json `jsapi_core_classes=16` 的 note 可补「17 个 J*Proxy vtable 中另有 JHeadSetInfoProxy（13 成员，非 JS 前缀，不计入）」；`jsapi_secondary_methods=122` 同理宜注明是「类内去重成员名之和」。

## 3. 16 个 JS*Proxy 类逐类成员表（方法 / 信号 / 生命周期 / 其它）

> 成员名来自 `.dynsym`（`_ZN<len><Class><len><member>E…`，类内去重，排除 ctor/dtor）；「C++ 符号例」为该类一个成员函数的原始 mangled 符号（`core_members.tsv` 有 493 行全量符号/地址/大小）。同步/异步方法均列在「JS 方法」中，异步单独标注。表内计数与列表均为【确证】符号统计。

| 类 | 模块 | 总数 | 同步方法 | 异步 | 信号 | 生命周期 | 其它 | init 符号 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `JSGlobalProxy` | `global` | 172 | 119 | 2 | 36 | 2 | 13 | `global_module_init_jsapis` |
| `JSTelProxy` | `tel` | 60 | 37 | 0 | 21 | 2 | 0 | `tel_module_init_jsapis` |
| `JSButtonEventModuleProxy` | `buttonEvent` | 51 | 4 | 0 | 45 | 2 | 0 | `buttonEvent_module_init_jsapis` |
| `JSBlueToothProxy` | `bluetooth` | 39 | 20 | 0 | 17 | 2 | 0 | `bluetooth_module_init_jsapis` |
| `JSystemInfoProxy` | `systemInfo` | 29 | 26 | 0 | 1 | 2 | 0 | `systemInfo_module_init_jsapis` |
| `JSUserCenterCommonProxy` | `userCenterCommon` | 23 | 11 | 0 | 10 | 2 | 0 | `userCenterCommon_module_init_jsapis` |
| `JSSoundPlayerProxy` | `soundPlayer` | 21 | 12 | 0 | 7 | 2 | 0 | `sound_player_module_init_jsapis` |
| `JSWifiProxy` | `wifi` | 21 | 14 | 0 | 5 | 2 | 0 | `wifi_module_init_jsapis` |
| `JSLteProxy` | `lte` | 16 | 12 | 0 | 2 | 2 | 0 | `lte_module_init_jsapis` |
| `JSBrightnessProxy` | `brightness` | 14 | 8 | 0 | 4 | 2 | 0 | `brightness_module_init_jsapis` |
| `JSGsensornessProxy` | `gsensor` | 14 | 10 | 0 | 2 | 2 | 0 | `gsensor_module_init_jsapis` |
| `JSLogManagerProxy` | `logmanager` | 10 | 9 | 0 | 0 | 1 | 0 | `logmanager_module_init_jsapis` |
| `JSVolumenessProxy` | `volume` | 9 | 5 | 0 | 2 | 2 | 0 | `volume_module_init_jsapis` |
| `JSHeadCameraProxy` | `headCamera` | 8 | 7 | 0 | 0 | 1 | 0 | `headCamera_module_init_jsapis` |
| `JSStrUtilsProxy` | `yStrUtils` | 4 | 3 | 0 | 0 | 1 | 0 | `str_utils_module_init_jsapis` |
| `JSHttpBridgeProxy` | `httpbridge` | 2 | 0 | 1 | 0 | 1 | 0 | `httpbridge_module_init_jsapis` |

### JSGlobalProxy（172 成员）

- 【确证】模块 `global` → init `global_module_init_jsapis` → vtable `_ZTV13JSGlobalProxy`；同步方法 119、异步 2、信号 36、生命周期 2、其它 13。
- 【确证】JS 方法（119）：`addUseOcrAppId`、`asyncGetWordSpellVisible`、`broadcastTopPanelShowingStatus`、`captureAndSaveToPath`、`clearTextEditContent`、`closeBootLogo`、`closeIMApp`、`closeTextEdit`、`createDirectory`、`createFile`、`currentAppId`、`currentPageName`、`deleteUseOcrAppId`、`disableCapAndOcr`、`enableFalconStackManager`、`enbaleService`、`execShell`、`feedBackTranslator`、`feedBackVoiceAssistant`、`feedWatchdog`、`fileExists`、`getApolloDesktopStartupComplete`、`getBagMode`、`getBatteryInfoVisible`、`getBrightness`、`getCharType`、`getCloseScreenTime`、`getCurrentAssistantStep`、`getEnvValue`、`getHallDownState`、`getIsSetShaked`、`getLastAppId`、`getLiftScanConfig`、`getPlatform`、`getPreviousAppId`、`getRealMultiScan`、`getScreenState`、`getTopPanelShowing`、`getUseLLMStatus`、`getUseOcrAppIds`、`getWordSpellVisible`、`isAsrLocalEnabled`、`isHaveChinese`、`isLowMemoryPlatform`、`isOnline`、`isRestartScan`、`isSupportPin`、`isSurpportCamera`、`isSurpportSecondaryStartup`、`isSurpportVideo`、`isThirdParty`、`isUsingTestMode`、`keepScreenOn`、`md5sum`、`notifyHeadCameraViewStatus`、`powerOff`、`reboot`、`refreshHomePage`、`removeStartupScanFile`、`requestLteCardDetails`、`requestLteRealNameStatus`、`requestLteRealNameUrlCode`、`requestWorkaround`、`resetFactory`、`resetVerify`、`restartMiniapp`、`screenOnOff`、`sendApolloTextEditClosedSignal`、`sendCallAppPageShowing`、`sendDesktopStartupComplete`、`sendExitAppSignal`、`sendHomeStartSignal`、`sendImPanelVisbileChangedSignal`、`sendLangChangedSignal`、`sendSentencesFollowFinishedSignal`、`sendTextEditFinishedSignal`、`sendTextMemoryFinishedSignal`、`sendWifiConnectedOperateResult`、`sendWordsFollowFinishedSignal`、`setAloneScanMode`、`setBagMode`、`setBrightness`、`setCloseScreenTime`、`setCurrentAppId`、`setCurrentAssistantStep`、`setCurrentVerifyState`、`setHomeAppInitFinished`、`setHomeModeIconShow`、`setIsOpenScan`、`setIsRightHandMode`、`setLiftScanConfig`、`setMiniappCreateFinishFlag`、`setNavToAppId`、`setShaked`、`setShowImgScanMode`、`setTopPanelShowing`、`setUseLLM`、`showSystemDialog`、`showToast`、`showTrafficDialog`、`startAlmondMultiScan`、`startAlwaysScreenOn`、`startEggVerifyTriggered`、`startPermanentScreenOn`、`startScan`、`startSentencesFollow`、`startTextEdit`、`startTextMemory`、`startWordSpell`、`startWordsFollow`、`stopAlwaysScreenOn`、`stopPermanentScreenOn`、`stopVideoPlayer`、`textMemoryComplete`、`themeName`、`trafficDialogClicked`、`translate`、`unloginPageBackButtonTriggered`、`verifyLicense`。
- 【确证】异步方法（2，`JQAsyncCallbackInfo`）：`getDirectorySize`、`httpGetOvermindConfig`。
- 【确证】信号（36）：`onAIReadingOcrStop`、`onAncientPoemsOcrStop`、`onAnswerQuestionsOcrStop`、`onApolloScanWordResultChanged`、`onCloudNoteOcrStop`、`onContinueScan`、`onDirUploadReady`、`onInternetConnectChangedWifi`、`onIsMultiScanMode`、`onLianZiOcrStop`、`onLteStatusChanged`、`onMoreLearnOcrStop`、`onNotifyHeadSetDevicesList`、`onOcrComplete`、`onOcrResultChanged`、`onOcrStart`、`onOcrStop`、`onReciterOcrStop`、`onRequestFeedbackCallBack`、`onRequestResultCallBack`、`onScanAiTutorResultChanged`、`onScanArticleResultChanged`、`onScanChineseBookResult`、`onScanErrorChanged`、`onScanTextBookResult`、`onScanWordResultChanged`、`onScanning`、`onSecondaryStartupStatusChange`、`onShowNoResultText`、`onShowOcrImgResult`、`onStopContinueScan`、`onTestUrlFinded`、`onTranslateFinished`、`onTranslatorFeedBackCallback`、`onTranslatorOcrStop`、`onWizChatOcrStop`。
- 【确证】生命周期（2）：`OnGCCollect`、`initObserver`。
- 【确证】其它成员（13）：`addNewApp`(FUNC)、`asyncGetWordSpellVisibleUuid`(OBJECT)、`currentAppIdChanged`(FUNC)、`currentAssistantStep`(OBJECT)、`findFirstPidByName`(FUNC)、`followSentencesUuid`(OBJECT)、`followWordsUuid`(OBJECT)、`isApolloDesktopStartupComplete`(OBJECT)、`requestUIShowToast`(FUNC)、`requestUIShowToastPlus`(FUNC)、`showHeadSetDialog`(FUNC)、`textMemoryUuid`(OBJECT)、`topPanelIsShowing`(OBJECT)。
- 【确证】C++ 符号例：`_ZN13JSGlobalProxy14addUseOcrAppIdER22JQFunctionCallbackInfo`（0x85498，size 252）。

### JSTelProxy（60 成员）

- 【确证】模块 `tel` → init `tel_module_init_jsapis` → vtable `_ZTV10JSTelProxy`；同步方法 37、异步 0、信号 21、生命周期 2、其它 0。
- 【确证】JS 方法（37）：`answer`、`answerFirstCall`、`answerSecondCall`、`call`、`enterSimpin`、`getCallingWaitOpen`、`getDataFlow`、`getForwardAlwaysInfo`、`getForwardInBusyInfo`、`getForwardNoAnswerInfo`、`getForwardNoConnectInfo`、`getNetUse`、`getOtgMode`、`getSimState`、`getTelImei`、`getTelNetWorkType`、`getTelNumber`、`getTelProvider`、`getTelQual`、`getVolume`、`hangup`、`hangupFirstCall`、`hangupSecondCall`、`isInCalling`、`sendMessage`、`setCallingOpen`、`setCallingWaitOpen`、`setDataFlow`、`setForwardAlways`、`setForwardInBusy`、`setForwardNoAnswer`、`setForwardNoConnect`、`setOtgMode`、`setVolume`、`startTelQualTimer`、`stopTelQualTimer`、`vts`。
- 【确证】信号（21）：`onAnswerHangupState`、`onAnswerState`、`onCallForwardingInfo`、`onCallForwardingState`、`onCallState`、`onCallingWaitOpenState`、`onEnterPinState`、`onHangupState`、`onMessageSent`、`onNumberChanged`、`onProviderChanged`、`onQualChanged`、`onSimState`、`onTelInHangup`、`onTelInMessage`、`onTelInSecondCall`、`onTelIncall`、`onTelIsReady`、`onTelSimInfo`、`onTelSimInserted`、`onVtsState`。
- 【确证】生命周期（2）：`OnGCCollect`、`initObserver`。
- 【确证】C++ 符号例：`_ZN10JSTelProxy6answerER22JQFunctionCallbackInfo`（0xd5ce0，size 16）。

### JSButtonEventModuleProxy（51 成员）

- 【确证】模块 `buttonEvent` → init `buttonEvent_module_init_jsapis` → vtable `_ZTV24JSButtonEventModuleProxy`；同步方法 4、异步 0、信号 45、生命周期 2、其它 0。
- 【确证】JS 方法（4）：`emitBottomSwipeBackEvent`、`isHeadButtonPressed`、`setButtonEventReady`、`softButtonEvent`。
- 【确证】信号（45）：`onBackButtonClick`、`onBackButtonLongPress`、`onBackButtonPress`、`onBackButtonRelese`、`onBackDoubleClick`、`onEmitBottomSwipeBackEvent`、`onForwardButtonClick`、`onForwardButtonLongPress`、`onForwardButtonPress`、`onForwardButtonRelese`、`onForwardDoubleClick`、`onHallBottom`、`onHallTop`、`onHeadButtonPress`、`onHeadButtonRelese`、`onHeadCameraPreviewButtonClick`、`onHeadCameraPreviewButtonDoubleClick`、`onHeadCameraPreviewButtonPress`、`onHeadCameraPreviewButtonRelease`、`onHomeButtonClick`、`onHomeButtonLongPress`、`onHomeButtonPress`、`onHomeButtonRelese`、`onHomeDoubleClick`、`onPlayButtonClick`、`onPlayButtonLongPress`、`onPlayButtonPress`、`onPlayButtonRelese`、`onPlayDoubleClick`、`onPowerButtonClick`、`onPowerButtonLongPress`、`onPowerButtonPress`、`onPowerButtonRelese`、`onPowerDoubleClick`、`onRotaryTurn`、`onVolumeDownButtonClick`、`onVolumeDownButtonLongPress`、`onVolumeDownButtonPress`、`onVolumeDownButtonRelese`、`onVolumeDownDoubleClick`、`onVolumeUpButtonClick`、`onVolumeUpButtonLongPress`、`onVolumeUpButtonPress`、`onVolumeUpButtonRelese`、`onVolumeUpDoubleClick`。
- 【确证】生命周期（2）：`OnGCCollect`、`initObserver`。
- 【确证】C++ 符号例：`_ZN24JSButtonEventModuleProxy24emitBottomSwipeBackEventER22JQFunctionCallbackInfo`（0xc2784，size 20）。

### JSBlueToothProxy（39 成员）

- 【确证】模块 `bluetooth` → init `bluetooth_module_init_jsapis` → vtable `_ZTV16JSBlueToothProxy`；同步方法 20、异步 0、信号 17、生命周期 2、其它 0。
- 【确证】JS 方法（20）：`bleClose`、`bleDisconnect`、`bleOpen`、`bleWrite`、`btGetBattery`、`btGetColor`、`btGetInfo`、`btStatus`、`checkDoing`、`close`、`connect`、`disconnect`、`isBleOpen`、`isBtOpen`、`isConnectBle`、`isConnected`、`open`、`remove`、`scanStart`、`scanStop`。
- 【确证】信号（17）：`onBluetoothA2dpVolumeChanged`、`onBluetoothBleStatusChanged`、`onBluetoothBleSwitchChanged`、`onBluetoothColorChanged`、`onBluetoothConnectStatusChanged`、`onBluetoothDeviceListChanged`、`onBluetoothHfpBatteryChanged`、`onBluetoothInitStatusChanged`、`onBluetoothPairedListChanged`、`onBluetoothScanChanged`、`onBluetoothSwitchChanged`、`onBtErrorSend`、`onBvraWakeUp`、`onConnectDevice`、`onDisconnectBleDevice`、`onDisconnectDevice`、`onRemoveDevice`。
- 【确证】生命周期（2）：`OnGCCollect`、`initObserver`。
- 【确证】C++ 符号例：`_ZN16JSBlueToothProxy8bleCloseER22JQFunctionCallbackInfo`（0xbb43c，size 36）。

### JSystemInfoProxy（29 成员）

- 【确证】模块 `systemInfo` → init `systemInfo_module_init_jsapis` → vtable `_ZTV16JSystemInfoProxy`；同步方法 26、异步 0、信号 1、生命周期 2、其它 0。
- 【确证】JS 方法（26）：`closeBootLogo`、`feedWatchdog`、`getAdbEnable`、`getAvailableSpace`、`getCommonParams`、`getCompanyMainBody`、`getDeviceName`、`getDeviceSKUInfo`、`getDeviceType`、`getHandedness`、`getMacInfo`、`getNetCodeId`、`getSKU`、`getSKUCfg`、`getSKUSerial`、`getSNInfo`、`getShakeControlScanModeEnabled`、`getStorageInfo`、`getSwitchScanModeEnabled`、`getSystemFlashSize`、`getSystemTime`、`getUUIDInfo`、`getVersion`、`setAdbEnable`、`setHandedness`、`updateCurrentSystemTime`。
- 【确证】信号（1）：`onSystemTimeChange`。
- 【确证】生命周期（2）：`OnGCCollect`、`initObserver`。
- 【确证】C++ 符号例：`_ZN16JSystemInfoProxy13closeBootLogoER22JQFunctionCallbackInfo`（0xd2e58，size 68）。

### JSUserCenterCommonProxy（23 成员）

- 【确证】模块 `userCenterCommon` → init `userCenterCommon_module_init_jsapis` → vtable `_ZTV23JSUserCenterCommonProxy`；同步方法 11、异步 0、信号 10、生命周期 2、其它 0。
- 【确证】JS 方法（11）：`isLogin`、`logout`、`queryUserInfo`、`userAvatarPath`、`userGender`、`userGradeKey`、`userGradeName`、`userId`、`userIdentity`、`userName`、`userTag`。
- 【确证】信号（10）：`onIsLoginChanged`、`onStatusChanged`、`onUserAvatarPathChanged`、`onUserGenderChanged`、`onUserGradeKeyChanged`、`onUserGradeNameChanged`、`onUserIdChanged`、`onUserIdentityChanged`、`onUserNameChanged`、`onUserTagChanged`。
- 【确证】生命周期（2）：`OnGCCollect`、`initObserver`。
- 【确证】C++ 符号例：`_ZN23JSUserCenterCommonProxy7isLoginER22JQFunctionCallbackInfo`（0xe3fb4，size 104）。

### JSSoundPlayerProxy（21 成员）

- 【确证】模块 `soundPlayer` → init `sound_player_module_init_jsapis` → vtable `_ZTV18JSSoundPlayerProxy`；同步方法 12、异步 0、信号 7、生命周期 2、其它 0。
- 【确证】JS 方法（12）：`play`、`playBase64`、`playFile`、`playMediaSection`、`playOnlineAudio`、`playOnlineAudioByMoreTransApp`、`playStreamTts`、`playTts`、`quickStop`、`setPlayTTSParam`、`stop`、`switchTtsAutoPronType`。
- 【确证】信号（7）：`onMediaDurationChange`、`onMediaPlayEndChange`、`onMediaPlayEndChangeEx`、`onMediaPositionChange`、`onMediaProgressChange`、`onTtsDataStarted`、`onTtsError`。
- 【确证】生命周期（2）：`OnGCCollect`、`initObserver`。
- 【确证】C++ 符号例：`_ZN18JSSoundPlayerProxy4playER22JQFunctionCallbackInfo`（0xb1fc8，size 648）。

### JSWifiProxy（21 成员）

- 【确证】模块 `wifi` → init `wifi_module_init_jsapis` → vtable `_ZTV11JSWifiProxy`；同步方法 14、异步 0、信号 5、生命周期 2、其它 0。
- 【确证】JS 方法（14）：`close`、`connect`、`disconnect`、`getIP`、`getState`、`getWifiQual`、`isConnected`、`isOpen`、`onGetWifiPassWd`、`open`、`scan`、`startWifiQualTimer`、`stopWifiQualTimer`、`wifiPageBackButtonClicked`。
- 【确证】信号（5）：`onInternetConnectChanged`、`onWifiListChanged`、`onWifiQualChanged`、`onWifiScanError`、`onWifiStatusChanged`。
- 【确证】生命周期（2）：`OnGCCollect`、`initObserver`。
- 【确证】C++ 符号例：`_ZN11JSWifiProxy5closeER22JQFunctionCallbackInfo`（0xe0268，size 36）。

### JSLteProxy（16 成员）

- 【确证】模块 `lte` → init `lte_module_init_jsapis` → vtable `_ZTV10JSLteProxy`；同步方法 12、异步 0、信号 2、生命周期 2、其它 0。
- 【确证】JS 方法（12）：`close`、`entryAirplaneMode`、`exitAirplaneMode`、`getIccid`、`getLteImei`、`getLteProvider`、`getLteQual`、`getRevision`、`getStatus`、`open`、`startLteQualTimer`、`stopLteQualTimer`。
- 【确证】信号（2）：`onLteQualChanged`、`onLteStatusChanged`。
- 【确证】生命周期（2）：`OnGCCollect`、`initObserver`。
- 【确证】C++ 符号例：`_ZN10JSLteProxy5closeER22JQFunctionCallbackInfo`（0xd17c0，size 16）。

### JSBrightnessProxy（14 成员）

- 【确证】模块 `brightness` → init `brightness_module_init_jsapis` → vtable `_ZTV17JSBrightnessProxy`；同步方法 8、异步 0、信号 4、生命周期 2、其它 0。
- 【确证】JS 方法（8）：`getBrightness`、`getScreenState`、`getTpUpdateStatus`、`keepScreenOn`、`screenOnOff`、`setBrightness`、`startAlwaysScreenOn`、`stopAlwaysScreenOn`。
- 【确证】信号（4）：`onBrightnessChange`、`onBrightnessValueChanged`、`onScreenStatusChanged`、`onTpUpdateResult`。
- 【确证】生命周期（2）：`OnGCCollect`、`initObserver`。
- 【确证】C++ 符号例：`_ZN17JSBrightnessProxy13getBrightnessER22JQFunctionCallbackInfo`（0xc0218，size 68）。

### JSGsensornessProxy（14 成员）

- 【确证】模块 `gsensor` → init `gsensor_module_init_jsapis` → vtable `_ZTV18JSGsensornessProxy`；同步方法 10、异步 0、信号 2、生命周期 2、其它 0。
- 【确证】JS 方法（10）：`businessStartTest`、`reportDisable`、`reportEnable`、`reportGetAngle`、`setCurrentPage`、`setShakeStatus`、`startTest`、`stopTest`、`wakeupDisable`、`wakeupEnable`。
- 【确证】信号（2）：`onOrientRes`、`onShakeRes`。
- 【确证】生命周期（2）：`OnGCCollect`、`initObserver`。
- 【确证】C++ 符号例：`_ZN18JSGsensornessProxy17businessStartTestER22JQFunctionCallbackInfo`（0xc90c4，size 20）。

### JSLogManagerProxy（10 成员）

- 【确证】模块 `logmanager` → init `logmanager_module_init_jsapis` → vtable `_ZTV17JSLogManagerProxy`；同步方法 9、异步 0、信号 0、生命周期 1、其它 0。
- 【确证】JS 方法（9）：`addClock`、`addClockToPrint`、`clearReport`、`getCurAppIdPageName`、`logSpy`、`printReport`、`uploadStartupLog`、`writeErrorLog`、`writeToFile`。
- 【确证】信号（0）：无。
- 【确证】生命周期（1）：`OnGCCollect`。
- 【确证】C++ 符号例：`_ZN17JSLogManagerProxy8addClockER22JQFunctionCallbackInfo`（0xb0e4c，size 256）。

### JSVolumenessProxy（9 成员）

- 【确证】模块 `volume` → init `volume_module_init_jsapis` → vtable `_ZTV17JSVolumenessProxy`；同步方法 5、异步 0、信号 2、生命周期 2、其它 0。
- 【确证】JS 方法（5）：`getCurrentShowPage`、`getVolume`、`setVolume`、`startVolumeThread`、`stopVolumeThread`。
- 【确证】信号（2）：`onNotifyVolumeValue`、`onVolumeChange`。
- 【确证】生命周期（2）：`OnGCCollect`、`initObserver`。
- 【确证】C++ 符号例：`_ZN17JSVolumenessProxy18getCurrentShowPageER22JQFunctionCallbackInfo`（0xde890，size 260）。

### JSHeadCameraProxy（8 成员）

- 【确证】模块 `headCamera` → init `headCamera_module_init_jsapis` → vtable `_ZTV17JSHeadCameraProxy`；同步方法 7、异步 0、信号 0、生命周期 1、其它 0。
- 【确证】JS 方法（7）：`controlCameraPreview`、`getOIDHeight`、`getOIDWidth`、`releaseImageDataBuffer`、`setImageDataBuffer`、`startCaptureHeadCamera`、`stopCaptureHeadCamera`。
- 【确证】信号（0）：无。
- 【确证】生命周期（1）：`OnGCCollect`。
- 【确证】C++ 符号例：`_ZN17JSHeadCameraProxy20controlCameraPreviewER22JQFunctionCallbackInfo`（0xabac0，size 68）。

### JSStrUtilsProxy（4 成员）

- 【确证】模块 `yStrUtils` → init `str_utils_module_init_jsapis` → vtable `_ZTV15JSStrUtilsProxy`；同步方法 3、异步 0、信号 0、生命周期 1、其它 0。
- 【确证】JS 方法（3）：`createUuid`、`guessTextLanguage`、`trimPunctuation`。
- 【确证】信号（0）：无。
- 【确证】生命周期（1）：`OnGCCollect`。
- 【确证】C++ 符号例：`_ZN15JSStrUtilsProxy10createUuidER22JQFunctionCallbackInfo`（0xe8730，size 132）。

### JSHttpBridgeProxy（2 成员）

- 【确证】模块 `httpbridge` → init `httpbridge_module_init_jsapis` → vtable `_ZTV17JSHttpBridgeProxy`；同步方法 0、异步 1、信号 0、生命周期 1、其它 0。
- 【确证】JS 方法（0）：无。
- 【确证】异步方法（1，`JQAsyncCallbackInfo`）：`httpBridge`。
- 【确证】信号（0）：无。
- 【确证】生命周期（1）：`OnGCCollect`。
- 【确证】C++ 符号例：`_ZN17JSHttpBridgeProxy10httpBridgeER19JQAsyncCallbackInfo`（0xae578，size 8124）。

## 4. 模块名 → 类 → C++ 符号映射

> 映射行来自 `module_map.tsv` [E-b258c1f7a568]。模块字面量、init 符号、vtable、类名四者在二进制中均【确证】存在；**字面量↔类的绑定**证据分级：`global`/`headCamera`/`systemInfo` 在 init 包装函数反汇编中直接引用该字面量（【确证】）；`soundPlayer`/`brightness`/`wifi`/`bluetooth`/`lte` 另见前序卡 L0-06/L0-03/L0-08（【确证】）；其余为命名+共现推断（【推断】）。

| 模块字面量 | 类 | init 符号 | vtable | 成员数 | 计入 16 | 绑定置信 |
|---|---|---|---|---:|---|---|
| `global` | `JSGlobalProxy` | `global_module_init_jsapis` | `_ZTV13JSGlobalProxy` | 172 | True | 确证（init 反汇编） |
| `headCamera` | `JSHeadCameraProxy` | `headCamera_module_init_jsapis` | `_ZTV17JSHeadCameraProxy` | 8 | True | 确证（init 反汇编） |
| `httpbridge` | `JSHttpBridgeProxy` | `httpbridge_module_init_jsapis` | `_ZTV17JSHttpBridgeProxy` | 2 | True | 推断（命名+共现） |
| `logmanager` | `JSLogManagerProxy` | `logmanager_module_init_jsapis` | `_ZTV17JSLogManagerProxy` | 10 | True | 推断（命名+共现） |
| `soundPlayer` | `JSSoundPlayerProxy` | `sound_player_module_init_jsapis` | `_ZTV18JSSoundPlayerProxy` | 21 | True | 确证（L0-06） |
| `bluetooth` | `JSBlueToothProxy` | `bluetooth_module_init_jsapis` | `_ZTV16JSBlueToothProxy` | 39 | True | 确证（L0-08） |
| `brightness` | `JSBrightnessProxy` | `brightness_module_init_jsapis` | `_ZTV17JSBrightnessProxy` | 14 | True | 确证（L0-03） |
| `buttonEvent` | `JSButtonEventModuleProxy` | `buttonEvent_module_init_jsapis` | `_ZTV24JSButtonEventModuleProxy` | 51 | True | 推断（命名+共现） |
| `gsensor` | `JSGsensornessProxy` | `gsensor_module_init_jsapis` | `_ZTV18JSGsensornessProxy` | 14 | True | 推断（命名+共现） |
| `lte` | `JSLteProxy` | `lte_module_init_jsapis` | `_ZTV10JSLteProxy` | 16 | True | 确证（L0-08） |
| `systemInfo` | `JSystemInfoProxy` | `systemInfo_module_init_jsapis` | `_ZTV16JSystemInfoProxy` | 29 | True | 确证（init 反汇编） |
| `tel` | `JSTelProxy` | `tel_module_init_jsapis` | `_ZTV10JSTelProxy` | 60 | True | 推断（命名+共现） |
| `volume` | `JSVolumenessProxy` | `volume_module_init_jsapis` | `_ZTV17JSVolumenessProxy` | 9 | True | 推断（命名+共现） |
| `wifi` | `JSWifiProxy` | `wifi_module_init_jsapis` | `_ZTV11JSWifiProxy` | 21 | True | 确证（L0-08） |
| `userCenterCommon` | `JSUserCenterCommonProxy` | `userCenterCommon_module_init_jsapis` | `_ZTV23JSUserCenterCommonProxy` | 23 | True | 推断（命名+共现） |
| `yStrUtils` | `JSStrUtilsProxy` | `str_utils_module_init_jsapis` | `_ZTV15JSStrUtilsProxy` | 4 | True | 推断（命名+共现） |
| `headSetInfo` | `JHeadSetInfoProxy` | `headSetInfo_module_init_jsapis` | `_ZTV17JHeadSetInfoProxy` | 13 | False | 推断（命名+共现） |

- 【确证】17 个 `*_module_init_jsapis` 符号（含 `headSetInfo_module_init_jsapis`），加 `custom_init_jsapis`/`custom_init_jsapi_core`；全部为已定义导出符号。[E-bece98cbd990][E-7b35bcb09f1f]
- 【确证】init 包装函数反汇编（capstone）：`global_module_init_jsapis` @0x861d0（36 B）→ `FT::InitFeature` + 尾调 `registerCModuleLoader`，引用串 `global`；`headCamera_module_init_jsapis` @0xab434（20 B）→ 尾调 `registerCModuleLoader`，引用串 `headCamera`；`systemInfo_module_init_jsapis` @0xd3144（48 B）→ `YLog_print` + 尾调 `registerCModuleLoader`，引用串 `systemInfo`。[E-8b9fcd748b7e]
- 【推断】其余模块 init 包装函数同样以模块字面量为参数调用 `registerCModuleLoader`（小函数形态与上三者一致，但未逐个反汇编）。

## 5. 注册、信号与成员形态（C++ 符号证据）

- 【确证】同步方法注册模板：`_ZN18JQFunctionTemplate14SetProtoMethodI<len><Class>EE…`；异步方法注册模板：`_ZN18JQFunctionTemplate19SetProtoMethodAsyncI<len><Class>EE…`。`core_classes.tsv` 给出每类模板符号计数：15 个类各 5 个 `SetProtoMethod` 模板符号，`JSHttpBridgeProxy` 无同步模板、有 4 个 `SetProtoMethodAsync` 模板符号。[E-e47bbd1012d8]
- 【确证】信号注册模板：`_ZN16JQObjectTemplate3SetI<len><Class>…`（每类 `tpl_set_syms` 0–46）与 `JQSignal::connect_member_magicI<len><Class>…`（`connect_member_syms` 0–44）；无信号的类为 `JSLogManagerProxy`、`JSHeadCameraProxy`、`JSStrUtilsProxy`、`JSHttpBridgeProxy`（tpl_set=0）。[E-e47bbd1012d8]
- 【确证】`JSHttpBridgeProxy` 独有异步形态：唯一方法 `httpBridge(JQAsyncCallbackInfo&)`（`_ZN17JSHttpBridgeProxy10httpBridgeER19JQAsyncCallbackInfo`，0xae578，size 8,124），由 `SetProtoMethodAsync` 注册；该类无同步方法、无信号、只有 `OnGCCollect`，共 2 成员。这解释了 L0-03「带 JQFunctionCallbackInfo 方法的类计数=15」与本卡 16 类的差异。[E-a4a1aad3cbca][E-e47bbd1012d8]
- 【确证】JSGlobalProxy 的 13 个 `other` 成员：6 个 FUNC helper（`addNewApp`、`currentAppIdChanged`、`findFirstPidByName`、`requestUIShowToast`、`requestUIShowToastPlus`、`showHeadSetDialog`）+ 7 个 OBJECT 数据成员（`asyncGetWordSpellVisibleUuid`、`currentAssistantStep`、`followSentencesUuid`、`followWordsUuid`、`isApolloDesktopStartupComplete`、`textMemoryUuid`、`topPanelIsShowing`）；均非 JQ 回调签名，是否暴露 JS 未知（【未知】）。[E-57927be13c54][E-a4a1aad3cbca]
- 【确证】参数校验字符串 78 条（`strings_validation.txt`），例如 `controlCameraPreview should be bool`、`isConnected should be boolean`、`guess text should be string`、`JSBlueToothProxy::connect mac should be string`、`getCharType input should be string`、`addUseOcrAppId should be string`、`content should be json string`。[E-8366cc7ffa16]
- 【确证】模块/容器字符串（`strings_modules.txt`）：17 个模块字面量与 init 名；容器/mutex 串 `_brightness_proxys`、`_lte_proxys`、`_tel_proxys`、`_wifi_proxys`；`custom_init_jsapis: core`、`custom_init_jsapi_core`。均为二进制内 NUL 结尾可打印串（已剔除含路径的串）。[E-7b35bcb09f1f]
- 【推断】调用约定（从 8 个方法反汇编摘录可见）：方法入参经 `JQFunctionCallbackInfo` 取值（`JQNumber::getInt32`、`JQString::_convert` 等），类型不符走 `JQReturnValue::ThrowTypeError`，结果经 `JQReturnValue::Set` 返回；日志经 `YLog_print`/`YLogger`。[E-8b9fcd748b7e]

## 6. 关键调用链（capstone 反汇编摘录）

> 脚本 `disasm_core_excerpt.py` 在服务器上用 capstone 5.0.7 解码 core 的 `.text`，把 `BL/B` 目标解析到已定义符号或 PLT 重定位符号。BL/B 目标为【确证】；字符串配对的 ADRP+ADD 是启发式，仅作线索（见 `disasm_excerpt.txt` 头部说明）。

| JS 方法（mangled） | 地址/大小 | 直接调用目标（节选） | 置信 |
|---|---|---|---|
| `JSSystemInfoProxy::setAdbEnable` `_ZN16JSystemInfoProxy12setAdbEnableER22JQFunctionCallbackInfo` | 0xd3054 / 240 B | `BL JQNumber::getInt32` → `BL YDALAPI::YSystemInfoModule::Instance` → `BL YDALAPI::YSystemInfoModule::setAdbEnable(int)` → `BL JQReturnValue::Set(int)` | 【确证】直接调用 |
| `JSSystemInfoProxy::getAdbEnable` `_ZN16JSystemInfoProxy12getAdbEnableER22JQFunctionCallbackInfo` | 0xd2de8 / 44 B | `BL YSystemInfoModule::Instance` → `BL YSystemInfoModule::getAdbEnable()` → 尾 `JQReturnValue::Set(bool)` | 【确证】 |
| `JSBrightnessProxy::setBrightness` `_ZN17JSBrightnessProxy13setBrightnessER22JQFunctionCallbackInfo` | 0xc02a0 / 256 B | `BL JQNumber::getInt32` → `BL YDALAPI::YBrightnessModule::Instance` → `BL YDALAPI::YBrightnessModule::setBrightness(int)` | 【确证】 |
| `JSSoundPlayerProxy::play` `_ZN18JSSoundPlayerProxy4playER22JQFunctionCallbackInfo` | 0xb1fc8 / 648 B | `BL YDALAPI::YSoundPlayerModule::Instance` → `BL YDALAPI::YSoundPlayerModule::play(std::string const&, std::string const&, std::string const&, int)` | 【确证】 |
| `JSWifiProxy::open` `_ZN11JSWifiProxy4openER22JQFunctionCallbackInfo` | 0xe08f0 / 204 B | `BL YDALAPI::YWifiModule::Instance` → 尾 `YWifiModule::open()` | 【确证】 |
| `JSWifiProxy::scan` `_ZN11JSWifiProxy4scanER22JQFunctionCallbackInfo` | 0xe028c / 36 B | `BL YLog_print` → `BL YWifiModule::Instance` → 尾 `YWifiModule::scan()` | 【确证】 |
| `JSStrUtilsProxy::guessTextLanguage` `_ZN15JSStrUtilsProxy17guessTextLanguageER22JQFunctionCallbackInfo` | 0xe8918 / 308 B | `BL JQString::_convert` → `BL YDALBASEAPI::StrUtils::guessTextLang(std::string const&)` | 【确证】 |

- 【确证】`custom_init_jsapis` @0xb080c（4 B）：`b custom_init_jsapi_core@plt`；`custom_init_jsapi_core` @0xb0534（728 B，45 个调用目标）顺序 `BL` 17 个模块 init：`wifi`、`lte`、`tel`、`bluetooth`、`brightness`、`volume`、`buttonEvent`、`systemInfo`、`global`、`sound_player`、`headSetInfo`、`logmanager`、`gsensor`、`userCenterCommon`、`str_utils`、`httpbridge`，并在 0xb0774 尾调 `headCamera_module_init_jsapis`。[E-8b9fcd748b7e]
- 【推断】上层调用链（静态符号 + 前序卡）：`JS*Proxy` → `YDALAPI::Y*Module`（本卡 BL 证据）→ `YADAPTERAPI::*` / `YDALCOMMONAPI::*` → `libydhal_*` / daemon → 硬件。亮度/屏幕见 L0-03、摄像头见 L0-04、音频见 L0-06、无线/LTE 见 L0-08、ADB 见 L1-05（C-023：ADB 方法属 JSSystemInfoProxy，不属 JSGlobalProxy）。
- 【确证】core 的未定义导入符号中，SoundPlayer 一组均为 `YDALAPI::YSoundPlayerModule::*`（`play/playFile/playBase64/playStreamTts/playTts/playOnlineAudio/playOnlineAudioByMoreTransApp/playMediaSection/quickStop/stop/setPlayTTSParam/switchTtsAutoPronType` 等），未直接导入 `YDALCOMMONAPI::YSoundPlayerInterface`；L0-06 的 `YSoundPlayerInterface` 属更下游一层（本卡只证到 `YDALAPI::YSoundPlayerModule::play`）。[E-3282ae71750a][E-8b9fcd748b7e]
- 【未知】未反汇编全部 300 个方法，也未验证 `JSSystemInfoProxy::setAdbEnable` 的下游 sysfs 写入与权限边界；仅确认直接调用到 `YSystemInfoModule::setAdbEnable(int)`。

## 7. 反向依赖与加载链

### 7.1 全 rootfs 引用扫描
- 扫描条件：服务器 `rootfs_x` 只读遍历，共 4,013 文件 / 1,068 ELF（>40 MiB 或不可读文件跳过）；检索字节串 `libjsapi_export_core`、`custom_init_jsapis`、`global_module_init_jsapis`，并解析 ELF `DT_NEEDED`。[E-44125d325925]

| 文件（相对 rootfs_x） | 大小 | sha256[:16] | e_machine | DT_NEEDED 含 core | 命中字节串 |
|---|---:|---|---|---|---|
| `etc/miniapp/jsapis/libjsapi_export_core.so` | 1,210,280 | `88ed844a911d7c0b` | 183 | 否 | `libjsapi_export_core`, `custom_init_jsapis`, `global_module_init_jsapis` |
| `oem/secondary/etc/miniapp/jsapis/libjsapi_export.so` | 575,416 | `ad52c12f83c15a07` | 183 | **是** | `libjsapi_export_core`, `custom_init_jsapis` |
| `usr/lib/libfalcon.so` | 10,559,696 | `96f5b1f99c4c69ed` | 183 | 否 | `custom_init_jsapis` |

- 【确证】`usr/bin/miniapp` 的 `DT_NEEDED` 含 `libfalcon.so`、`libjsapi_proxy.so`、`libquickjs.so`、`libJQuickBase.so` 等，**不含** `libjsapi_export_core.so`；`usr/lib/libjsapi_proxy.so` 存在。[E-7664d9f0eac0]
- 【确证】`usr/lib/libfalcon.so` 的 `.dynsym` 含 `_ZN6JQuick20__load_custom_jsapisEPKc`；字符串含 `Falcon __load_custom_jsapis`、`/etc/miniapp/jsapis`、`libjsapi_`、`libjsapi_proxy.so`、`custom_init_jsapis`、`custom_init_jsapis before`/`after`、`ERROR:%s:dlsym in custom_init_jsapis`、`PrivateJSApiEntry::init do load jsapis`、`PrivateJSApiEntry::deinit do unload jsapis`。[E-7664d9f0eac0]
- 【推断】加载顺序：`miniapp` → `libfalcon` → `PrivateJSApiEntry::init`/`JQuick::__load_custom_jsapis` 扫描 jsapis 目录（`libjsapi_` 前缀）→ dlopen → dlsym `custom_init_jsapis` → `custom_init_jsapi_core` → 17 个模块 init。实际 dlopen 了哪些 .so、顺序、失败回退未动态验证。
- 【推断】`libjsapi_export.so`（次级库）DT_NEEDED 直接依赖 core，因此加载次级库也会带入 core；但 core 的 `custom_init_jsapis` 是否需要单独 dlopen 才被调用，未见运行证据。

## 8. 版本差异：core 与 secondary

| 项 | core | secondary |
|---|---|---|
| 路径 | `etc/miniapp/jsapis/libjsapi_export_core.so` | `oem/secondary/etc/miniapp/jsapis/libjsapi_export.so` |
| 大小 | 1,210,280 B | 575,416 B |
| sha256 | `88ed844a911d7c0b318808fb6109fd8159563ebfba36978ecab678167c572535` | `ad52c12f83c15a077e3f2521432b0d11d41aed4c2c78d2c008f24ca43cc7a4fb` |
| JS*Proxy 类数（有成员） | 16 | 10 |
| 类内去重成员名之和 | 493 | 122 |
| 与对方类名交集 | — | 0 |
| DT_NEEDED core | — | 是 |

- 【确证】secondary 的 10 个类与成员数（同法提取，`secondary_classes.tsv`）：`JSCVPlayerProxy` 19、`JSCameraProxy` 8、`JSOtaProxy` 25、`JSPinnessProxy` 4、`JSProxyVHuman` 10、`JSResourceProxy` 9、`JSStreamTTSProxy` 7、`JSUploadAppLogProxy` 13、`JSVideoPlayerProxy` 15、`JScreenCastProxy` 12；合计 122，与 numbers `jsapi_secondary_classes=10`/`jsapi_secondary_methods=122` 一致。另有 `JSProxy` 基类 vtable 但 0 成员，不计入；`JSProxyVHuman` 类名不以 Proxy 结尾但以 JS 开头且有 10 成员，已计入。[E-52d71f0ba220][E-57927be13c54]
- 【确证】core 16 类与 secondary 10 类无任一相同类名：两库按功能拆分为「系统/硬件/全局」（core）与「播放/OTA/资源/上传等」（secondary），未发现同名类实现重叠。
- 【推断】该拆分意味着 app 调用 core 与 secondary 的入口集合互斥；具体 secondary 类的模块映射与调用链归 L4-02。
- 交叉引用：libfalcon 的 261 项 JS API/组件表（L3-01）与本卡 493 成员不是同一口径——前者是 falcon 框架注册的 JS 环境/组件/Canvas/jq API，后者是 `libjsapi_export_core.so` 的 C++ 类成员。

## 9. 与 apps 的使用面（词法命中，非运行态）

- 方法：服务器只读扫描两处 presetpkgs 目录共 **39 个 `.amr`**（`etc/miniapp/resources/presetpkgs` 2 个 + `oem/secondary/etc/miniapp/resources/presetpkgs` 37 个）；对 zip 内 **2,020 个 `.js.bin`** 解压后提取标识符 token，匹配 16 类的「类内唯一、长度 ≥8 的同步/异步方法名」与模块字面量。命中只说明 token 出现，不证明调用。[E-bfff0858d2b3]
- 【确证】38/39 个包至少命中 1 个 core 方法名；唯一 0 命中为 `oem/secondary/.../8001670668055425.amr`（录音服务，4 个 js.bin）。

| 类 | 命中包数（/39） |
|---|---:|
| `JSGlobalProxy` | 37 |
| `JSUserCenterCommonProxy` | 21 |
| `JSSoundPlayerProxy` | 20 |
| `JSystemInfoProxy` | 17 |
| `JSTelProxy` | 14 |
| `JSHttpBridgeProxy` | 9 |
| `JSBlueToothProxy` | 7 |
| `JSWifiProxy` | 7 |
| `JSGsensornessProxy` | 6 |
| `JSStrUtilsProxy` | 5 |
| `JSLogManagerProxy` | 4 |
| `JSVolumenessProxy` | 4 |
| `JSButtonEventModuleProxy` | 3 |
| `JSLteProxy` | 3 |
| `JSBrightnessProxy` | 1 |
| `JSHeadCameraProxy` | 1 |

| 模块字面量 | 命中包数（/39） | 备注 |
|---|---:|---|
| `logmanager` | 35 | token 命中 |
| `wifi` | 32 | token 命中 |
| `buttonEvent` | 25 | token 命中 |
| `soundPlayer` | 25 | token 命中 |
| `brightness` | 18 | token 命中 |
| `systemInfo` | 17 | token 命中 |
| `volume` | 15 | token 命中 |
| `bluetooth` | 10 | token 命中 |
| `global` | 7 | token 命中；常见词有噪声 |
| `httpbridge` | 6 | token 命中 |
| `userCenterCommon` | 6 | token 命中 |
| `gsensor` | 5 | token 命中 |
| `yStrUtils` | 2 | token 命中 |
| `headCamera` | 0 | 字面量未命中（方法名仍有命中） |
| `lte` | 0 | 字面量未命中（方法名仍有命中） |
| `tel` | 0 | 字面量未命中（方法名仍有命中） |

- 【确证】典型包命中（详见 `app_core_usage.txt` 每行）：`8080222437664451` 命中 52 个方法名（含 JSGlobalProxy/JSBlueTooth/ButtonEvent/LogManager/Lte/Tel/SystemInfo 等）；`8080252464522508` 命中 41 个；`8080222501178405` 命中 28 个（含 JSLteProxy `getLteProvider/getLteQual/getStatus`）；`8080282263329158` 命中 24 个（含 `JSystemInfoProxy:setAdbEnable` 与 `JSGlobalProxy:powerOff`）；`8080282888534774` 命中 23 个（含 `JSBrightnessProxy:getTpUpdateStatus`）。
- 【确证】设备相关命中样例：`8001699004677776`（AI拍照）含 `JSHeadCameraProxy:releaseImageDataBuffer`；`8001736586947101` 含 `JSBlueToothProxy:btGetBattery,btGetColor,btGetInfo,isBtOpen,scanStart`；`8001735023580768`（拍照朗读）含 `JSHttpBridgeProxy:httpBridge`、`JSSoundPlayerProxy:playBase64`、`JSStrUtilsProxy:trimPunctuation`；`8080272425914438`（设置）含 `JSSystemInfoProxy:getAdbEnable,setAdbEnable`；`8080282263329158` 含 `JSystemInfoProxy:setAdbEnable`。
- 【推断】`setAdbEnable/getAdbEnable` 在 3 个预设 app 的 js.bin 中作为标识符出现（`8080222437664451` 含 `getAdbEnable`；`8080272425914438` 含两者；`8080282263329158` 含 `setAdbEnable`），说明 JS 侧存在触达 ADB 开关的代码路径；是否被调用、是否有权限/开关门槛，【未知】。
- 【未知】未反编译 QuickJS 字节码做调用图；未排除 app 自身同名属性/字符串造成的假阳性；模块字面量 `wifi`/`logmanager` 等常见词命中数偏高，仅供筛选。
- 与 L5-24 的关系：L5-24 已证 `8001735023580768`（拍照朗读）随包 native 库 2 类/9 方法；本卡证明该 app 的 js.bin 词法上同时触达 core 的 `httpBridge`/`playBase64`/`trimPunctuation` 等（运行态未验证）。

## 10. 边界与交叉引用

- **本卡覆盖**：`libjsapi_export_core.so` 的 ELF/dynsym、16 类成员全表、模块映射、加载/init 链、直接调用摘录、secondary 对照、39 个预设包的词法使用面。
- **不覆盖**：
  - 次级库 `libjsapi_export.so` 的类/成员/调用链细节 → L4-02；
  - `libfalcon.so` 的 261 项 JS API/组件/Canvas/jq 表 → L3-01/L4-03/L4-04；
  - QuickJS 引擎符号与 js.bin 格式 → L3-02/L4-04；
  - 各 app 的 native `libjsapi_*.so` 自定义类 → L5-* 应用卡；
  - 硬件/daemon 端映射 → L0-03/L0-04/L0-06/L0-08、L1-05（ADB，C-023）；
  - 构建路径/签名/证书 → 不在公开卡内（已脱敏）。
- **已知冲突台账引用**：C-023（ADB 开关属 JSSystemInfoProxy，不属 JSGlobalProxy——本卡符号表再次确认）；C-012（旧口径 JSCameraProxy 8 方法 → secondary 属 L4-02，不在 core 16 类）。未新登记冲突；仅对 numbers 口径提出 Proposal（§2.2）。

## 11. 未知与深度说明

- 深度 **II**：rubric B 的静态项（ELF 元数据/哈希、导出符号全表与分组、反向引用扫描、关键调用链 BL 目标、字符串证据、core/secondary 版本差异、apps 词法使用面）已交付；**不能 III** 的原因：未在设备上运行 JS/未调用 API、未 strace/抓包，运行态方法触发与参数返回值未实测。
- 主要未知：① 300 个 JS 可调方法的完整调用图仅抽查 8 个；② 152 个信号对应 JS 事件名/参数/触发源未逐个确认；③ 13 个 other 成员是否暴露未确认；④ 模块字面量绑定仅 3 个 init 包装函数反汇编确认，其余为推断；⑤ libfalcon 实际 dlopen 的 .so 集合/顺序/失败回退未运行验证；⑥ apps 词法命中不等于运行调用；⑦ secondary 的 10 类细节归 L4-02；⑧ app 随包 native 类未纳入。
- 本卡所有数字断言均可在 `evidence/L4-01/` 复算：`python ydpen-atlas/evidence/L4-01/extract_core_jsapi.py …`（见 README）。

## 12. 证据索引（E 编号 → 文件）

| E 编号 | 文件 | 说明 |
|---|---|---|
| E-ed3beae2a223 | `evidence/L4-01/README.md` | 证据包说明/复现/限制 |
| E-5c40a100aeed | `evidence/L4-01/extract_core_jsapi.py` | 主提取脚本 |
| E-bece98cbd990 | `evidence/L4-01/elf_meta.json` | ELF 元数据/dynsym 计数/NEEDED |
| E-3282ae71750a | `evidence/L4-01/dynsym_named.tsv` | dynsym 全量有名符号 3,189 行 |
| E-34f2b4f60897 | `evidence/L4-01/exports_defined.tsv` | 已定义导出 2,776 行 |
| E-4a59a4e474b7 | `evidence/L4-01/exports_grouped.tsv` | 导出分组 26 组 |
| E-e47bbd1012d8 | `evidence/L4-01/core_classes.tsv` | 16 类汇总 |
| E-a4a1aad3cbca | `evidence/L4-01/core_members.tsv` | 493 成员明细（kind/符号/地址/大小） |
| E-b258c1f7a568 | `evidence/L4-01/module_map.tsv` | 模块→类→init 映射（17 行） |
| E-57927be13c54 | `evidence/L4-01/verify_report.json` | 复算/对账/共享名/次级库/inventory 校验 |
| E-7b35bcb09f1f | `evidence/L4-01/strings_modules.txt` | 模块名/init 名/proxy 容器串 |
| E-8366cc7ffa16 | `evidence/L4-01/strings_validation.txt` | 78 条参数校验串 |
| E-404ebde03e88 | `evidence/L4-01/strings_classes.json` | 每类 path-free 字符串计数/日志样例 |
| E-44125d325925 | `evidence/L4-01/server_core_consumers.txt` | rootfs_x 引用扫描（3 命中） |
| E-1e5ffc904084 | `evidence/L4-01/scan_server_core_consumers.py` | 引用扫描脚本 |
| E-7664d9f0eac0 | `evidence/L4-01/server_loader_strings.txt` | libfalcon 加载器串 + miniapp NEEDED |
| E-fcd414de2373 | `evidence/L4-01/probe_server_loader.py` | 加载器探针脚本 |
| E-8b9fcd748b7e | `evidence/L4-01/disasm_excerpt.txt` | capstone 反汇编摘录（BL/B 精确，字符串近似） |
| E-188d94dba2e2 | `evidence/L4-01/disasm_core_excerpt.py` | 反汇编摘录脚本 |
| E-bfff0858d2b3 | `evidence/L4-01/app_core_usage.txt` | 39 包 js.bin 词法扫描 |
| E-ef617ee62b20 | `evidence/L4-01/scan_apps_core_usage.py` | 词法扫描脚本 |
| E-52d71f0ba220 | `evidence/L4-01/secondary_classes.tsv` | secondary 10 类成员计数 |
| E-8fdf884c5e83 | `evidence/L4-01/build_manifest.py` | manifest 生成脚本 |

- manifest 入口：`evidence/L4-01/manifest.json`（每条含 `E-<sha256[:12]>`、sha256、bytes、replay）。


