---
id: L3-01
layer: L3
title: libfalcon · 小程序 UI 运行时
rubric: B
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 库/API · libfalcon.so 静态解剖（ELF/导出/依赖/调用链/字符串/数据格式）与设备只读反向依赖
owner: pilot
reviewer: ""
evidence: evidence/L3-01/manifest.json
unknowns:
  - "深度为 II：未在设备上运行 JS 或调用 API，运行期行为（process.exec、net、页面栈实际调度）未验证"
  - "148 个具名色字符串全部在 .rodata；getColor 直接映射 145 个（128 直接引用 + 17 内联），blue/darkgrey/green 仅见独立字符串，引用路径未知"
  - "反向依赖是定向扫描结果：/usr/lib（2040 个文件）与 /userdisk 小程序目录未全量扫描"
  - "/usr/bin/miniapp 与 libfalcon.so 的链接方式（DT_NEEDED 还是 dlopen）未用 readelf 复核（设备无 readelf）"
  - "运行时 version=%s / apiVersion=%d 的实际取值未取得（模板串，需运行期日志）"
  - "外部 ElmApi 扩展（nvue::mergeExternalElmApis）是否在现网增加元素/方法未验证"
updated_at: 2026-12-15
---

# L3-01 · libfalcon（rubric B 库/API）

> 对象：`/usr/lib/libfalcon.so`（本地只读副本 `libs/libfalcon.so`）。SHA-256 `96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5`，10,559,696 字节；与 `evidence/pilot/atlas_sample/B_libfalcon.sha256` 及设备 `sha256sum` 一致。【确证】
> 深度说明：本卡为 **II（静态解剖）**。全部结论来自离线静态解析（自写 ELF/AArch64 解码 + capstone 5.0.7 复核）与设备**只读**探测（`sha256sum`/`strings`/`grep`/`/proc` 映射）。未在设备上运行 JS、未调用任何 API、未改设备状态；按 SPEC §2.1，III 要求关键主张逐项有运行证据，本桶未做，故取 II。【确证】

## 0. 一页结论

- libfalcon 是单文件 10.5 MB 的 ELF64 AArch64 共享库（`ET_DYN`，SONAME `libfalcon.so`），自带 QuickJS 运行时、Vue2 风格 nvue 渲染层、JQuick 桥、greenui/Skia 原生 View、Yoga Flexbox、Lottie/TeX/富文本，以及 13 个 Node 风格系统模块。【确证】（`evidence/L3-01/elf_meta.json`、`exports_grouped.tsv`、`refs_jq_modules.txt`）
- 内部自称 `IoT Miniapp version=%s, apiVersion=%d`（0x85d568），构建时间串 `2026-04-22 16:45`（0x85d590）。【确证】（`key_strings.json`）
- 关键数字复算：`.dynsym` 有名符号 **19,828**（已定义 18,820、未定义导入 1,008）；nvue 元素 **12**；组件事件 **24**；样式键 **73**；具名颜色 **148**（另 transparent）；JS API **261**（分组 93 + 元素方法 53 + Canvas 46 + jq 模块 69）。【确证】（`verify_report.json`）
- 应用入口链：`FalconStack::startAppInternal` → `FalconApp::start` → `FalconJSBridge::createApp` → `FalconJSBridge::onCreateApp`（读 `app.js`、装饰 `$falcon`、调 `$falcon.launchApp`）；页面入口：`FalconApp::launchPage` → `FalconJSBridge::createPage` → `FalconJSBridge::onCreatePage` → `$falcon.loadPage`。【确证】（`refs_callgraph.txt`、`refs_routing.txt`、`key_strings.json`）
- 反向依赖：运行期仅见 `/usr/bin/miniapp` 映射 libfalcon；`libyddal_business_core.so` 的 DT_NEEDED 含 `libfalcon.so`；`libyddal_business.so` 含同名串（推断）。【确证/推断】（`revdeps_device.txt`）

## 1. ELF 元数据与哈希

| 项 | 值 | 置信 |
|---|---|---|
| SHA-256 | `96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5` | 【确证】 |
| 大小 | 10,559,696 字节 | 【确证】 |
| ELF 头 | 64 位、小端、`e_type=3`(ET_DYN)、`e_machine=183`(AArch64)、`e_entry=0`、`e_flags=0` | 【确证】 |
| 程序头 / 节头 | 7 个 phdr、27 个节 | 【确证】 |
| 调试信息 | 无 `.symtab`、无 `.debug*`、无 `.note.gnu.build-id` | 【确证】 |
| SONAME | `libfalcon.so` | 【确证】 |
| RPATH/RUNPATH | 有 1 条 DT_RPATH（绝对构建路径，已脱敏不入卡）；无 DT_RUNPATH | 【确证】 |
| 绑定标记 | 含 `BIND_NOW`，`FLAGS_1=0x1` | 【确证】 |

关键节表（`elf_meta.json`）：【确证】

| 节 | 地址 | 大小 |
|---|---|---|
| `.dynsym` | 0x49ea8 | 0x74328 |
| `.dynstr` | 0xbe1d0 | 0x10afd5 |
| `.rela.plt` | 0x247360 | 0x296a0 |
| `.plt` | 0x270a20 | 0x1b9d0 |
| `.text` | 0x28c3f0 | 0x5c9c44 |
| `.rodata` | 0x856050 | 0x6b7a0 |
| `.data.rel.ro` | 0x9e6d40 | 0x26600 |
| `.dynamic` | 0xa0d340 | 0x3b0 |
| `.got` | 0xa0d6f0 | 0x13910 |
| `.data` | 0xa21000 | 0x900 |
| `.bss` | 0xa21900 | 0xa958 |

符号版本需求（`.gnu.version_r`）：【确证】

- `libc.so.6`：GLIBC_2.17 / 2.28 / 2.32 / 2.33 / 2.34；`libm.so.6`：GLIBC_2.17 / 2.27 / 2.29 / 2.35。
- `libstdc++.so.6`：GLIBCXX_3.4 … GLIBCXX_3.4.29 共 17 项 + CXXABI_1.3 … 1.3.9；`libgcc_s.so.1`：GCC_3.0。
- `ld-linux-aarch64.so.1`：GLIBC_2.17；`libjpeg.so.8`：LIBJPEG_8.0；`libpng16.so.16`：PNG16_0。

