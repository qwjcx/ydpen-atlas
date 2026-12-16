# L3-01 libfalcon · 证据包（evidence/L3-01）

- **对象**：`libfalcon.so`（设备路径 `/usr/lib/libfalcon.so`；本地只读副本 `libs/libfalcon.so`）。
- **锚定哈希**：SHA-256 `96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5`，大小 10,559,696 B。与 `evidence/pilot/atlas_sample/B_libfalcon.sha256` 及设备 `sha256sum` 三方一致。
- **Tier 1（公开脱敏）**：本目录全部为派生文本/JSON/TSV/脚本，不含二进制本体、不含设备 SN、密钥、构建绝对路径。
- **快照**：SNAP-2026-12-15（设备检查时间为本试点窗口；设备内核 Linux 5.10.160 aarch64）。

## 一、复现命令（cwd = 工作区中同时含 `libs/` 与 `ydpen-atlas/` 的目录；以下均为相对路径）

```powershell
# 0) 哈希核对
Get-FileHash -Algorithm SHA256 libs\libfalcon.so
# 期望 96F5B1F99C4C69EDF8237FFE9F0BD64DFCA74A0D34F2B81A6B7B5B4316FCB7E5

# 1) ELF 元数据 / dynsym 全表 / 分组表 / 字符串引用与内联字符串
python ydpen-atlas\evidence\L3-01\analyze_libfalcon.py libs\libfalcon.so ydpen-atlas\evidence\L3-01

# 2) 数字复算（需 capstone 5.0.7；本项目放在项目内的 sub_falcon/_vendor）
python ydpen-atlas\evidence\L3-01\verify_counts.py libs\libfalcon.so ydpen-atlas\evidence\L3-01 --vendor sub_falcon\_vendor

# 3) 单函数字符串引用（ADRP/ADD/LDR，Capstone 5.0.7）
python ydpen-atlas\evidence\L3-01\cs_refs.py libs\libfalcon.so 0x36c3f0 --vendor sub_falcon\_vendor

# 4) 调用关系摘录（BL → .dynsym / PLT）
python ydpen-atlas\evidence\L3-01\callgraph_excerpt.py libs\libfalcon.so ydpen-atlas\evidence\L3-01\refs_callgraph.txt

# 5) 第三方样本 NEEDED 解析
python ydpen-atlas\evidence\L3-01\parse_needed_sample.py ydpen-atlas\evidence\pilot\atlas_sample\E_libyddal_business_core.so
```

脚本只依赖 Python 3 标准库；`verify_counts.py` 与 `cs_refs.py` 的内联短字符串解码使用 capstone 5.0.7（第三方，未随包分发；无 capstone 时 `verify_counts.py` 会把内联项标成未验证）。

## 二、产物清单（manifest.json 为正式索引）

| 文件 | 说明 | replay/recorded |
|---|---|---|
| `elf_meta.json` | ELF 头、程序头、节表、`.dynamic`（NEEDED/SONAME/FLAGS）、`.gnu.version_r`、dynsym 计数。RPATH 已脱敏为 `<redacted:build-rpath …>` | replay |
| `dynsym_named.tsv` | `.dynsym` 全量有名符号（19,828 行；idx/value/size/bind/type/shndx/name） | replay |
| `exports_grouped.tsv` | 18,820 个定义符号按命名空间/前缀分组 + 组内 Top 类 | replay |
| `funcs_of_interest.json` | 关键函数符号（名/地址/大小） | replay |
| `string_refs.json` / `inline_strings.json` | 纯 stdlib 解码器在关键函数中的字符串引用与 MOVZ/MOVK 候选 | replay |
| `refs_*.txt` | Capstone 精确解码的字符串引用摘录（元素/事件/样式/颜色/路由/jq 模块/JSAPI/Canvas/调用关系） | replay |
| `refs_callgraph.txt` | 关键函数 BL 目标（解析到符号名） | replay |
| `key_strings.json` | 关键字精确 NUL 字符串 + 文件偏移（构建/版本/路由/日志串） | replay |
| `verify_report.json` | 复算结果（见下节） | replay |
| `jsapi_table.json` | 261 项 JS API 的明细表（分组/元素/Canvas/jq），用于求和复算 | 静态整理（derived） |
| `revdeps_device.txt` | 设备只读探测记录：哈希、/proc 映射、定向前向 grep | recorded |

