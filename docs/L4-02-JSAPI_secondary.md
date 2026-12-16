---
id: L4-02
layer: L4
title: JSAPI_secondary
rubric: B
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: "接口/契约层：oem/secondary/etc/miniapp/jsapis/libjsapi_export.so 的 ELF 元数据与哈希、.dynsym 导出符号全表/分组、12 个模块注册入口与逐类 JS 可见 Proto/Signal 全表、模块名→C++ 类→下游 YDALAPI 模块映射、反向依赖与 38 个 app 的原子命中"
owner: w4
reviewer: ""
evidence: evidence/L4-02/manifest.json
unknowns:
  - "深度 II：未在设备上加载本库、未调用任一 JSAPI、未触发信号；JS 方法参数/返回值与信号时序均为静态结论"
  - "JSVideoPlayerProxy 有 11 个 JQFunctionCallbackInfo 方法，但模块回调只确证注册了 requestVideoPlayer 一个名字串；其余 10 个（play/pause/resume/seekto/setInfo/setRate/setState/stop/notifyPositionChange/notifyVideoComplete）未找到 JS 名字串与 xref，是否暴露未知"
  - "vhumanonline 模块回调只确证类名 VhumanOnline 与 _ZTV7JSProxy 引用，未发现 proto/signal 名字串；其 JS 面与用途未知"
  - "libfalcon.so 的装载路径仅由字符串（/oem/secondary/etc/miniapp/jsapis/、libjsapi_、custom_init_jsapis）与 dlsym 报错串推断，未动态验证 dlopen/dlsym"
  - "app 使用是 38 个 app 的 2164 个 *.js.bin 文本原子扫描（下界）：atom 存在 ≠ 运行时调用；通用词 VideoPlayer/playTts/playMedia/startService 存在跨模块同名，未逐 app 解字节码或动态调用"
  - "JSCVPlayerProxy 的方法只见 JQ 参数解析/日志调用，无到 YDAL 的直接调用边；实际播放落在 JS 侧还是其它库未知"
  - "未反汇编全部 515 个 Proxy 类已定义符号，只解码了 12 个模块回调、13 个 init 函数与 5 个关键方法；其余 YDAL 调用边由逐方法 BL→GOT 解析得到（非控制流全图）"
  - "未扫描 /userdisk 下 pkg 目录以外的 app 数据；笔上扫描条件为 2026-12-16 05:00 CST、BusyBox v1.34.1，见 raw/pen_meta.txt"
  - "覆盖说明（非未知）：已覆盖 .dynsym 全量 1783 项、已定义有名符号 1487 项分类、12 个模块回调（12 个均有类名串；11 个有 proto 名串，vhumanonline 为 0）、38 app 原子扫描、rootfs 反向依赖（L3-09 + rootfs 字符串 grep）"
updated_at: 2026-12-15
---

# L4-02 JSAPI_secondary

> rubric B（库/API）｜深度 II（静态解剖 + 只读盘点；未运行/未调用 API，理由见 §10）｜快照 SNAP-2026-12-15
> 对象：`oem/secondary/etc/miniapp/jsapis/libjsapi_export.so`
> SHA-256 `ad52c12f83c15a077e3f2521432b0d11d41aed4c2c78d2c008f24ca43cc7a4fb`｜575,416 B｜与 inventory.json 一致【确证】

## 0. 一页结论（TL;DR）

- 【确证】`libjsapi_export.so` 是 ELF64 AArch64 `ET_DYN` 共享库（SONAME `libjsapi_export.so`，已 strip、无 .symtab），`custom_init_jsapis` 是模块注册总入口（380 B，0x4928c；另有 12 个模块 init 函数导出）；`.dynsym` 共 1783 项，有名 1780，已定义有名 1487，未定义导入 293。
- 【确证】`custom_init_jsapis` 依次调用 `custom_init_jsapi_core`（导入）+ 12 个模块装载函数 + `YDALAPI::YStartupModule::Instance()`，随后发射信号串 `SecondaryStartupReady` 并操作 `/tmp/SecondaryStartupReady` 文件路径（0x70508）。
- 【确证】12 个模块装载函数各以 `registerCModuleLoader(模块名, factory)` 注册：camera、screenCast、ota、pin、resource、uploadapplog、cvplayer、videoPlayer、streamTTS、vhuman、vhumanonline、batteryInfo；factory 调 `JS_NewCModule` + `JS_AddModuleExport(..., "default")`。
- 【确证】`tools/elf_jsapi.py --prefix JS` 在 575,416 B 对象上复算得 **10 类 / 122 项**，与 numbers.json `jsapi_secondary_classes=10`、`jsapi_secondary_methods=122` 一致；但该 10 类集合含 `JSProxyVHuman`、不含 `JSProxy` 与 `JBatteryInfoProxy`，且 122 含 2 个静态 std::string 与 `OnGCCollect/initObserver` 等成员（口径注记见 §9 Proposal）。
- 【确证】逐类 JQ 可调用方法（`void f(JQFunctionCallbackInfo&)`，已定义）共 **73**：其中 elf_jsapi 的 10 类占 70，`JBatteryInfoProxy` 另 3；模块回调中确证的 JS proto 名字串 **63**、JS signal 注册名 **42**（逐类表见 §4）。
- 【确证】secondary 投屏类的正确类名是 **`JScreenCastProxy`**（16 字符）；`docs/L0-10` §6.1/§6.2 写作 `JSScreenCastProxy`，属笔误（§9 Proposal 登记）。
- 【确证】下游 YDAL：未定义导入中 `YDALAPI::` 62 + `YADAPTERAPI::` 2 + `YDALBASEAPI::` 8 = **72** 个有名符号，覆盖 14 个 YDALAPI 类；已建立逐方法直接调用边 **52 条方法→YDAL 边**（§5）；`JSCVPlayerProxy`、`JSProxy` 无直接 YDAL 边。
- 【确证】反向依赖：`libjsapi_export.so` 的 DT_NEEDED 有 **68** 条（含 `libjsapi_export_core.so`、`libjsapi_proxy.so`、`libvhumanoffline.so`、`libyddal_business.so` 等）；rootfs 内**没有**任何 ELF 以 DT_NEEDED 依赖它；34 个 app 自带 `libjsapi_*.so` 也无一引用其文件名。
- 【推断】装载方是 `libfalcon.so`：其字符串含 `/etc/miniapp/jsapis`、`/oem/secondary/etc/miniapp/jsapis/`、`libjsapi_`、`custom_init_jsapis`、`PrivateJSApiEntry::init do load jsapis`、`dlsym in custom_init_jsapis`，推断为按目录 dlopen + dlsym("custom_init_jsapis")；未运行验证。
- 【推断】38 个 app（2164 个 `*.js.bin`）原子扫描：camera 6 个 app 与 `camera_apps_js_atoms=6` 一致；设置（8080272425914438）命中 batteryInfo/ota/pin/resource/uploadapplog 五类；视频播放器（8001661999525016）命中 CVPlayer/ScreenCast/VideoPlayer 音频类型/onDrawFrame；拍照朗读（8001735023580768）命中 StreamTTS 全部特征原子。完整表与弱命中见 §7。

## 1. ELF 元数据与哈希