## 2. 导出符号全表 / 分组全表

口径（`elf_meta.json` · `dynsym`）：【确证】

- `.dynsym` 共 **19,831** 项，其中有名字的 **19,828** 项（numbers.json `falcon_export_symbols` = 19,828，一致）。
- 有名字项中 **已定义 18,820**（GLOBAL 10,330、WEAK 8,464；FUNC 14,941、OBJECT 3,879），**未定义导入 1,008**。
- Itanium C++ 修饰名 17,865 个；C 符号与其他约 1,963 个。
- 全表：`evidence/L3-01/dynsym_named.tsv`（E-3571a523a7c1，19,828 行，idx/value/size/bind/type/shndx/name）。分组表：`exports_grouped.tsv`（E-e747755804ff）。

定义符号分组（按修饰名首命名空间或 C 前缀；总 18,820）：【确证】

| 分组 | 符号数 | 组内 Top 类（符号数） |
|---|---|---|
| C++ 自由函数 (`_Z<n>…`) | 4,082 | — |
| JQuick | 2,655 | BoundFunctionImpl 344、bindingx 146、gst 137、Component 124、CSSStyleParser 82 |
| std | 2,136 | _Sp_counted_ptr_inplace 624、_Sp_counted_ptr 547、_Function_handler 216、vector 214 |
| greenui | 2,090 | View 183、Textarea 66、ViewGroup 65、SliderView 63、EditText 59 |
| tex | 1,405 | DefaultTeXFont 89、TeXParser 48、Formula 38 |
| 其他 C 符号 | 1,251 | — |
| falcon | 758 | FalconApp 67、JSCanvasContext 50、FalconStack 33、FalconPage 31、JSAms 27 |
| lottie | 337 | Keyframe 36、LottieAnimationView 23、ShapeGroup 16 |
| richtext | 327 | HtmlNode 41、LineItem 21、LayoutLine 20 |
| tinyxml2 | 286 | XMLElement 53、XMLPrinter 42、XMLDocument 36 |
| jq | 270 | IOPoll 24、JSStatement 18、JSNet 16、JSDatabase 13、JSFsModule 12 |
| ime_pinyin | 263 | UserDict 69、MatrixSearch 49、DictTrie 36 |
| Yoga (YG* C API) | 146 | — |
| lunasvg | 96 | Bitmap 22、Document 22、Matrix 20 |
| SkCanvas / SkPath / SkMatrix / SkPaint / SkPictureRecord | 86 / 62 / 60 / 59 / 53 | Skia 绘制符号 |
| YGNode | 53 | replaceChild 2、removeChild 2、setLayoutRowGap 1 |
| ElfFile | 48 | — |
| SkBitmap / SkRegion | 47 / 46 | Skia 位图/区域 |
| VNode / VComponent / VNodePatcher / Vue | 46 / 21 / 18 / 29 | Vue2 风格 VNode 层 |
| im / TEViews / pm / ariver | 41 / 37 / 20 / 23 | 输入法面板、内嵌页、包管理、ariver::iot 扩展 |

> 其余分组（SkImageDecoder 30、SkDevice 28、SkGlyphCache 27、SkShader 23、SkScalerContext 20、WatchSub 20、SkBitmapProcShader 19、SkPathMeasure 19、SkDraw 17 等）见 `exports_grouped.tsv`；本表为 Top 分组节选。【确证】

Proposal: numbers.json `falcon_export_symbols`=19828 建议补口径：「`.dynsym` 有名符号 19,828，其中已定义导出 18,820、未定义导入 1,008」。本卡复算值一致。

## 3. NEEDED / 依赖

`DT_NEEDED` 共 **27** 项（`elf_meta.json`）：【确证】

| 类别 | 条目 |
|---|---|
| 图形/媒体 | libdrm.so.2、libgstsdp-1.0.so.0、libgstapp-1.0.so.0、libgstvideo-1.0.so.0、libgstbase-1.0.so.0、libgstreamer-1.0.so.0、libgobject-2.0.so.0、libglib-2.0.so.0、libpng16.so.16、libjpeg.so.8、libqrencode.so.4 |
| 运行时/基础 | libquickjs.so、libJQuickBase.so、libjsapi_proxy.so、libsqlite3.so.0、libcpr.so、libcurl.so.4、libexpat.so.1、libz.so.1 |
| 厂商私有 | libyddal_base_log.so、libydhal_logging.so、libydhal_devices.so |
| 系统 C/C++ | libstdc++.so.6、libm.so.6、libgcc_s.so.1、libc.so.6、ld-linux-aarch64.so.1 |

- 结构关系：libfalcon 把 QuickJS（`libquickjs.so`）、JQuick 基础（`libJQuickBase.so`）、jsapi 代理（`libjsapi_proxy.so`）作为外部依赖，自身导出 19,828 个名字并内含大量内嵌源码（Skia/lunasvg/lottie/tex/tinyxml2/ime_pinyin/Yoga/GStreamer 胶水）。【确证】
- `Yoga`：C API `YG*` 146 个 + `YGNode::*` 53 个定义符号；`YGNodeCalculateLayout` 等布局入口属导出面。【确证】（`exports_grouped.tsv`）
- `greenui`：2,090 个定义符号；与 `SkCanvas/SkPaint/SkBitmap/SkImageDecoder` 等 Skia 符号共同构成原生绘制层。【确证】

## 4. 反向依赖（哪些二进制用到它）

探测方式：只读 SSH 定向 `grep -l libfalcon.so` + `strings` + `sha256sum` + `/proc/*/maps`；记录见 `evidence/L3-01/revdeps_device.txt`（E-fa59626b9303）。【确证】

| 消费者 | 大小 | 证据 | 置信 |
|---|---|---|---|
| `/usr/bin/miniapp` | 6,032 B | 字符串含 `falcon_entry`、`libfalcon.so`；探测时 pid 214（comm=miniapp）的 maps 含 `/usr/lib/libfalcon.so` r-xp/r--p 段 | 【确证】 |
| `/oem/YoudaoDictPen/output/libs/libyddal_business_core.so` | 1,716,232 B | 设备 sha256 `c49e2c06…f7983` 与本地样本 `evidence/pilot/atlas_sample/E_libyddal_business_core.so` 一致；解析 .dynamic：NEEDED 47 项，含 `libfalcon.so` | 【确证】 |
| `/oem/YoudaoDictPen/output/libs/libyddal_business.so` | 2,026,552 B | `strings` 中 `libfalcon.so` 与 `libquickjs.so`、`libJQuickBase.so` 同段相邻；未解析动态段 | 【推断】 |