## 三、复算结果摘录（verify_report.json）

```
sha256 96f5b1f9…7e5    size 10559696
dynsym entries 19831 -> named 19828; defined 18820 (global 10330 / weak 8464); undefined 1008; mangled 17865
nvue elements 12: DivElmApi ImageElmApi ImgElmApi ImgFrameElmApi InputElmApi LottieElmApi ScrollerElmApi SliderElmApi SurfaceElmApi TextElmApi TextareaElmApi VideoElmApi
events 24: 23 个命中 refs_events.txt + load（WXImage::onLoad 内联解码命中）
style keys: rodata 65 + inline 8 = 73；CSSStyleParser 的 parse*<Component>() 成员方法同为 73
  inline 8: flex flexGrow flexWrap left maxWidth minWidth overflow position
colors: 标准 CSS 具名色 148 全部以 NUL 结尾字符串存在于 .rodata；getColor 直接映射 145（rodata 引用 128 + 内联解码 17），未映射 3: blue darkgrey green；transparent 存在
canvas: createCanvasContext 注册 45 项 + addColorStop = 46
jq modules 13: fs path zip sqlite3 util http storage crypto miniapp wpa network net process
jsapi: groups 93 + elements 53(=48+BaseElmApi 5) + canvas 46 + jq 69 = 261
```

## 四、关键证据摘录

### 4.1 版本与结构字符串（key_strings.json）
- `IoT Miniapp version=%s, apiVersion=%d` @0x85d568；`IoT Miniapp build time: %s` @0x85d5a8；构建时间串 `2026-04-22 16:45` @0x85d590。
- 初始化日志：`"falcon_entry init_falcon"` @0x8563d1、`"Falcon init_falcon_core"` @0x857d51、`"Falcon init_falcon_stack"` @0x857d99、`"Falcon init_falcon_extend start..."` @0x857c91。
- 源码路径（相对，仅作模块归属）：`framework/core/jquick_falcon/falcon/app/FalconJSBridge.cpp`、`framework/jquick_falcon/app/FalconStack.cpp`。