| 项 | 值 | 置信 / 证据 |
|---|---|---|
| SHA-256 | `ad52c12f83c15a077e3f2521432b0d11d41aed4c2c78d2c008f24ca43cc7a4fb` | 【确证】E-71cdb147eefa |
| 大小 | 575,416 B | 【确证】E-71cdb147eefa |
| ELF 头 | ELF64、小端、`e_type=3`(ET_DYN)、`e_machine=183`(AArch64)、`e_entry=0` | 【确证】E-ddd159811a22 |
| 节 | 25 节（含 .hash/.gnu.hash/.dynsym/.dynstr/.gnu.version(.r)/.rela.dyn/.rela.plt/.plt/.text/.rodata/.eh_frame*/.gcc_except_table/.init_array/.fini_array/.data.rel.ro/.dynamic/.got/.data/.bss/.comment/.shstrtab） | 【确证】E-ddd159811a22 |
| 调试信息 | 无 `.symtab`、无 `.debug*`；`.comment`=`GCC: (Buildroot -g2da3584d01) 11.3.0` | 【确证】E-ddd159811a22 |
| 关键节大小 | `.dynsym` 42,792 B；`.dynstr` 145,937 B；`.text` 183,968 B；`.rodata` 27,107 B；`.data.rel.ro` 5,328 B；`.got` 9,816 B；`.bss` 3,624 B | 【确证】E-ddd159811a22 |
| SONAME / NEEDED | SONAME=`libjsapi_export.so`；DT_NEEDED **68** 条 | 【确证】E-71cdb147eefa |
| 符号版本节 | `.gnu.version` 3,566 B + `.gnu.version_r` 352 B 存在；未逐条解析版本需求 | 【确证】E-ddd159811a22 |

- 【确证】`.dynsym` 有名符号 1780 个，demangle 后 1780 行；其中 1487 个已定义（GLOBAL FUNC 920、WEAK FUNC 140、GLOBAL OBJECT 390、WEAK OBJECT 8、UNIQUE OBJECT 22、WEAK NOTYPE 7），293 个未定义导入。
- 【确证】全量符号表：`raw/libjsapi_export_dynsym.tsv`（1783 行，E-7e5d476a2f5f）；反修饰表 `raw/libjsapi_export_demangled.txt`（1780 行，E-ae1a87958f73）；已定义导出分组全表 `raw/libjsapi_export_exports_defined.tsv`（1487 行，E-9ca8650100b7）。
- 【确证】关键节/头/绑定计数见 `raw/elf_meta.txt`（E-ddd159811a22）；`.dynsym` 中无 `.symtab` 本地符号，因此所有函数边界来自 dynsym 的 `st_value/st_size`。

## 2. 导出符号全表 / 分组全表

【确证】已定义有名导出 1487 项按 A/B/C/D 四类分组（`scripts/export_table.py`，E-587f9b3d83dc；计数 E-87ee66337756）：

| 组 | 判据（mangled/demangled） | 数量 |
|---|---|---:|
| A · C 入口/全局 | mangled 非 `_Z` 开头 | 27 |
| B · Proxy 类成员 | demangled 含 `Proxy::` 或 `Proxy<` | 515 |
| C · JQ 模板实例 | 含 `JQFunctionTemplate`/`JQObjectTemplate`/`JQSignal` | 345 |
| D · 其它 C++ | 其余 | 600 |
| 合计 | | **1487** |

### 2.1 A 组 27 项（C 风格入口/全局）

【确证】13 个 init 函数（地址/大小来自 dynsym，`raw/module_init_disasm.txt` E-dacd2062a5cc）：

| init 函数 | 地址 | 大小 | 注册的模块名 |
|---|---|---:|---|
| `custom_init_jsapis` | 0x4928c | 380 | （入口；不注册模块） |
| `camera_module_init_jsapis` | 0x441f0 | 20 | `camera` |
| `screenCast_module_init_jsapis` | 0x49a04 | 20 | `screenCast` |
| `ota_module_init_jsapis` | 0x57748 | 48 | `ota` |
| `pin_module_init_jsapis` | 0x4ffec | 204 | `pin` |
| `resource_module_init_jsapis` | 0x5c038 | 48 | `resource` |
| `uploadapplog_module_init_jsapis` | 0x5137c | 48 | `uploadapplog` |
| `cvplayer_module_init_jsapis` | 0x6af0c | 44 | `cvplayer` |
| `videoplayer_module_init_jsapis` | 0x6da30 | 48 | `videoPlayer` |
| `streamtts_module_init_jsapis` | 0x53480 | 48 | `streamTTS` |
| `vhuman_module_init_jsapis` | 0x5fdbc | 20 | `vhuman` |
| `vhumanonline_module_init_jsapis` | 0x6a450 | 20 | `vhumanonline` |
| `batteryInfo_module_init_jsapis` | 0x4d9c0 | 52 | `batteryInfo` |

- 【确证】其余 14 项：6 个全局对象（`_camera_mutex` 8 B、`_camera_proxys` 24 B、`_gOtaProxys` 24 B、`_streamtts_mutex` 8 B、`_uploadapplog_mutex` 8 B、`_videoplayer_mutex` 8 B）、7 个链接器边界符号（`__bss_start*`/`_edata`/`__end__`/`_end`/`__bss_end__` 等）、1 个 `asio_detail_posix_thread_function`（128 B）。
- 【确证】模块名来自 init 函数中 `adrp/add` 指向的 .rodata 字符串（如 camera→0x6f308 `camera`）；`registerCModuleLoader` 由 0x42230 thunk 的 GOT 重定位确证。

### 2.2 Proxy 类清单（12 个，含两个不计入 10 的类型）

【确证】从 1487 个已定义符号的 demangled 名按 `Class::` 抽取，命中的 Proxy 类共 12 个（按类名精确匹配；不含模板 lambda/typeinfo 实例；来自 `raw/libjsapi_export_demangled.txt` E-ae1a87958f73 ；原始辅助报告 libjsapi_export_report.txt 未登记 manifest、已随未登记 raw 文件移出仓库）：

| 类 | 精确 `JS*Proxy` 10 类集合 | `elf_jsapi --prefix JS` 10 类集合 | 类型/角色 |
|---|---|---|---|
| `JSCameraProxy` | ✓ | ✓ | 相机（rubric C 桶 L0-05 已详） |
| `JScreenCastProxy` | ✓ | ✓ | 投屏（注意：不是 JSScreenCastProxy） |
| `JSCVPlayerProxy` | ✓ | ✓ | 播放器（video 模块） |
| `JSOtaProxy` | ✓ | ✓ | OTA/升级 |
| `JSPinnessProxy` | ✓ | ✓ | PIN/锁 |
| `JSProxy` | ✓ | —（仅析构，被 elf_jsapi 排除） | 极简基类（推断） |
| `JSResourceProxy` | ✓ | ✓ | 资源管理 |
| `JSStreamTTSProxy` | ✓ | ✓ | 流式 TTS |
| `JSUploadAppLogProxy` | ✓ | ✓ | app 日志上传 |
| `JSVideoPlayerProxy` | ✓ | ✓ | 视频播放器 |
| `JSProxyVHuman` | —（名尾是 ProxyVHuman） | ✓ | 虚拟人/视频引擎 |
| `JBatteryInfoProxy` | —（非 JS 前缀） | —（非 JS 前缀） | 电池信息 |

- 【确证】`JSProxy` 只有 `~JSProxy()`（2 条 WEAK）；推断它是 `VhumanOnline` 的默认基对象（`vhumanonline` 模块回调代码引用 `_ZTV7JSProxy`，`raw/module_callbacks_strings.txt` E-2e4722a04431）。
- 【确证】`JSProxyVHuman` 有完整构造函数、9 个 JQ 方法、OnGCCollect 与一组 asio/JQuick 成员；`elf_jsapi` 把它的 10 个方法名计入 122。