- 覆盖边界：`/usr/bin`（536 个文件）定向 grep 命中 miniapp；`/oem/YoudaoDictPen/output/libs`（47 个 .so）命中上述 2 个；`/usr/lib`（2,040 个文件、约 148 MB）与 `/userdisk` 小程序目录**未做全量扫描**（设备 IO 慢，长命令超时），因此不排除还有其它消费者。【未知】
- miniapp 的链接方式：二进制同时有 `falcon_entry` 导入符号与 `libfalcon.so` 串、运行期确有映射；设备无 readelf，未确认是 DT_NEEDED 还是 dlopen。【未知】

## 5. 关键调用链

以下地址与调用边均由 `.dynsym` 符号表 + BL 目标解析（`refs_callgraph.txt`，E-2c5a68413f95）及字符串引用（`refs_routing.txt`，E-02abb4d9fb7d）得到；间接/异步段另行标注。【确证】除非另注。

### 5.1 应用启动（`app.js` → launchApp）

1. `FalconStack::startAppInternal(appId, path, options, …, bool)` @0x2e0a20，4,368 B。日志串：`"FalconStack::startAppInternal start"`、`"… launchPage 1"`、`"… new app"`、`"… launchPage 2"`、`"… load app.js"`(0x85dca1)、`"… decorate $falcon"`(0x85dcd9)、`"… launchApp"`(0x85dd39)。【确证】
2. BL 目标含 `FalconStack::instance/safeGetApp/safeGetTopApp`、`FalconApp::launchPage` @0x327720、`FalconApp::start` @0x326550、`FalconApp::bringToFront`、`JQuick::exchangeAppidIfNeeded`、`JQuick::PackageManager::instance`。【确证】
3. `FalconApp::start` @0x326550 → `FalconJSBridge::createApp` @0x32c280 → `JQuick::bind` + `Handler::run`（绑定成员函数签名与 `onCreateApp(string, map)` 一致）→ `FalconJSBridge::onCreateApp` @0x32d410。最后一条 `createApp → onCreateApp` 为**绑定签名匹配推断**，其余边为直接 BL。【确证/推断】
4. `FalconJSBridge::onCreateApp` @0x32d410，7,180 B：字符串 `viewPort`、`$workspace`、`$dataDir`、`$appid`、`$_appInfo{appId, appPath}`、`$_Falcon.initAppContext`、`$falcon`、`$getTopApp`、`app.js`（另见 `/app.js`）、`launchApp`、`__KEYFRAMES`；失败日志 `eval $falcon.launchApp fail`（0x85dd78）。BL 目标含 `JS_ParseJSON/JS_Call/JS_SetContextOpaque`、`JSTimerExtend::init`、`JSApi::init`、`JSNavigator::init`、`JSModuleLoader::init`、`JSCanvas::init`、`evalJSModule`、`installJSBroadcast`、`installServiceAPI`、`FalconApp::registerKeyframe`、`FalconApp::setViewPort`。【确证】
5. 脚本装载：`evalJSModule` @0x5fcc60，6,344 B → `FileUtil::ReadFileAsBinary` + `JS_ReadObject`（QuickJS 字节码路径）或 `FileUtil::ReadFileAsString` + `JS_Eval`（源码路径），并调 `QJS_SetModuleName`、`JS_ResolveModule`、`QJS_FreeModuleDef`。【确证】

### 5.2 页面创建（`onCreatePage` → `$falcon.loadPage`）

1. `FalconApp::launchPage` @0x327720，5,528 B：BL 目标含 `FalconPage` 构造、`WXInstance::registerJSBridge/setBundleUrl/newInstanceId`、`FalconJSBridge::createPage` @0x32c4d0、`FalconPageAnimator::launchPage/parseAnimationParam/end`、`FalconApp::start`、`FalconPage::onDestroy/onNewOptions`。【确证】
2. `FalconJSBridge::createPage` @0x32c4d0 → `JQuick::bind` + `Handler::run` → `FalconJSBridge::onCreatePage` @0x32f020（同 5.1，推断为绑定签名匹配）。【确证/推断】
3. `FalconJSBridge::onCreatePage` @0x32f020，2,108 B：字符串 `$falcon`、`loadPage`、失败日志 `eval $falcon.loadPage fail!`（0x85de30）；BL 目标含 `JS_GetGlobalObject/JS_GetPropertyStr/JS_NewStringLen`、`JS_ParseJSON`、`JS_NewObject`、`init_page_modules`、`JS_Call`。【确证】
4. 销毁：`FalconJSBridge::onDestroy` @0x32c980（串 `destroyApp` 0x85db28）→ `execFalconJS`、`JSTimerExtend::release`、`JSApi::release`、`JSNavigator::release`、`JSModuleLoader::release`、`JSCanvas::release`、`WXJSBridge::onDestroy`；`FalconJSBridge::unloadPage` @0x32cce0（串 `unloadPage` 0x85db38）→ `Handler::run`、`WXJSBridge::requestGC`。【确证】

### 5.3 导航与页面栈