### 4.2 路由/页面栈（refs_routing.txt、refs_callgraph.txt）
- `FalconStack::startAppInternal` @0x2e0a20 / 4368 B：日志串 `"FalconStack::startAppInternal start"`、`"… launchPage 1"`、`"… new app"`、`"… launchPage 2"`、`"… load app.js"` @0x85dca1、`"… decorate $falcon"` @0x85dcd9、`"… launchApp"` @0x85dd39；BL 目标含 `FalconStack::instance/safeGetApp/safeGetTopApp`、`FalconApp::launchPage`、`FalconApp::start`、`FalconApp::bringToFront`。
- `FalconApp::start` @0x326550 → `FalconJSBridge::createApp` @0x32c280 → `JQuick::bind` + `Handler::run`（绑定签名与 `onCreateApp` 一致）→ `FalconJSBridge::onCreateApp` @0x32d410。
- `FalconJSBridge::onCreateApp`：字符串 `viewPort`、`$workspace`、`$dataDir`、`$appid`、`$_appInfo{appId,appPath}`、`$_Falcon.initAppContext`、`$falcon`、`$getTopApp`、`app.js`、`launchApp`、`__KEYFRAMES`；BL 目标含 `JS_ParseJSON/JS_Call/JS_SetContextOpaque`、`JSTimerExtend::init`、`JSApi::init`、`JSNavigator::init`、`JSModuleLoader::init`、`JSCanvas::init`、`evalJSModule`、`installJSBroadcast`、`installServiceAPI`、`FalconApp::registerKeyframe`。
- `FalconApp::launchPage` @0x327720 → `FalconJSBridge::createPage` @0x32c4d0 →（bind/Handler::run）→ `FalconJSBridge::onCreatePage` @0x32f020；onCreatePage 字符串 `$falcon`、`loadPage`，BL 目标含 `init_page_modules`、`JS_ParseJSON`、`JS_Call`。
- `evalJSModule` @0x5fcc60：`FileUtil::ReadFileAsBinary`→`JS_ReadObject`，或 `ReadFileAsString`→`JS_Eval`；并调 `QJS_SetModuleName`、`JS_ResolveModule`。
- 销毁：`FalconJSBridge::onDestroy` @0x32c980（串 `destroyApp`）→ `execFalconJS`、`JSTimerExtend/JSApi/JSNavigator/JSModuleLoader/JSCanvas::release`；`unloadPage` @0x32cce0（串 `unloadPage`）→ `Handler::run`、`WXJSBridge::requestGC`。
- 导航：`JSNavigator::init` @0x33af20 注册 `__NAVIGATOR{navToApp,navToPage,closePageById,closePageByName,closeApp}`；`wrap_navToApp/wrap_navToPage` 经 `getJSNavigator`、`JSValueToMap`、`Handler::run/postDelayed` 回到 `FalconApp`。

### 4.3 组件/事件/样式/颜色
- `Vue::_initElmApiCls` @0x36c3f0 / 8068 B 注册 11 个 ElmApi 类（Div/Slider/Scroller/Input/Textarea/Img/Image/ImgFrame/Lottie/Surface/Text），`JQuick::gst::VideoElmApiRegister` @0x30d740 注册 `VideoElmApi` + 标签 `video`（内联/rodata 命中 2 次）。
- 元素方法表（verify 交叉核对）：Div 0、Text 1（innerText）、Img 1、Image 1、ImgFrame 4、Input 8、Textarea 13、Scroller 4、Slider 1、Lottie 4、Surface 1、Video 10 = 48；BaseElmApi 5（ref/setStyle/disallowInterceptTouch/clearTouchTargets/focus）= 53。
- 事件白名单：`JQuick::Component::onAddEvent` @0x3b2860 → click/longpress/touchstart/touchmove/touchend/touchcancel/keydown/keyup；`WXInput::onAddEvent` @0x3cb300 → input/confirm/focus/blur；`WXExternalSlider::onAddEvent` @0x3bcb10 → changing/change；`WXText::onAddEvent` @0x3d9310 → itemclick；`WXSlider::onAddEvent` @0x3d1ee0 → animationEnd；`WXRichText::onAddEvent` @0x40cbd0 → click/itemclick（重复）。此外 `WXScroller` 系列发出 scroll/scrollstart/scrollend/scrolltoupper/scrolltolower（@0x3cf710/0x3ccc40/0x3d1710/0x3cdce0/0x3cd8e0/0x3cded0），`WXImage::onLoad` @0x3c3840 内联构造 `load`，`WRoot::viewAppear/viewDisappear` @0x3bc4e0/0x3bc660。去重共 24。
- `JQuick::CSSStyleParser::CSSStyleParser()` @0x3e62c0 / 7788 B：65 个键来自 rodata（含复用后缀 `top/right/bottom`，指向 `padding-top` 等串的尾部）；8 个键由 MOVZ/MOVK 内联拼出（position/overflow/left/minWidth/maxWidth/flex/flexGrow/flexWrap）。另有 73 个 `parse*<Component>` 成员方法可独立交叉验证。
- `JQuick::getColor` @0x3ea330 / 15996 B：148 个 CSS 标准具名色字符串全部在 .rodata 以 NUL 结尾存在；128 个被该函数直接引用，17 个由 MOVZ/MOVK 内联拼出；`blue`(0x8803f4)、`darkgrey`(0x8805d0)、`green`(0x8808e0) 仅见独立字符串，本次扫描未定位到直接引用（全 .text 亦无 ADRP 派生引用）。`transparent` 被直接引用。