## 3. 注册模型与数据格式（JSAPI 契约）

### 3.1 装载链（静态）

- 【确证】`custom_init_jsapis`（0x4928c）通过 GOT thunk 调用：`custom_init_jsapi_core`（UND）、`batteryInfo_module_init_jsapis`、`ota_*`、`resource_*`、`uploadapplog_*`、`pin_*`、`videoplayer_*`、`cvplayer_*`、`screenCast_*`、`vhuman_*`、`vhumanonline_*`、`streamtts_*`、`camera_*`，以及 `YDALAPI::YStartupModule::Instance()`（E-dacd2062a5cc）。
- 【确证】调用完后读取/构造字符串 `SecondaryStartupReady`（0x7050d）与 `/tmp/SecondaryStartupReady`（0x70508），并调用 `YLog_print`（日志）。
- 【推断】`custom_init_jsapis` 是 libfalcon `__load_custom_jsapis` 的 dlsym 入口；libfalcon.so 字符串确证：`/etc/miniapp/jsapis`、`/oem/secondary/etc/miniapp/jsapis/`、`libjsapi_`、`custom_init_jsapis`、`dlsym in custom_init_jsapis`、`PrivateJSApiEntry::init do load jsapis`（`raw/loader_strings.txt` E-e4202cda6291）。未动态验证。
- 【确证】每个 `X_module_init_jsapis` 以 `registerCModuleLoader(name, factory)` 注册；factory 路径一致：`strcmp` 查重 → `JS_NewCModule(loader, name, callback)`（0x3f9f0 thunk）→ `JS_AddModuleExport(loader, "default")`（0x41110 thunk）。例：camera factory 0x43ecc，回调 0x44434。

### 3.2 契约三要素（模块名 → JS 类名 → 方法/信号）

| # | 模块名（注册） | JS 类名（回调字符串） | C++ 类 | callback 地址 | proto 数（确证名串） | signal 数（确证名串） |
|---:|---|---|---|---|---:|---:|
| 1 | `camera` | `Camera` | JSCameraProxy | 0x44434 | 3 | 2 |
| 2 | `screenCast` | `ScreenCast` | JScreenCastProxy | 0x49e50 | 4 | 6 |
| 3 | `ota` | `Ota` | JSOtaProxy | 0x578c0 | 20 | 6 |
| 4 | `pin` | `Pin` | JSPinnessProxy | 0x50104 | 1 | 1 |
| 5 | `resource` | `Resource` | JSResourceProxy | 0x5c0c4 | 2 | 5 |
| 6 | `uploadapplog` | `Uploadapplog` | JSUploadAppLogProxy | 0x5160c | 6 | 5 |
| 7 | `cvplayer` | `CVPlayer` | JSCVPlayerProxy | 0x6af38 | 11 | 6 |
| 8 | `videoPlayer` | `VideoPlayer` | JSVideoPlayerProxy | 0x6da60 | 1（仅 requestVideoPlayer） | 2 |
| 9 | `streamTTS` | `StreamTTS` | JSStreamTTSProxy | 0x539f8 | 3 | 2 |
| 10 | `vhuman` | `VHuman` | JSProxyVHuman | 0x60620 | 9 | 6 |
| 11 | `vhumanonline` | `VhumanOnline` | JSProxy（基对象，推断） | 0x6a2b0 | 0 | 0 |
| 12 | `batteryInfo` | `BatteryInfo` | JBatteryInfoProxy | 0x4db34 | 3 | 1 |
| | | | **合计** | | **63** | **42** |

- 【确证】注册方法：`JQFunctionTemplate::SetProtoMethod<Cls>(char const*, void (Cls::*)(JQFunctionCallbackInfo&), int)`（proto 方法）；`JQObjectTemplate::Set<Cls, T...>(char const*, JQSignal<T...> Cls::*, int)`（信号）。camera 回调完整反汇编示例见 E-246ee8d58cac：3 个 proto 名后紧跟各自成员函数指针 GOT 加载（`JSCameraProxy::getCameraList` 等），再 `bl 0x40d10`；2 个信号名后 `bl 0x41330`（JQObjectTemplate::Set 路径），模板实参分别匹配 `JQSignal<std::string>` 与 `JQSignal<std::string,std::string>`。
- 【确证】每个模块以 `JS_AddModuleExport(loader, "default")` 导出 `default` 具名导出（factory 中 0x6f30f `default` 字符串）。
- 【推断】JS 侧引入形态应为 `import <模块> from '<模块名>'` 或 `import * as ...`（模块名见 §3.2）；未见全局挂载字符串，未运行验证。
- 【未知】`VhumanOnline` 类名确证但无 proto/signal 名列（只引用 `_ZTV7JSProxy` 与 `default`）；它可能是留给 C++ 侧用的占位/基类。

## 4. 逐类 JS 可见全表

> 口径：【确证】= 名字串在对应模块回调反汇编中由 ADRP/ADD 直接引用（E-2e4722a04431），且 JQ 方法名单来自 dynsym（E-eca3a0aa0068）；proto/signal 归类依据 dynsym 的 `JQFunctionCallbackInfo&` 签名与回调中 `SetProtoMethod<Cls>`/`Set<Cls,...>` 模板实例匹配（【推断】等级，但名字串与数量吻合）。

### 4.1 JSCameraProxy（camera / Camera）——重点

- 【确证】proto（3）：`getCameraList`、`setTakepictureRusult`、`getTakepictureRusult`。
- 【确证】signal（2）：`onCameraChange`、`onTakepictureFinish`（`onCameraChange` 同时有成员函数符号 `JSCameraProxy::onCameraChange(std::string const&)`；`onTakepictureFinish` 在 dynsym 中无同名成员符号，仅以 signal 名串 + `JQObjectTemplate::Set<JSCameraProxy,string,string>` 模板符号存在）。
- 【确证】其它成员：`JSCameraProxy::initObserver()`（4 B，stub 级）、`JSCameraProxy::OnGCCollect()`（340 B）、`~JSCameraProxy`（GLOBAL/WEAK 各一份）；静态数据 `JSCameraProxy::camera_appid[abi:cxx11]`、`JSCameraProxy::camera_result[abi:cxx11]`（2 个 std::string，STT_OBJECT）。
- 【确证】`elf_jsapi` 口径 8 项：3 proto + onCameraChange + initObserver + OnGCCollect + 2 静态 string；与 `docs/L0-05` 的“3 proto + 2 signal + 2 内部成员 + 2 静态 string（共 9 个可点名符号）”一致（差别是 onTakepictureFinish 无独立成员符号，故 8 个成员名 + 1 个 signal 名）。

### 4.2 JScreenCastProxy（screenCast / ScreenCast）

- 【确证】proto（4）：`startService`、`stopService`、`playMedia`、`stop`。
- 【确证】signal（6）：`onDeviceAdd`、`onDeviceRemove`、`onPlayStatus`、`onisFinish`、`onCurDeviceRemove`、`onStopResult`。成员回调 6 个：`onDeviceAdd`、`onDeviceRemove`、`onPlayStatusChanged`、`onStopResult`、`onisFinish`、`onCurDeviceRemove`（`onPlayStatusChanged` 对应 JS 名 `onPlayStatus`）。
- 【确证】其它：`initObserver`、`OnGCCollect`；`elf_jsapi` 12 = 4 proto + 6 回调 + 2。