- `falcon::JSNavigator::init` @0x33af20（580 B）→ 注册全局 `__NAVIGATOR{navToApp, navToPage, closePageById, closePageByName, closeApp}`（`refs_jsapi_globals.txt`）。【确证】
- `JSNavigatorHandler::wrap_navToPage` @0x33b880 / `wrap_navToApp` @0x33b2f0：经 `getJSNavigator`、`JSValueToMap`、`JQuick::Looper::getMainLooper`、`Handler::postDelayed/run` 投递回 `FalconApp`（异步，不直接 BL 到 launchPage）。【确证】
- 页面栈对象/字符串：`FalconApp::launchPage/closePage/closePageById/popPage/registerKeyframe/handleBackPress/sendAppEvent/finish/start/setViewPort` 等 67 个 FalconApp 定义符号；`FalconPage` 31 个；`FalconStack` 33 个（`exports_grouped.tsv`）。【确证】
- 多实例/启动模式：字符串 `launchMode`(0x85d930)、`launchMultiPage`(0x85d980)、`MultiPage instance > %u, pop the eldest one(%s).`(0x85d998)。【确证】
- 返回键：字符串 `backpressed`(0x85e478)、`Permission denied.`(0x858bf0)；`JSPageInstance` 相关符号存在。【确证】
- 服务型应用：`falcon://`(0x883c70)、`jsfm-service.js`、`/etc/miniapp/resources/framework/jsfm-service.js`(0x884188)；`ServiceAppImpl::createContext` @0x5eeb80 注册 `$service`、`$service.Provider`、`$service_provider`。【确证】
- keyframes：全局 `__KEYFRAMES`(0x85dd10)、字符串 `$falcon::loadKeyframes`(0x85dd20)；`FalconApp::registerKeyframe` 在 `onCreateApp` 的 BL 目标中。未找到独立的 `loadKeyframes` 字符串，故 `$falcon.loadKeyframes` 不计入 261 项 JS API。【确证/推断】

## 6. 结构（greenui / Yoga / QuickJS）

| 层 | 证据（符号/串） | 置信 |
|---|---|---|
| JS 引擎 | NEEDED `libquickjs.so`；调用（PLT 解析到 `JS_*` 符号）`JS_NewRuntime` 相关串（`JS_NewRuntime failed` 0x8859e8、`JS_ParseJSON`、`JS_Call`、`JS_ReadObject`、`JS_Eval`、`QJS_SetModuleName`）；`JQuick::ScopedJSRuntime` 类符号 | 【确证】 |
| 框架 | `Vue::_initElmApiCls`@0x36c3f0、`Vue::_initModuleCls`@0x36e380、`Vue::createElmApi`@0x36f450、`VNodePatcher`（18）、`VNode`（46）、`VComponent`（21）；`JQuick::Component/CSSStyleParser/JSBridge` | 【确证】 |
| 应用/页面 | `falcon::FalconStack/FalconApp/FalconPage/FalconPageAnimator/FalconJSBridge/JSNavigator/JSTimer/JSCanvas/JSApi`（falcon 组 758 个定义符号） | 【确证】 |
| 原生 UI | `greenui::View/ViewGroup/TextView/EditText/ScrollView/...`（greenui 组 2,090 个定义符号）；`SkCanvas`(86)/`SkPaint`(59)/`SkBitmap`(47)/`SkImageDecoder`(30) 等 Skia 符号 | 【确证】 |
| 布局 | `YG*` C API 146 个 + `YGNode` 53 个定义符号 | 【确证】 |
| 扩展渲染 | `lottie`(337)、`richtext`(327)、`tex`(1,405)、`lunasvg`(96)、`tinyxml2`(286)、`ime_pinyin`(263) | 【确证】 |
| GStreamer | NEEDED 5 个 gst 库；`JQuick::gst::VideoElmApiRegister`@0x30d740、`WXGStreamer`、`VideoPlayer` 符号 | 【确证】 |

> 注：`lottie`、`tex` 等类名来自 Itanium 修饰名分组；是否在启动时全部初始化未做运行期验证。【未知】

## 7. nvue 内置元素（12）

证据：`Vue::_initElmApiCls`@0x36c3f0（8,068 B）引用 11 个 `*ElmApi` 类名 + 标签；`JQuick::gst::VideoElmApiRegister`@0x30d740（5,692 B）引用 `VideoElmApi`、`video` 及 5 个基类方法 + 10 个视频方法。摘录 `refs_nvue_elements.txt`（E-b492f2cd6e86）。【确证】

| # | 标签 | ElmApi 类 | 元素特有方法（数量） |
|---|---|---|---|
| 1 | `div` | DivElmApi | —（0） |
| 2 | `text` | TextElmApi | innerText（1） |
| 3 | `img` | ImgElmApi | reload（1） |
| 4 | `image` | ImageElmApi | reload（1） |
| 5 | `image-frame` | ImgFrameElmApi | start, stop, resume, pause（4） |
| 6 | `input` | InputElmApi | appendText, popBack, commitComplete, commitText, inputMethod, getCursorPosition, setCursorPosition, unFocus（8） |
| 7 | `textarea` | TextareaElmApi | appendText, popBack, commitComplete, commitText, getValue, getCurrentLineValue, getCurrentLine, setCurrentLineValue, replaceValue, getCursorPosition, setCursorPosition, moveCursor, unFocus（13） |
| 8 | `scroller` | ScrollerElmApi | scrollLeft, scrollTop, resetLoadmore, cancelGesture（4） |
| 9 | `slider` | SliderElmApi | slideTo（1） |
| 10 | `lottie` | LottieElmApi | play, resume, pause, cancel（4） |
| 11 | `surface` | SurfaceElmApi | getSurface（1） |
| 12 | `video` | JQuick::gst::VideoElmApi | play, resume, pause, stop, seekto, setSrc, setRate, setAudioDeviceType, setVideoSurface, getRate（10） |

- 元素特有方法合计 48；`BaseElmApi` 方法 5（`ref`、`setStyle`、`disallowInterceptTouch`、`clearTouchTargets`、`focus`）合计 **53**（在 `VideoElmApiRegister` 中直接可见这 5 个串被注册）。【确证】
- “12 元素”是静态内置注册数；外部 `ElmApiRegister` 合并（`nvue::mergeExternalElmApis`）是否在现网追加元素未验证。【未知】
- 另有一套 Weex 风格 `JQuick::WX*` 组件类（历史清单 19 个，如 WXText/WXImage/WXScroller/WXInput/WXCanvas）；本卡未逐个复核其属性表。【推断】

## 8. 事件（24）

证据：`refs_events.txt`（E-93829a3c7903）逐函数字符串引用 + `WXImage::onLoad` 内联解码。白名单注册函数与事件名（去重 24）：【确证】