### 4.4 JS API / jq 模块
- `register_jq_jsapi` @0x75e3e0 注册 13 个模块名：fs/path/zip/sqlite3/util/http/storage/crypto/miniapp/wpa/network/net/process（process 指向 0x859448，前一字节为空格）。
- 各 `jq::*_init` 的成员串摘录见 `refs_jq_modules.txt`（如 fs: Dirent 7 谓词 + readdir/stat/exists/readFile/mkdir/rm/statfs；sqlite3: Statement 10 项 + Database 4 项；net: 7 方法；process: exec + ChildProcess 属性）。
- 全局对象/模块 93 项的注册点摘录见 `refs_jsapi_globals.txt`（`installJSEnvironment`@0x5fe9f0 → `$set`/WXEnvironment/buildTime；`sharedpreferences::register_sp_jsapi`@0x748cc0 → storage 10 项；`register_http_jsapi`@0x753690 → http 4 项；`Vue::_initModuleCls`@0x36e380 → $animation/$bindingx/DomModule；`JSTimer::init`@0x615f10 + `JSTimerExtend::init`@0x33f820 → __TIMER 6 项；`JSNavigator::init` → __NAVIGATOR 5 项；`JSCanvas::init`@0x34a7b0 → __JSCANVAS.createCanvasContext；`ServiceAppImpl::createContext`@0x5eeb80 → $service/Provider/$service_provider；`$am` 初始化 @0x2e9910；`$input` @0x2ef250）。
- Canvas 2D：`JSCanvasContext::createCanvasContext` @0x3481c0 引用 45 个成员名（refs_canvas.txt），加渐变对象 `addColorStop`（字符串存在）→ 46。

### 4.5 结构与依赖
- QuickJS → Vue/VNode/VNodePatcher → JQuick(Component/CSSStyleParser/JSBridge/WX*) → greenui(View/Skia) + Yoga + lottie/tex/richtext。分组计数（exports_grouped.tsv）：JQuick 2655、greenui 2090、tex 1405、falcon 758、lottie 337、richtext 327、jq 270、Yoga C API 146、Sk* 多组。
- NEEDED 27 项（确证，elf_meta.json）：libdrm、libcurl、GStreamer 5 件（gstsdp/gstapp/gstvideo/gstbase/gstreamer）+ gobject/glib、libexpat、libpng16、libjpeg、libqrencode、libz、libquickjs、libJQuickBase、libyddal_base_log、libydhal_logging、libjsapi_proxy、libsqlite3、libcpr、libydhal_devices、libstdc++、libm、libgcc_s、libc、ld-linux-aarch64。SONAME=`libfalcon.so`；无 RUNPATH 字段（0 值）；DT_RPATH 有 1 条（已脱敏）。
- 反向依赖（revdeps_device.txt）：/usr/bin/miniapp（6032 B，含 `falcon_entry`、`libfalcon.so`；探测时 pid 214 `miniapp` 映射 libfalcon）、libyddal_business_core.so（本地同哈希样本 DT_NEEDED 47 项中含 libfalcon.so）、libyddal_business.so（strings 相邻，推断）。

## 五、已知限制 / 脱敏
- 深度 II：全部证据为静态解析 + 设备只读探测（/proc、strings、sha256sum），**未**在设备上运行 JS/调用 API，因此关键主张不做运行期验证。
- `dynsym_named.tsv` 中个别 `0x…` 值为 PLT/映射地址；切面以符号名与 size 为准。
- 证据包中不落任何完整构建绝对路径、设备 SN、密钥；对 RPATH 以长度+盐化 sha256 前缀形式保存。