### 4.3 JSOtaProxy（ota / Ota）

- 【确证】proto（20）：`onReStart`、`setUpdateSwitch`、`onStartDownload`、`setDownloadPause`、`getVersionMsg`、`getVersionDescribe`、`getUpdateStep`、`getProcessType`、`otaUpdateFinished`、`getUpdateProgressValue`、`getIsPause`、`getOtaFileSize`、`onCheckUpdate`、`getDataMigrateFlag`、`getDataMigrateIsFinished`、`getDataMigrateCounts`、`setDataMigrateCounts`、`checkHasOtaResourceUpdate`、`getDataOSUpdateCounts`、`setDataOSUpdateCounts`。
- 【确证】signal（6）：`startDownload`、`updateProgressBarValue`、`updateVersionValue`、`updateVersionStep`、`bDownloadPaused`、`bAppUpdateReady`。成员回调 3 个：`onOtaMgrStatusChanged`、`onUpdateProgressBar`、`onUpdateVersionStep`。
- 【确证】其它：`initObserver`（1,192 B）、`OnGCCollect`；全局 `_gOtaProxys`（24 B）。`elf_jsapi` 25 = 20 + 3 回调 + 2。

### 4.4 JSPinnessProxy（pin / Pin）

- 【确证】proto（1）：`getPinStatus`。
- 【确证】signal（1）：`onPinChanged`（成员 `onPinChanged(bool const&)`）。
- 【确证】其它：`initObserver`（732 B）、`OnGCCollect`；`elf_jsapi` 4 = 1 + 1 + 2。

### 4.5 JSResourceProxy（resource / Resource）

- 【确证】proto（2）：`check`、`setListeningList`。
- 【确证】signal（5）：`resourceUpdating`、`errorOccured`、`resourceAdded`、`resourceRemoved`、`resourceUpdated`。
- 【确证】成员回调 5 个：`onErrorOccured`、`onResourceAdded`、`onResourceChanging`（对应 JS 名 resourceUpdating）、`onResourceRemoved`、`onResourceUpdated`；其它 `initObserver`（1,412 B）、`OnGCCollect`。`elf_jsapi` 9 = 2 + 5 + 2。

### 4.6 JSUploadAppLogProxy（uploadapplog / Uploadapplog）

- 【确证】proto（6）：`uploadApplog`、`detectingCrashLogs`、`gzipApplogDir`、`getUploadStatus`、`clearRecoveryLogDir`、`checkRecoveryLogDirExist`。
- 【确证】signal（5）：`onUploadSuccess`、`onDetectingCrashLogs`、`onUploadProgress`、`onGzipApplogDir`、`onGetUploadStatus`。
- 【确证】成员回调 5 个（同名成员）+ `initObserver`（1,176 B）、`OnGCCollect`；全局 `_uploadapplog_mutex`。`elf_jsapi` 13 = 6 + 5 + 2。

### 4.7 JSCVPlayerProxy（cvplayer / CVPlayer）

- 【确证】proto（11）：`setDataSource`、`play`、`pause`、`resume`、`stop`、`seek`、`setRate`、`getRate`、`setAudioDeviceType`、`videoCrop`、`setVideoSurface`。
- 【确证】signal（6）：`onInfo`、`onState`、`onComplete`、`onResume`、`onPosition`、`onError`（成员回调 `onResumed` 对应 JS 名 `onResume`）。
- 【确证】其它：`initObserver`（4 B stub）、`OnGCCollect`（4 B stub）；`elf_jsapi` 19 = 11 + 6 + 2。
- 【未知】方法体内只见 JQ 参数解析/日志/类型报错（如 `setDataSource` 仅取 string、`setVideoSurface` 取 3 个 int）；无到 YDAL 或其它库的直接 BL 边。

### 4.8 JSVideoPlayerProxy（videoPlayer / VideoPlayer）

- 【确证】回调注册名仅 1 个 proto：`requestVideoPlayer`；signal（2）：`onVideoPlayerAudioTypeChanged`、`onVideoPlayerRequestInfo`（成员回调同名，签名分别为 `(int,std::string)`、`(std::string)`）。
- 【确证】dynsym 另有 10 个 `JQFunctionCallbackInfo&` 方法：`play`、`pause`、`resume`、`seekto`、`setInfo`、`setRate`、`setState`、`stop`、`notifyPositionChange`、`notifyVideoComplete`；它们的名字串在 `.rodata` 中不存在（`raw/strings.tsv` E-dca1c03a0df8 只含 requestVideoPlayer 与两个 on* 信号名），全文 xref 在代码里也未找到对独立 `play` 等名的引用（仅 CVPlayer 回调引用）。
- 【确证】其它：`initObserver`（740 B）、`OnGCCollect`（180 B）；`elf_jsapi` 15 = 11 JQ 方法 + 2 回调 + 2。
- 【未知】上述 10 个方法是否暴露为 JS 方法未知（见 front-matter unknowns）。

### 4.9 JSStreamTTSProxy（streamTTS / StreamTTS）

- 【确证】proto（3）：`playTts`、`requestTts`、`stop`。
- 【确证】signal（2）：`onPlayStatusChanged`、`onRequestTtsResult`（同名成员回调）。
- 【确证】其它：`initObserver`（452 B）、`OnGCCollect`、`_streamtts_mutex`；`elf_jsapi` 7 = 3 + 2 + 2。

### 4.10 JSProxyVHuman（vhuman / VHuman）

- 【确证】proto（9）：`start`、`stop`、`startVideoEngine`、`stopVideoEngine`、`interruptVideo`、`sendPCMFile`、`sendMP3File`、`setImageDataBuffer`、`setBackgroundMode`。
- 【确证】signal（6）：`onDrawFrame`、`onReady`、`onSizeChange`、`onFrameFirst`、`onFrameLast`、`onFrameAbort`。
- 【确证】其它：`OnGCCollect`（164 B）；构造函数 304 B、析构 176 B；asio `completion_handler` 与 `VhumanThreadScheduler` vtable 等线程/异步成员（隐含）；`elf_jsapi` 10 = 9 + OnGCCollect。

### 4.11 VhumanOnline（vhumanonline / VhumanOnline）

- 【确证】回调只引用 `VhumanOnline`、`default`、`_ZTV7JSProxy`；dynsym 中无 `VhumanOnline` 类符号。
- 【未知】无 proto/signal 名串，JS 面为空或未在此库实现（front-matter unknowns）。

### 4.12 JBatteryInfoProxy（batteryInfo / BatteryInfo，不计入 10 类）

- 【确证】proto（3）：`getBatteryCapacity`、`getBatteryStatus`、`isCharging`。
- 【确证】signal（1）：`batteryInfoChange`（成员 `onNotifyBatteryInfo(bool,int)`；字符串 `onNotifyBatteryInfo` 只出现在日志格式串，不传给 JQObjectTemplate::Set）。
- 【确证】其它：`initObserver`（732 B）、`OnGCCollect`；dynsym JQ 方法 3 + 成员 3 = 6 项（不在 elf_jsapi 的 122 内）。

### 4.13 计数复算（122 的逐类组成）

【确证】`tools/elf_jsapi.py --prefix JS` 输出（E-a8eb7a340e06）：