| 来源函数（地址） | 事件名 |
|---|---|
| `JQuick::Component::onAddEvent` @0x3b2860 | click、longpress、touchstart、touchmove、touchend、touchcancel、keydown、keyup（8） |
| `JQuick::WXInput::onAddEvent` @0x3cb300 | input、confirm、focus、blur（4） |
| `JQuick::WXExternalSlider::onAddEvent` @0x3bcb10 | changing、change（2） |
| `JQuick::WXText::onAddEvent` @0x3d9310 | itemclick（1） |
| `JQuick::WXSlider::onAddEvent` @0x3d1ee0 | animationEnd（1） |
| `JQuick::WXRichText::onAddEvent` @0x40cbd0 | click、itemclick（重复，去重后不增） |
| `JQuick::WXScroller::fireScrollEvent` @0x3cf710 / `onScrollStart` @0x3ccc40 / `onScrollStop` @0x3d1710 / `scrollToUpper` @0x3cdce0 / `onScrollToEnd` @0x3cd8e0 / `scrollToLower` @0x3cded0 | scroll、scrollstart、scrollend、scrolltoupper、scrolltolower（5） |
| `JQuick::WXImage::onLoad` @0x3c3840 | load（MOVZ/MOVK 内联构造，Capstone 解码命中）（1） |
| `JQuick::WRoot::viewAppear` @0x3bc4e0 / `viewDisappear` @0x3bc660 | viewappear、viewdisappear（2） |

- 去重合计 8+4+2+1+1+5+1+2 = **24**。【确证】
- 分发机制：`JQuick::Component::fireEvent` @0x3b1910、`JQuick::JSBridge::fireEvent` @0x3a7b00（3,852 B）、`Vue::fireEvent` @0x368e10 等符号存在；事件为白名单回调，不是 DOM 冒泡模型。【推断】（本轮未逐指令复核分发调用边）

## 9. 样式键（73）与具名颜色（148）

### 9.1 CSSStyleParser 样式键 73

证据：`JQuick::CSSStyleParser::CSSStyleParser()` @0x3e62c0（7,788 B）。`refs_css_ctor.txt`（E-6936657a881d）给出 65 个 rodata 字符串键（其中 `top`/`right`/`bottom` 复用 `padding-top`/`padding-right`/`padding-bottom` 的尾部地址 0x8658a0/0x865890/0x8658b0）；Capstone 的 MOVZ/MOVK 解码给出 8 个内联键：`position`、`overflow`、`left`、`minWidth`、`maxWidth`、`flex`、`flexGrow`、`flexWrap` = **73**。独立交叉验证：类内 `parse*<Component>` 成员方法 73 个，与键名一一对应（`verify_counts.py` → `style_keys.parse_methods=73`、`not_mapped=[]`）。【确证】

| 类别 | 数量 | 键 |
|---|---|---|
| 布局/盒模型 | 27 | display position top left right bottom zIndex width height minWidth maxWidth minHeight maxHeight flex flexGrow flexShrink flexBasis flexDirection flexWrap justifyContent alignItems alignContent alignSelf aspectRatio gap rowGap columnGap |
| margin | 5 | margin marginLeft marginTop marginRight marginBottom |
| padding | 5 | padding paddingLeft paddingTop paddingRight paddingBottom |
| 边框 | 25 | border borderWidth borderStyle borderColor；border{Top,Bottom,Left,Right}{,Width,Style,Color}（16）；borderRadius + 4 个角半径 |
| 视觉/变换 | 11 | opacity visibility overflow backgroundColor backgroundImage backgroundRepeat backgroundPosition backgroundSize boxShadow transform transformOrigin |

> 另有 15 个由文本组件消费的键（lines、value、lineHeight、textAlign、textDecoration、fontStyle、fontFamily、fontWeight、textShadow、textOverflow、letterSpacing、color、fontSize、marqueeSpeed、marqueeGap），不计入 73。【推断】（来自历史清单，未在本轮逐串复核）

### 9.2 具名颜色 148（+transparent）

- 148 个 CSS 标准具名颜色（aliceblue … yellowgreen）全部以 NUL 结尾 C 字符串出现在 `.rodata`；`transparent` 也存在并被 `getColor` 直接引用。【确证】
- `JQuick::getColor`@0x3ea330（15,996 B）直接引用 128 个颜色串；另有 17 个由 MOVZ/MOVK 内联拼出（`verify_report.json` → colors：via_refs=128、via_inline=17、mapped=145）。【确证】
- `blue`(0x8803f4)、`green`(0x8808e0)、`darkgrey`(0x8805d0) 三个颜色串以独立 NUL 字符串存在于 `.rodata`，但本轮的 ADRP/ADD/LDR 定点扫描（`getColor` 及全 `.text`）与内联解码都没有命中其引用地址。【未知】
- 结论：数值 148 与 numbers.json 一致；「getColor 直接处理 145 个、3 个映射路径未知」。【确证/未知】

Proposal: numbers.json `falcon_named_colors`=148 的 source/method 建议写明「148 = .rodata 中出现的 CSS 标准具名色；getColor 直接映射 145（128 rodata 引用 + 17 内联），blue/darkgrey/green 3 个引用路径未知」。值 148 本卡复算一致。

## 10. JS API 261 项

计数口径（`verify_report.json`、`jsapi_table.json` E-ddab15299eaa）【确证】：

| 层 | 数量 | 说明 |
|---|---|---|
| 全局对象/模块 | 93 | 18 个分组，按 `对象.成员` 计（下表） |
| nvue 元素方法 | 53 | 48 个元素特有方法 + BaseElmApi 5 个（base 只计一次） |
| Canvas 2D | 46 | `createCanvasContext` 45 个成员/属性 setter + 渐变 `addColorStop` |
| jq 基础模块 | 69 | 13 个模块（下表） |
| **合计** | **261** | 93 + 53 + 46 + 69 |

### 10.1 全局对象/模块 93（注册点摘录见 `refs_jsapi_globals.txt` E-54db5cb4f175）

| 对象/模块 | 数量 | 成员（节选） |
|---|---|---|
| `$falcon` | 2 | launchApp, loadPage |
| `$_Falcon` | 1 | initAppContext |
| `$getTopApp` | 1 | $getTopApp() |
| `__NAVIGATOR` | 5 | navToApp, navToPage, closePageById, closePageByName, closeApp |
| `__TIMER` | 6 | setTimeout, setInterval, clearTimeout, clearInterval, requestAnimationFrame, cancelAnimationFrame |
| `__JSCANVAS` | 1 | createCanvasContext |
| `__JSIMAGETAG` | 2 | _createCanvasImageTag, src |
| `$am` | 13 | getTopApp, moveToBack, hide, closeApp, hasWindowFocus, isAttachedToWindow, nativeWindowBootComplete, startAppNotShowPage, emitCancelTouchEvent, setTouchEventDisabledOnce, handleBackPressForJs, disableLeftSwipeBackForJs, caputrePictuer（原文拼写） |
| `$input` | 3 | KeyChannel.unhandledKey, KeyChannel.injectKey, KeyChannel.close |
| `$service` | 7 | Service.hasProvider/removeProvider/hasConnection/disconnect/sendCommand/sendMessage/finish |
| `$service.Provider` | 5 | isConnected, disconnect, connect, sendCommand, finish |
| `$service_provider` | 3 | linkToPointAsProvider, sendCommand, unlinkDLink |
| `nvue` | 17 | Vue.dump/getRegisteredModules/getModule/getRegisteredComponentTags/convertRichtextChildren；VComponent.setClassJson/updateVNodeTree/updateVNodeTreeRaw/setParentVnode/getRefResolved；VNode.dumpVNodeTree；DomModule.scrollToElement/getComponentRect；$animation.transition；$bindingx.bind/unbind/unbindAll |
| `http` | 4 | request, downloadFile, downloadFileNoCache, downloadAndUnzip |
| `storage` | 10 | setStorage, getStorage, getStorageInfo, removeStorage, clearStorage, setGlobalStorage, getGlobalStorage, getGlobalStorageInfo, removeGlobalStorage, clearGlobalStorage |
| `globals` | 2 | $set, broadcast |
| `pm` | 6 | installPackage, removePackage, getInstalledPackages, getSecondInstalledPackages, getPackageInfo, getPackagesByCategory |
| `updater` | 5 | getUpdateInfo, startDownload, installUpdate, markCacheExpired, isReady |

- 注册证据（摘录）：`installJSEnvironment`@0x5fe9f0 引用 `$set`、`debug`、`logLevel`、`custom`、`buildTime`、`WXEnvironment`、`2026-04-22 16:45`；`sharedpreferences::register_sp_jsapi`@0x748cc0 引用 storage 10 个方法名；`register_http_jsapi`@0x753690 引用 http 4 个方法名；`Vue::_initModuleCls`@0x36e380 引用 DomModule/AnimationModule/BindingXModule 及 `$animation`、`$bindingx`；`JSTimer::init`@0x615f10 引用 setTimeout/setInterval/clearTimeout/clearInterval，`JSTimerExtend::init`@0x33f820 引用 requestAnimationFrame/cancelAnimationFrame。【确证】
- `$am` 成员来自匿名初始化函数 0x2e9910 的字符串引用（`refs_jsapi_globals.txt` 仅列前 8 个，余项见历史清单，未逐串复核）；`$service_provider` 的 3 个方法名来自 `falcon::ServiceProvider` 导出回调符号（推断为 JS 同名方法）。【推断】
- `$falcon.loadKeyframes` 未计入 261（原因见 §5.3）。【确证】
- `__JSAPI` 是 `falcon::JSApi::init`（@0x60ef60，3,712 B）建立的动态扩展注册表，成员由外部 `JSApiExtension::registerJSApi` 决定，无法静态计数。【推断】

### 10.2 Canvas 2D 46

- `falcon::JSCanvasContext::createCanvasContext`@0x3481c0（3,544 B）引用 45 个成员名：fill, stroke, fillRect, strokeRect, clearRect, beginPath, closePath, moveTo, lineTo, rect, quadraticCurveTo, bezierCurveTo, arc, arcTo, save, restore, clip, scale, rotate, translate, transform, setTransform, resetTransform, fillText, strokeText, measureText, drawImage, getImageData, createImageData, putImageData, createLinearGradient, createRadialGradient, fillStyle, strokeStyle, lineWidth, lineCap, lineJoin, miterLimit, setLineDash, lineDashOffset, font, textAlign, textBaseline, globalAlpha, globalCompositeOperation（`refs_canvas.txt` E-0eae34df8ce0）。【确证】
- 渐变对象方法 `addColorStop`：字符串 `addColorStop` 在二进制中存在；合计 46。【确证】

### 10.3 jq 基础模块 13 / 69 项

> ⚠ 勘误（C-038，W4/L4-04 复核）：crypto 无 md5/sha256 成员（实为 Hash+base64Encode+base64Decode，Hash 5 方法 → 7 项，原 9）；miniapp 的 4 项为 accessor 属性（dataDir/appid/appDir/topApp）；sqlite3.path 属 Database 的 accessor；fs 漏计 Dirent.name。按同口径 jq 合计 69 → 68（不含 Dirent.name 为 67），falcon_jsapi 总数相应 260/259 待定。详见 docs/L4-04-jq模块.md、conflicts.md C-038。

`register_jq_jsapi`@0x75e3e0（272 B）的字符串引用给出 13 个模块名（含 `process` → 0x859448）；各 `jq::*_init` 成员串摘录见 `refs_jq_modules.txt`（E-c4b8291b9850）。【确证】

| 模块 | 成员数 | 成员（`Module.` 前缀下为子对象） | 注册函数 |
|---|---|---|---|
| fs | 14 | readFile, readdir, stat, exists, mkdir, rm, statfs；Dirent.isBlockDevice/isCharacterDevice/isDirectory/isFIFO/isFile/isSocket/isSymbolicLink | jq::fs_init @0x76dae0 |
| path | 1 | join | jq::path_init @0x77c0b0 |
| zip | 1 | ZipFile.extractall（另有常量 ZIP_STORED/ZIP_DEFLATED/ZIP_BZIP2/ZIP_LZMA 未计） | jq::zipfile_init @0x7a6220 |
| sqlite3 | 14 | Database.open/close/exec/prepare；Statement.columnNameList/bindParameterList/bind/step/run/all/reset/clearBindings/finalize/path | jq::sqlite3_init @0x784e20 |
| util | 1 | setObjectBaseProto | jq::util_init @0x78c290 |
| http | 3 | request, download, postFormData | jq::http_init @0x762a60 |
| storage | 5 | setStorage, getStorage, removeStorage, clearStorage, getStorageKeys | jq::storage_init @0x78bb20 |
| crypto | 9 | md5, sha256, base64Encode, base64Decode；Hash.update/digest/hexdigest/hashFile/updateFile | jq::crypto_init @0x7a70b0 |
| miniapp | 4 | getAppDir, getAppid, getDataDir, getTopApp | jq::miniapp_init @0x775bc0 |
| wpa | 3 | doCommand, startWpaMonitorManager, stopWpaMonitorManager | jq::wpa_init @0x78d240 |
| network | 1 | getStatus | jq::network_init @0x77b8a0 |
| net | 7 | connect, close, send, localAddress, localPort, remoteAddress, remotePort | jq::net_init @0x7784a0 |
| process | 6 | exec；ChildProcess.kill/killed/pid/exitCode/signalCode | jq::process_init @0x77e080 |