| 类 | 计数 | 组成（proto + 回调/其它成员 + 静态数据） |
|---|---:|---|
| JSOtaProxy | 25 | 20 proto + 3 回调 + initObserver + OnGCCollect |
| JSCVPlayerProxy | 19 | 11 proto + 6 回调 + initObserver + OnGCCollect |
| JSVideoPlayerProxy | 15 | 11 JQ 方法 + 2 回调 + initObserver + OnGCCollect |
| JSUploadAppLogProxy | 13 | 6 proto + 5 回调 + initObserver + OnGCCollect |
| JScreenCastProxy | 12 | 4 proto + 6 回调 + initObserver + OnGCCollect |
| JSProxyVHuman | 10 | 9 proto + OnGCCollect |
| JSResourceProxy | 9 | 2 proto + 5 回调 + initObserver + OnGCCollect |
| JSCameraProxy | 8 | 3 proto + onCameraChange + initObserver + OnGCCollect + 2 静态 string |
| JSStreamTTSProxy | 7 | 3 proto + 2 回调 + initObserver + OnGCCollect |
| JSPinnessProxy | 4 | 1 proto + onPinChanged + initObserver + OnGCCollect |
| **合计** | **122** | 与 numbers.json `jsapi_secondary_methods=122` 一致 |

- 【确证】dynsym 中签名含 `JQFunctionCallbackInfo&` 的已定义 Proxy 成员共 **73**（上述 10 类 70 + JBatteryInfoProxy 3）；这个数与 122 不是同一口径（73 不含 OnGCCollect/initObserver/信号回调/静态数据）。
- 【确证】122 计数口径的机械复算见 `raw/methods_elf_jsapi.json`（E-a8eb7a340e06，10 类名单 4–25 项）；逐类分类见 `raw/methods_classified.txt`（E-eca3a0aa0068）。

## 5. 下游 YDALAPI 映射

### 5.1 总览：72 个 YDAL 命名空间导入符号

【确证】`raw/ydal_imports.txt`（E-273ebfc8d3ff，由 `scripts/ydal_imports.py` E-9fecea3a27fe 生成）统计未定义导入的 demangled 名：

| 命名空间 | 符号数 | 类/分组（符号数） |
|---|---:|---|
| YDALAPI:: | 62 | YOtaModule 19；YAudioModule 9；YUploadAppLogModule 7；YScreenCastModule 5；YTTSPLAYER::YStreamTTSModule 4；YSystemInfoModule 3；YVideoPlayerModule 3；YBatteryModule 2；YBrightnessModule 2；YCcCameraModule 2；YPinModule 2；YResourceModule 2；YStartupModule 1；YCameraUtils 1 |
| YADAPTERAPI:: | 2 | YDeviceAdapter：Instance、consoleRun |
| YDALBASEAPI:: | 8 | YShell 3；FileUtils 2；YThreadPool 2；StrUtils 1 |
| YDALCOMMONAPI:: | 0（未直接导入；只在 typeinfo 字符串/信号回调签名中出现 `YResourceManagerInterface::ResourceState`） | — |
| **合计** | **72** | |

### 5.2 类 → 下游 YDAL 模块 → 定义库 → 直接调用边

【确证】调用边由 `scripts/callmap.py`（E-79497c4732a5）逐方法解析 BL thunk → GOT 重定位名得到（`raw/libjsapi_export_callmap.json` E-b711cfa5905f）；定义库来自 L3-03 `evidence/L3-03/api_classes.tsv` / `exports_all.tsv`（L3-03 卡）。

| JS 类 | 下游 YDAL 模块（调用边） | 定义库（L3-03） | 证据方法（边数） |
|---|---|---|---|
| JSCameraProxy | `YDALAPI::YCcCameraModule::Instance/getCameraList`；`YDALAPI::YCameraUtils::formatCameraList` | libyddal_business.so | getCameraList（3 符号） |
| JBatteryInfoProxy | `YDALAPI::YBatteryModule::Instance/isCharging`；`YDALAPI::YSystemInfoModule::Instance/getBatteryStatus/getBatteryCapacity` | libyddal_business.so / libyddal_business_core.so | isCharging、getBatteryStatus、getBatteryCapacity、initObserver（4 方法） |
| JSOtaProxy | `YDALAPI::YOtaModule::*`（19 个导入符号：Instance、hasOtaResourceUpdate、getVersionMsg/Describe、getVersionStep、getIntype、getProcessValue、isPauseDownload、setDownloadPause、setUpdateSwitch、isNeedDataMigrate、isDataMigrateFinished、get/setDataMigrateCounts、get/setDataOSUpdateCounts、getFileSize、checkOtaInstall）；`YADAPTERAPI::YDeviceAdapter::Instance/consoleRun`（onReStart） | libyddal_business.so | 20 方法（含 onCheckUpdate/onStartDownload/onReStart 等） |
| JSPinnessProxy | `YDALAPI::YPinModule::Instance/getPinStatus` | libyddal_business.so | getPinStatus、initObserver |
| JSResourceProxy | `YDALAPI::YResourceModule::Instance/check`；`YDALBASEAPI::FileUtils::fileRawName`；观测回调经 `YDALCOMMONAPI::YResourceManagerInterface::ResourceState` 类型传入 | libyddal_business.so | initObserver、check、onResourceChanging |
| JSScreenCastProxy | `YDALAPI::YScreenCastModule::Instance/startService/stopService/playMedia/stop` | libyddal_business.so | playMedia、startService、stopService、stop、initObserver |
| JSUploadAppLogProxy | `YDALAPI::YUploadAppLogModule::Instance/uploadApplog/detectingCrashLogs/checkRecoveryLogDirExist`（及 getUploadStatus/gzipApplogDir/clearRecoveryLogDir 调用） | libyddal_business.so | uploadApplog、getUploadStatus、checkRecoveryLogDirExist、gzipApplogDir、detectingCrashLogs、clearRecoveryLogDir、initObserver |
| JSStreamTTSProxy | `YDALAPI::YTTSPLAYER::YStreamTTSModule::Instance/playTts/requestTts/stop`；`YDALBASEAPI::StrUtils::createUuid` | libyddal_business.so | playTts、requestTts、stop、initObserver |
| JSProxyVHuman | `YDALAPI::YAudioModule::init/close/uninit`；`YDALAPI::YBrightnessModule::Instance/getScreenState`；`YDALBASEAPI::YThreadPool::Instance/start` | libyddal_business.so / libyddal_business_core.so | start、interruptVideo、stop、sendMP3File |
| JSVideoPlayerProxy | `YDALBASEAPI::Reference<YDALAPI::YVideoPlayerModule>::operator->`；`YDALAPI::YVideoPlayerModule::initObserver/ ~YVideoPlayerModule` | libyddal_business.so | initObserver、OnGCCollect |
| JSCVPlayerProxy | （无直接 YDAL 调用边） | — | — |
| JSProxy / VhumanOnline | 无导入边 | — | — |

### 5.3 关键调用链（逐条，静态）

- 【确证】相机：`Camera.getCameraList()` → `JSCameraProxy::getCameraList` → `YDALAPI::YCcCameraModule::Instance()` → `YCcCameraModule::getCameraList()` → `YCameraUtils::formatCameraList(vector<YCameraInfo>)`（E-b711cfa5905f；反汇编 `raw/key_method_disasm.txt` E-d395c49bc0d1）。下游 `libyddal_business.so → libydhal_devices.so → /dev/video*` 属 L0-05 已证，本卡不重复。
- 【确证】电池：`BatteryInfo.isCharging()` → `JBatteryInfoProxy::isCharging` → `YBatteryModule::isCharging()`；`getBatteryStatus()`/`getBatteryCapacity()` → `YSystemInfoModule`；`initObserver` 连接 `YBatteryModule::Instance()`（信号 `batteryInfoChange` 由 `onNotifyBatteryInfo` 成员承载）。
- 【确证】流式 TTS：`StreamTTS.playTts/requestTts` → `JSStreamTTSProxy` → `YDALAPI::YTTSPLAYER::YStreamTTSModule::playTts/requestTts`（4 个 string 参数），并先生成 uuid（`StrUtils::createUuid`）；`stop()` → `YStreamTTSModule::Instance/stop`。
- 【确证】投屏：`ScreenCast.playMedia` → `YScreenCastModule::playMedia(string,string)`；`startService`/`stopService`/`stop` → 对应模块方法（`stopService`/`stop` 调用边见 callmap）。
- 【确证】OTA：`Ota.*` 方法经 `YOtaModule::Instance` 映射：getUpdateProgressValue→`getProcessValue`；getUpdateStep→`getVersionStep`；getProcessType→`getIntype`；getOtaFileSize→`getFileSize`；getDataMigrateFlag→`isNeedDataMigrate`；checkHasOtaResourceUpdate→`hasOtaResourceUpdate`；`onReStart` → `YADAPTERAPI::YDeviceAdapter`（Instance + consoleRun）；共 19 个 YOtaModule 导入符号。
- 【确证】上传日志：`Uploadapplog.uploadApplog(str)` → `YUploadAppLogModule::uploadApplog(string)`；`detectingCrashLogs(str)` → `detectingCrashLogs(string)`；`checkRecoveryLogDirExist()` → 同名模块方法；`getUploadStatus()`/`gzipApplogDir()`/`clearRecoveryLogDir()` 仅见 `Instance()` 调用（具体模块方法可能内联/未导入）。
- 【确证】资源：`Resource.check()` → `JSResourceProxy::check` → `YResourceModule::Instance/check`；`Resource.setListeningList` 调用边的下游未在直接导入清单中（不排除经 `YResourceModule::Instance` 取得对象后间接调用或由信号连接完成）。
- 【确证】VHuman：`VHuman.start()` → `YAudioModule::init()` + `YBrightnessModule::getScreenState()`；`interruptVideo()` → `YAudioModule::close()`；`stop()` → `YAudioModule::uninit()`；`sendMP3File()` → `YThreadPool::Instance/start`。
- 【确证】VideoPlayer：`JSVideoPlayerProxy::initObserver` → `YDALBASEAPI::Reference<YDALAPI::YVideoPlayerModule>::operator->`（模块单例引用），`OnGCCollect` → `YVideoPlayerModule::~YVideoPlayerModule()`。
- 【未知】`JSCVPlayerProxy` 的 11 个 proto 方法均无到 YDAL 的直接 BL 调用边；实际播放下游未定。

## 6. 反向依赖与加载链

- 【确证】DT_NEEDED 68 条（E-71cdb147eefa）：首项 `libjsapi_export_core.so`，另有 `libjsapi_proxy.so`、`libvhumanoffline.so`、`libyddal_business.so`、`libyddal_business_core.so`、`libyddal_adapter.so`、`libyddal_adapter_core.so`、`libyddal_base.so`、`libyddal_base_core.so`、`libyddal_db.so`、`libyddal_common_resourcemanager.so`、`libyddal_common_videoplayer.so`、`libyddal_common_soundplayer.so`、`libyddal_common_soundrecord.so`、`libquickjs.so`、`libJQuickBase.so`、`libfalcon.so`、`libvhumanoffline.so`、`libmini-llm.so`、`libqwen2translate.so`、`libyocr.so`、`libydhal_devices.so`、`libydhal_ota.so`、`libydhal_comm.so` 等。
- 【确证】反向依赖（谁依赖 libjsapi_export.so）：`evidence/L3-09/revdeps_outside.tsv` 无 `libjsapi_export.so` 作为被依赖库的行；在 rootfs_x 的 etc/oem/usr 下 `grep -rl -a 'libjsapi_export\.so'` 只命中它自身（SONAME）。→ **不是任何 ELF 的 DT_NEEDED**。
- 【确证】`libjsapi_proxy.so` 的被依赖方含 `usr/bin/miniapp`、`libjsapi_export_core.so`、`libyddal_business*.so`、`libjsapi_export.so`（E-73.. 来自 L3-09 revdeps_outside.tsv）。
- 【确证】`libfalcon.so` 含装载相关字符串：`/etc/miniapp/jsapis`、`/oem/secondary/etc/miniapp/jsapis/`、`libjsapi_`、`custom_init_jsapis`、`dlsym in custom_init_jsapis`、`PrivateJSApiEntry::init do load jsapis`、`__load_custom_jsapis`（E-e4202cda6291）。`usr/bin/runDictPen` 的 `LD_LIBRARY_PATH` 只追加 `/etc/miniapp/jsapis:/etc/miniapp/messageknife`。
- 【确证】34 个 app 自带 `libjsapi_*.so` 中，0 个二进制含字符串 `libjsapi_export.so` 或 `libjsapi_export_core.so`（E-6ee7048c0738 尾部 `NEEDED_*` 无输出）。
- 【推断】加载链：`libfalcon` 私有 JSAPI 装载器按目录扫描 `libjsapi_*.so` → `dlopen`（secondary 目录 `/oem/secondary/etc/miniapp/jsapis/`）→ `dlsym("custom_init_jsapis")` → 调 `custom_init_jsapis` → 12 个 `registerCModuleLoader` 注册到 QuickJS 模块表。

## 7. 哪些 app 用（原子扫描，下界）

【确证】扫描条件：38 个 app（`apps_total=38` 一致）、2164 个 `*.js.bin`（1.3 GB）、34 个 `libjsapi_*.so`；BusyBox `tr -d '\000' | grep -a -o -E '<24 类原子>'`；耗时 111 s；原始输出 `raw/pen_app_atom_scan.txt`（E-6ee7048c0738），原子→app 汇总 `raw/atom_to_apps.txt`（E-ad5e5f5f5658）。

【确证】按模块的强/弱命中（app 名以扫描文件 appName 为准；括号为 appid 后 4 位）：