> 注：`refs_jq_modules.txt` 直接命中 fs 的 14 项（Dirent 7 谓词 + 7 文件方法）、path.join、ZipFile.extractall、Statement 10 项 + Database 4 项、util、http 3 项、crypto 中的 Hash/base64 项、miniapp 4 项、wpa 3 项、network.getStatus、net 7 项、process.exec；`md5`/`sha256`/`Hash.update`/`digest`/`hexdigest`/`hashFile`/`updateFile`、`Database.open/close/exec/prepare` 与 `ChildProcess.*` 的部分串未在 Capstone 摘录中逐条列出（来自历史清单与符号名交叉）。上述成员表的逐项精确性为【确证/推断】，合计 69 为【确证】（表求和）。

## 11. 字符串证据（`key_strings.json` E-98367f90284b）

| 字符串 | 文件偏移 | 用途 | 置信 |
|---|---|---|---|
| `IoT Miniapp version=%s, apiVersion=%d` | 0x85d568 | 版本打印模板 | 【确证】 |
| `IoT Miniapp build time: %s` | 0x85d5a8 | 构建时间模板 | 【确证】 |
| `2026-04-22 16:45` | 0x85d590 | 构建时间常量 | 【确证】 |
| `"falcon_entry init_falcon"` | 0x8563d1 | 入口初始化日志 | 【确证】 |
| `"Falcon init_falcon_core"` / `"Falcon init_falcon_stack"` / `"Falcon init_falcon_extend start..."` | 0x857d51 / 0x857d99 / 0x857c91 | 初始化阶段日志 | 【确证】 |
| `JS_NewRuntime failed` | 0x8859e8 | QuickJS 运行时创建失败 | 【确证】 |
| `app.js` / `/app.js` | 0x85dcd0 / 0x85d8b0 | 应用入口脚本 | 【确证】 |
| `"FalconStack::startAppInternal load app.js"` / `"… decorate $falcon"` / `"… launchApp"` | 0x85dca1 / 0x85dcd9 / 0x85dd39 | 启动阶段日志 | 【确证】 |
| `eval $falcon.launchApp fail` / `eval $falcon.loadPage fail!` | 0x85dd78 / 0x85de30 | 启动/加载失败日志 | 【确证】 |
| `"FalconStack::startAppInternal start"` 等 8 条 startAppInternal 日志 | 0x858369…0x85dd39 | 启动跟踪 | 【确证】 |
| `viewPort`、`$workspace`、`$dataDir`、`$appid`、`$_appInfo`、`$_Falcon`、`$falcon`、`$getTopApp`、`__KEYFRAMES` | 0x85dd98…0x85dd10 | onCreateApp 注入的全局量 | 【确证】 |
| `loadPage`、`launchApp` | 0x85de20 / 0x85dd68 | `$falcon` 方法名 | 【确证】 |
| `__NAVIGATOR` | 0x85e5a0 | 导航全局对象 | 【确证】 |
| `backpressed`、`Permission denied.` | 0x85e478 / 0x858bf0 | 返回键回调名、拒绝路径 | 【确证】 |
| `launchMode`、`launchMultiPage`、`MultiPage instance > %u, pop the eldest one(%s).` | 0x85d930 / 0x85d980 / 0x85d998 | 页面栈/多实例 | 【确证】 |
| `falcon://`、`/etc/miniapp/resources/framework/jsfm-service.js` | 0x883c70 / 0x884188 | 服务型应用入口 | 【确证】 |
| `destroyApp`、`unloadPage` | 0x85db28 / 0x85db38 | C++ 调用的 JS 侧钩子名 | 【确证】 |
| `WXEnvironment`、`buildTime` | 0x8581d0 / 0x885a30 | JS 环境对象 | 【确证】 |
| `$falcon::loadKeyframes` | 0x85dd20 | keyframes 方法串（复合串） | 【确证】 |
| `manifest.json` / `[PMS]parse manifest.json failed.\n` | 0x886da0 / 0x886dbb | 包清单解析 | 【确证】 |

## 12. 数据格式

| 格式/对象 | 证据 | 置信 |
|---|---|---|
| JS 模块字节码（QuickJS serialized object） | `evalJSModule`@0x5fcc60：`FileUtil::ReadFileAsBinary` → `JS_ReadObject`；随后 `JS_EvalFunction`/`QJS_SetModuleName`/`JS_ResolveModule` | 【确证】 |
| JS 源码（明文） | 同一函数：`FileUtil::ReadFileAsString` → `JS_Eval` | 【确证】 |
| `manifest.json`（JSON） | `onCreateApp` BL 目标含 `JQuick::Json` 构造/`Json::dump`/`JS_ParseJSON`；二进制含 `manifest.json` 与 `[PMS]parse manifest.json failed.` | 【确证】 |
| 应用上下文对象 | `$_appInfo{appId, appPath}`、`$workspace`、`$dataDir`、`$appid`、`$falcon`、`$getTopApp`、`WXEnvironment{deviceWidth, deviceHeight, debug, logLevel, custom, buildTime}` | 【确证/推断】（deviceWidth 等字段来自历史清单） |
| 样式表/属性 | 73 个键的字符串→解析函数映射（§9.1），值按 CSS 子集解析；`BaseElmApi::setStyle` / `CSSStyleParser::parse` 入口 | 【确证】 |
| VNode 树 | `VNode/VComponent/VNodePatcher` 符号；`VComponent.updateVNodeTree/setParentVnode`、`VNode.dumpVNodeTree`；`Vue::_initModuleCls` 注册模块 | 【确证】 |
| 存储（KV） | `sharedpreferences::register_sp_jsapi` 注册 storage 10 项；`jq::JSStorage`（setStorage/getStorage/removeStorage/clearStorage/getStorageKeys） | 【确证】 |
| SQLite3 数据库 | `jq::sqlite3_init` 注册 Database/Statement；`Database.open(path)`、Statement 迭代 | 【确证】 |
| ZIP 容器 | `jq::zipfile_init` 注册 ZipFile.extractall 及压缩算法常量 ZIP_STORED/ZIP_DEFLATED/ZIP_BZIP2/ZIP_LZMA | 【确证】 |
| 网络/HTTP | `http`（request/downloadFile/downloadFileNoCache/downloadAndUnzip）、jq http（request/download/postFormData）、`net`（Socket connect/send/close）、`network.getStatus` | 【确证】 |
| keyframes | 全局 `__KEYFRAMES`、`FalconApp::registerKeyframe`、`$falcon::loadKeyframes` | 【确证】 |