| 模块（JS） | 强命中（特征原子） | 仅弱命中（通用原子，不能单独认定使用） |
|---|---|---|
| camera | **6**：AI拍照(7776)、听写(5889)、小P老师(7702)、拍照朗读(0768)、英语写作(3142)、语文写作(9797) — 原子 getCameraManager/getCameraList/getTakepictureRusult/onCameraChange/onTakepictureFinish | — |
| screenCast | **1**：视频播放器(5016) — ScreenCast + startService/stopService/playMedia/onDeviceAdd/onDeviceRemove/onStopResult/onisFinish | 播放器(3931)、网易云音乐(5833)、跟读(1341)（playMedia）；有道输入法(1944)、查词问答(0578)（startService） |
| ota | **1**：设置(4438) — getOtaFileSize/getVersionDescribe/getVersionMsg/onCheckUpdate/onReStart/onStartDownload/setUpdateSwitch/setDownloadPause | 下拉菜单(8405)（getIsPause/getProcessType/getUpdateProgressValue/getUpdateStep，4 个 OTA 特征名，中置信）；听力精选(0628)（仅 onStartDownload） |
| pin | **1**：AI拍照(7776) — getPinStatus + onPinChanged | 设置(4438)（仅 getPinStatus） |
| resource | **1**：设置(4438) — setListeningList + resourceUpdating | — |
| uploadapplog | **1**：设置(4438) — uploadApplog 同族 9 个原子（detectingCrashLogs/gzipApplogDir/getUploadStatus/clearRecoveryLogDir/onDetectingCrashLogs/onGetUploadStatus/onGzipApplogDir/onUploadProgress/onUploadSuccess） | — |
| cvplayer | **1**：视频播放器(5016) — CVPlayer + setDataSource/videoCrop/setVideoSurface/setAudioDeviceType | — |
| videoPlayer | —（requestVideoPlayer、onVideoPlayerRequestInfo 均 0 命中） | **5**：全科知识点(4702)、听力精选(0628)、小P老师(7702)、数学同步学(5047)、视频播放器(5016) — onVideoPlayerAudioTypeChanged；另有 **30** app 含通用词 `VideoPlayer`（视为 UI 同名组件，不计） |
| streamTTS | **1**：拍照朗读(0768) — StreamTTS + playTts + requestTts + onPlayStatusChanged + onRequestTtsResult | 小P老师(7702)（StreamTTS + playTts，中置信）；听写(5889)、播放器(3931)、新课标学习(0145)、英语同步学(2787)、语文同步学(9766)（仅 playTts，与 core JSSoundPlayerProxy.playTts 同名） |
| vhuman | —（startVideoEngine/stopVideoEngine/interruptVideo/sendPCMFile/sendMP3File 均 0 命中） | **2**：AI拍照(7776)、视频播放器(5016) — onDrawFrame + setImageDataBuffer（中置信） |
| batteryInfo | **4**：下拉菜单(8405)、个人中心(9158)、设置(4438)、验证引导(4774) — BatteryInfo + getBatteryCapacity/getBatteryStatus/batteryInfoChange（isCharging 3/4） | — |
| vhumanonline | 0（未扫到任何特征原子） | — |

- 【确证】camera 6 个 app 与 numbers.json `camera_apps_js_atoms=6`（源：evidence/L0-05/out7）及 L0-05 §6.4 的 6 个 app 集合一致。
- 【推断】设置（8080272425914438）是 secondary JSAPI 的重度消费者（batteryInfo/ota/pin/resource/uploadapplog 五类），并含 ac 更新、迁移、日志上传相关原子。
- 【未知】上述为文本下界：原子可能来自共享库/组件、死代码或未执行分支；未能逐 app 解字节码或运行验证。

## 8. 字符串证据与版本差异

- 【确证】`.rodata`/`.dynstr` 中 ≥4 字节可打印串 2,565 条（`raw/strings.tsv` E-dca1c03a0df8，已脱敏构建路径）。关键串：`SecondaryStartupReady`、`/tmp/SecondaryStartupReady`、各模块名/类名/proto 名、`JQFunctionTemplate::SetProtoMethod` 与 `JQObjectTemplate::Set` 的模板实例名、`camera_appid`/`camera_result`。
- 【确证】编译器/构建：`.comment` = `GCC: (Buildroot -g2da3584d01) 11.3.0`；无 `.symtab`/`.debug*`；无 `.note.gnu.build-id`。
- 【确证】快照内 `libjsapi_export.so` 只有一份（inventory.json：`oem/secondary/etc/miniapp/jsapis/libjsapi_export.so`，无第二路径），不存在 A/B 版本差异。
- 【确证】与 core 的版本/分层差异（numbers.json）：`jsapi_core_classes=16`、`jsapi_core_methods=493`（`libjsapi_export_core.so`，位于 `/etc/miniapp/jsapis/`，1,210,280 B）vs 本库 `jsapi_secondary_classes=10`、`jsapi_secondary_methods=122`（575,416 B，位于 `/oem/secondary/etc/miniapp/jsapis/`）。本库 DT_NEEDED 首项即 core，且 `custom_init_jsapis` 第一调用 `custom_init_jsapi_core`。
- 【确证】`runDictPen` 的 `LD_LIBRARY_PATH` 仅加 `/etc/miniapp/jsapis`（core 目录）；secondary 目录只出现在 `libfalcon.so` 字符串 `/oem/secondary/etc/miniapp/jsapis/`（E-e4202cda6291）。

## 9. 数字口径（与 numbers.json 核对）与 Proposal

| numbers.json token | 值 | 本卡复算/来源 | 一致性 |
|---|---:|---|---|
| `jsapi_secondary_classes` | 10 | `tools/elf_jsapi.py --prefix JS`：10 个前缀为 JS 且有方法（或静态数据）的类 | 一致（注意口径见下） |
| `jsapi_secondary_methods` | 122 | 同上，逐类 25+19+15+13+12+10+9+8+7+4 | 一致（E-a8eb7a340e06） |
| `apps_total` | 38 | 笔上 `pkg/*/` 目录数 | 一致（META|apps|38） |
| `app_modules_jsapi` | 34 | 笔上 `libjsapi_*.so` 计数 | 一致（34） |
| `camera_apps_js_atoms` | 6 | 38 app 原子扫描的 camera 特征原子并集 | 一致（6 app） |
| `jsapi_core_classes` / `jsapi_core_methods` | 16 / 493 | 仅引用 numbers.json 作对照 | 未复算（属 L4-01） |

- 【确证】本卡未修改 numbers.json / coverage.json / glossary.md / conflicts.md / SPEC.md。
- Proposal: numbers.json 注记更正 —— `jsapi_secondary_classes=10` / `jsapi_secondary_methods=122` 的 10 类实际来自 `tools/elf_jsapi.py --prefix JS`（集合 = JSOtaProxy、JSCVPlayerProxy、JSVideoPlayerProxy、JSUploadAppLogProxy、JScreenCastProxy、JSProxyVHuman、JSResourceProxy、JSCameraProxy、JSStreamTTSProxy、JSPinnessProxy；含 JSProxyVHuman，不含仅析构的 JSProxy 与非 JS 前缀的 JBatteryInfoProxy）。122 含 `camera_appid`/`camera_result` 两个静态 string 数据成员及 `OnGCCollect`/`initObserver` 等非 JS 可调用成员，不是纯 JS 可调用方法数（纯 JQ 方法 73）。现有注记“JS*Proxy 前缀共 10 类；另见 JBatteryInfoProxy”描述的是另一个 10 类集合（含 JSProxy、不含 JSProxyVHuman），两口径数值巧合同为 10，请分开记载（source: raw/methods_elf_jsapi.json、raw/methods_classified.txt；snapshot: SNAP-2026-12-15）。
- Proposal: numbers.json 新增 `l4_02_module_loaders = 12`（source: raw/module_init_disasm.txt + raw/module_callbacks_strings.txt；method: `registerCModuleLoader` 调用计数，不含入口 `custom_init_jsapis`）。
- Proposal: numbers.json 新增 `l4_02_jq_methods = 73`（source: raw/methods_classified.txt；method: 已定义、签名含 `JQFunctionCallbackInfo&` 的 Proxy 方法：10 个 elf_jsapi 类 70 + JBatteryInfoProxy 3）。
- Proposal: numbers.json 新增 `l4_02_js_proto_names = 63`、`l4_02_js_signal_names = 42`（source: raw/module_callbacks_strings.txt；method: 12 个模块回调中 SetProtoMethod/Set 名字符串引用计数；videoPlayer 只确证 requestVideoPlayer）。
- Proposal: numbers.json 新增 `l4_02_ydal_import_symbols = 72`（source: raw/ydal_imports.txt；method: 未定义导入中 demangled 以 YDALAPI/YADAPTERAPI/YDALCOMMONAPI/YDALBASEAPI 开头的有名符号计数，62+2+0+8）。
- Proposal: conflicts.md 新增勘误 —— `docs/L0-10-设备树与驱动映射.md` §6.1/§6.2 把 secondary 的 `JScreenCastProxy` 写作 `JSScreenCastProxy`；本库 dynsym 与 `screenCast` 回调字符串均为 `JScreenCastProxy`（首字母 J，后接 ScreenCast），请整合编辑更正（source: raw/libjsapi_export_demangled.txt、raw/module_callbacks_strings.txt；snapshot: SNAP-2026-12-15）。

## 10. 深度定为 II 的理由与复算命令

- 【确证】深度 II：ELF 元数据、全量 dynsym、逐类注册名串、逐方法调用边、反向依赖、38 app 原子扫描均为静态/只读证据；rubric B 关键项“关键调用链”只到静态符号/反汇编级。无任何运行期 API 调用、无信号触发、无 dlopen 观测，按 SPEC §2.1 取关键项最低值 → II。升级 III 需要在笔上加载一个测试小程序调用 camera/ota/batteryInfo 等模块并抓取 YDAL 侧日志或 stub 调用。
- 【确证】复算命令（在 atlas 根目录，证据脚本在 `evidence/L4-02/scripts/`）：

```sh
python evidence/L4-02/scripts/parse_dynsym.py "$T/libjsapi_export.so" evidence/L4-02/raw/libjsapi_export
python tools/elf_jsapi.py "$T/libjsapi_export.so" --json evidence/L4-02/raw/methods_elf_jsapi.json
python evidence/L4-02/scripts/export_table.py
python evidence/L4-02/scripts/classify_methods.py evidence/L4-02/raw/libjsapi_export
python evidence/L4-02/scripts/callmap.py "$T/libjsapi_export.so" evidence/L4-02/raw/libjsapi_export
python evidence/L4-02/scripts/ydal_imports.py evidence/L4-02/raw/libjsapi_export
python evidence/L4-02/scripts/disasm_jsapi.py "$T/libjsapi_export.so" camera_module_init_jsapis '@0x44434:0x420'
python evidence/L4-02/scripts/summarize_atoms.py evidence/L4-02/raw/pen_app_atom_scan.txt
python evidence/L4-02/scripts/verify_redact.py evidence/L4-02
```

## 11. 证据索引（manifest.json 全部 30 项，均可由 `evidence/L4-02/` 解析）

| 证据 ID | 文件 | 说明 |
|---|---|---|
| E-855f361c6db4 | `EVIDENCE.md` | 复现命令/条件/限制/脱敏 |
| E-d39296212806 | `scripts/parse_dynsym.py` | ELF64 dynsym/DT_NEEDED 解析器 |
| E-1feec493db2f | `scripts/disasm_jsapi.py` | capstone 注解反汇编器 |
| E-79497c4732a5 | `scripts/callmap.py` | 逐方法直接调用边（BL→GOT） |
| E-9fecea3a27fe | `scripts/ydal_imports.py` | YDAL 导入分组 |
| E-587f9b3d83dc | `scripts/export_table.py` | 已定义导出分组 |
| E-a20ff921bd59 | `scripts/classify_methods.py` | 逐类方法/回调/静态对象分类 |
| E-811cf1a5c7aa | `scripts/pen_app_atom_scan.sh` | 38 app 原子扫描脚本（只读） |
| E-78c6f8e0a494 | `scripts/summarize_atoms.py` | 原子→app 汇总 |
| E-800b3f0e8bc2 | `scripts/verify_redact.py` | 脱敏自检 |
| E-71cdb147eefa | `raw/libjsapi_export_meta.json` | sha256/大小/SONAME/68 NEEDED/计数 |
| E-ddd159811a22 | `raw/elf_meta.txt` | ELF 头/节/绑定类型/注释 |
| E-7e5d476a2f5f | `raw/libjsapi_export_dynsym.tsv` | dynsym 全量 1783 行 |
| E-ae1a87958f73 | `raw/libjsapi_export_demangled.txt` | 1780 行反修饰 |
| E-9ca8650100b7 | `raw/libjsapi_export_exports_defined.tsv` | 已定义导出 1487 行分组全表 |
| E-87ee66337756 | `raw/libjsapi_export_exports_summary.json` | 分组计数 |
| E-a8eb7a340e06 | `raw/methods_elf_jsapi.json` | 10 类 / 122 方法复算 |
| E-eca3a0aa0068 | `raw/methods_classified.txt` | 73 JQ 方法/成员/静态对象 |
| E-b711cfa5905f | `raw/libjsapi_export_callmap.json` | 逐方法调用边（calls/refs） |
| E-273ebfc8d3ff | `raw/ydal_imports.txt` | 72 个 YDAL 导入符号 |
| E-2e4722a04431 | `raw/module_callbacks_strings.txt` | 12 个模块回调的类/proto/signal 名串 |
| E-dacd2062a5cc | `raw/module_init_disasm.txt` | 13 init + 12 factory 反汇编 |
| E-246ee8d58cac | `raw/camera_callback_disasm.txt` | camera 回调完整反汇编 |
| E-d395c49bc0d1 | `raw/key_method_disasm.txt` | 5 个关键方法完整反汇编 |
| E-e4202cda6291 | `raw/loader_strings.txt` | libfalcon/runDictPen/miniapp 装载串 |
| E-6ee7048c0738 | `raw/pen_app_atom_scan.txt` | 38 app 原子扫描原始输出 |
| E-ad5e5f5f5658 | `raw/atom_to_apps.txt` | 原子→app 汇总 |
| E-c6e023e0b62a | `raw/pen_meta.txt` | 笔上采集元信息（脱敏） |
| E-d0ce9d3b6d49 | `raw/tool_versions.txt` | Python 3.14.6 / capstone 5.0.7 |
| E-dca1c03a0df8 | `raw/strings.tsv` | 2565 条可打印字符串（脱敏） |

## 12. 未确认清单（对应 front-matter unknowns）

| # | 未知项 | 未确认原因 | 关闭方式 |
|---:|---|---|---|
| 1 | 运行时 JS 可见性、参数/返回值、信号时序 | 只读约束，未加载库/未调用 API | 设备上运行测试小程序 + stub/日志 |
| 2 | JSVideoPlayerProxy 其余 10 个 JQ 方法是否暴露 | 回调中无名字串、.rodata 无独立名、xref 0 | 反汇编工厂/查 JQFunctionTemplate 其它注册路径或运行验证 |
| 3 | VhumanOnline 的 JS 面与用途 | 只有类名与 `_ZTV7JSProxy` 引用 | 运行 import('vhumanonline') 观察导出 |
| 4 | libfalcon 的 dlopen/dlsym 行为 | 仅字符串推断 | strace 或 LD_DEBUG=bindings 只读实验 |
| 5 | app 原子命中是否等于实际调用 | 文本下界、通用词同名 | 逐 app 解字节码 + 动态日志 |
| 6 | JSCVPlayerProxy 下游 | 方法内无直接 BL 边 | 运行验证或 JS 侧包装分析 |
| 7 | 515 个 Proxy 类符号留存的模板 lambda/其它方法控制流 | 未逐函数反汇编 | 按需反汇编 |
| 8 | pkg 之外 app / 其它分区 | 未扫描 | 扩范围扫描 |
| 9 | JQ 方法内部参数校验细节 | 未逐方法展开 | 逐方法反汇编/运行验证 |