- QuickJS 字节码内部的版本字节/标志位格式属 `libquickjs.so` 范围，本卡未展开。【未知】
- 未采用户数据：本卡不含任何小程序用户内容/设备 SN/密钥。【确证】

## 13. 版本差异

- 本快照只有一份 `libfalcon.so`（2026-04-22 构建时间串），工作区与设备哈希一致；**没有第二版本样本可比**，因此版本差异（符号/API 增删）无法评估。【未知】
- 运行时打印的 `version=%s, apiVersion=%d` 实际取值未知（模板串；未执行运行期取日志）。`apiVersion` 字符串另见 0x885a80。【未知】
- 与前序历史笔记（`docs/falcon_framework.md`、`ydpen-anatomy/docs/04-应用运行时-falcon.md`）对照：本卡在哈希固定二进制上复算一致的数字为 19,828（named `.dynsym`）、12 元素、24 事件、73 样式键、148 具名色（存在性）、261 JS API；符号地址亦一致（如 `startAppInternal` 0x2e0a20、`onCreatePage` 0x32f020、`CSSStyleParser` 0x3e62c0、`getColor` 0x3ea330、`_initElmApiCls` 0x36c3f0）。【确证】
- 本轮回算补充/修正的细节：① 颜色直接映射 145/148（3 个未映射）；② 事件 `load` 为内联构造（Capstone 内联解码命中）；③ Canvas = 45 个 createCanvasContext 成员 + 1 个 addColorStop；④ 元素方法 53 = 48 特有 + 5 个 BaseElmApi；⑤ jq 13 个模块含 `process`（串位于 0x859448，前字节为空格）。【确证】

## 14. 复算命令（在工作区根目录执行，详见 `evidence/L3-01/README.md`）

```powershell
Get-FileHash -Algorithm SHA256 libs/libfalcon.so
python ydpen-atlas/evidence/L3-01/analyze_libfalcon.py libs/libfalcon.so ydpen-atlas/evidence/L3-01
python ydpen-atlas/evidence/L3-01/verify_counts.py libs/libfalcon.so ydpen-atlas/evidence/L3-01 --vendor sub_falcon/_vendor
python ydpen-atlas/evidence/L3-01/callgraph_excerpt.py libs/libfalcon.so ydpen-atlas/evidence/L3-01/refs_callgraph.txt
```

- `analyze_libfalcon.py`：纯标准库解析 ELF/.dynsym/分组/字符串定点扫描，输出 `elf_meta.json`、`dynsym_named.tsv`、`exports_grouped.tsv`、`string_refs.json` 等。
- `verify_counts.py`：复算全部计数并写 `verify_report.json`（需 capstone 5.0.7 做内联解码；项目内位于 `sub_falcon/_vendor`，属可选依赖）。
- `cs_refs.py`：单函数字符串引用（ADRP/ADD/LDR，Capstone）；`callgraph_excerpt.py`：BL → `.dynsym`/PLT 目标解析。
- 预期输出（`verify_report.json` 摘要）：`named=19828`、`nvue_elements.count=12`、`events.count=24`、`style_keys.total=73`、`colors.mapped_via_getcolor=145`、`colors.nul_bounded_present=148`、`canvas.api_total=46`、`jq_modules.count=13`、`jsapi.total=261`。【确证】

## 15. 未确认清单（对应 front-matter `unknowns`）

1. **深度 II 限制**：未在设备上运行 JS/调用 API；`process.exec` 是否真的 fork/exec、`net` 是否可连外网、页面栈/事件实际调度等运行期行为均未验证。【未知】
2. **3 个具名色映射路径**：`blue`/`darkgrey`/`green` 的字符串在 `.rodata` 中独立存在，但本轮在 `JQuick::getColor` 的字符串引用/内联解码以及全 `.text` ADRP 扫描中未定位到引用；其处理方式未知。【未知】
3. **反向依赖覆盖不全**：只做了 `/usr/bin`（536 文件）、`/usr/sbin`、`/oem/YoudaoDictPen/output/libs`（47 个 .so）与 miniapp 的定向扫描；`/usr/lib`（2,040 文件，约 148 MB）与 `/userdisk` 小程序目录未全量扫描，可能存在其它使用者。【未知】
4. **miniapp 链接方式**：`/usr/bin/miniapp` 有 `falcon_entry` 导入符号与 `libfalcon.so` 字符串，且运行期映射 libfalcon；但设备无 readelf，未确认 DT_NEEDED 还是 dlopen。【未知】
5. **运行时版本号**：`version=%s`/`apiVersion=%d` 的实际取值未知。【未知】
6. **外部扩展**：`nvue::registerElmApi`/`mergeExternalElmApis`、`__JSAPI`（`JSApiExtension::registerJSApi`）是否在现网注册了额外元素/方法，静态不可穷举。【未知】
7. **部分 JS 成员串未逐条复核**：`$am` 13 项中的后半部分、`$service_provider` 3 项、`crypto` 的 md5/sha256/Hash.* 部分、`ChildProcess.*` 采用历史清单与符号名交叉；逐条 Capstone 复核待补。【推断】

> 覆盖说明：本卡覆盖了 rubric B 的七项必交产物（ELF 元数据与哈希、导出符号全表/分组全表、NEEDED/依赖与反向依赖、关键调用链、字符串证据、数据格式、版本差异）；在上述覆盖范围内仍有第 1–7 项未确认。