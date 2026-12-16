---
id: L4-03
layer: L4
title: falcon_API事件样式
rubric: B
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 库/API · libfalcon.so 对外契约：12 个 nvue 元素与属性、24 个事件、261 项 JS API、73 个样式键、148 个具名色
owner: w4
reviewer: ""
evidence: evidence/L4-03/manifest.json
unknowns:
  - "深度 II：全部为离线静态解析（capstone 5.0.7），未在设备上运行 JS、未调用任何 API"
  - "元素属性来自底层 WX 组件 setProperty/parseAttributes 字符串（确证），ElmApi 标签→WX 组件对应为按类名语义的推断；模板层 attr 命名与逐元素支持矩阵未验证"
  - "ImageElmApi 在 .dynsym 无独立 out-of-line 方法符号（仅注册串 reload），其实现是否复用 ImgElmApi 未定位"
  - "blue / darkgrey / green 三个具名色串存在于 .rodata，但 getColor 的引用/内联映射未命中（C-006 open）"
  - "事件表为白名单静态注册；Component::fireEvent 的 47 个真实调用者含 GStreamerVideoView 等 native 回调（resumed/bufferPercent/loadingStatus 等串），是否可被 JS 监听未验证"
  - "外部 ElmApi 扩展（nvue::mergeExternalElmApis / _elmApiRegisters）是否追加元素与方法未验证"
  - "73 个样式键是 CSSStyleParser 全集，单个元素实际支持哪些键（按元素矩阵）未验证"
  - "单一快照版本（构建串 2026-04-22 16:45），与其他固件版本的契约差异未知"
updated_at: 2026-12-15
---

# L4-03 · falcon_API事件样式（rubric B）

> 对象：`/usr/lib/libfalcon.so`（本地只读副本 `libs/libfalcon.so`）。SHA-256 `96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5`，10,559,696 字节，与 L3-01 锚定哈希一致。【确证】
> 定位：本卡是 L3-01（libfalcon 静态解剖）的**对外契约参考表**——把散在 L3-01 各节的要素、事件、API、样式、颜色收敛为可查表，并补采符号级交叉核对、WX 属性串、BL/PLT 调用者、逐色地址表。
> 深度：**II（静态解剖）**。取证工具 Python 3.14.6 + capstone 5.0.7；全部脚本可 replay。上游：`evidence/L3-01/`（verify_report.json、jsapi_table.json、refs_events.txt 等）。

## 0. 一页结论（数字复算）

| 契约面 | 数字 | 分解（本卡复算） | numbers.json | 置信 |
|---|---|---|---|---|
| nvue 元素 | **12** | `Vue::_initElmApiCls` 11 类 + `JQuick::gst::VideoElmApiRegister` 1 类 = 12 标签 | falcon_elements=12 ✓ | 【确证】 |
| 元素 JS 方法 | **53** | 元素特有 48 + `BaseElmApi` 5（base 只计一次） | （计入 261） | 【确证】 |
| 事件 | **24** | 23 个具名串（`refs_events.txt`）+ `load`（`WXImage::onLoad` 内联 MOVZ/MOVK 解出）；6 个 `onAddEvent` 重写去重 | falcon_events=24 ✓ | 【确证】/load【确证】 |
| JS API | **261** | 全局对象/模块 93 + 元素 53 + Canvas 46 + jq 69 | falcon_jsapi=261 ✓ | 【确证】 |
| 样式键 | **73** | rodata 65 + 内联 8；`CSSStyleParser::parse*<Component>` 成员方法 73 交叉一致 | falcon_style_keys=73 ✓ | 【确证】 |
| 具名色 | **148** | `.rodata` 中 148 个 NUL 界定的 CSS 标准色名；`getColor` 映射 145（128 引用 + 17 内联）；`blue`/`darkgrey`/`green` 未定位；`transparent` 另计且被引用 | falcon_named_colors=148 ✓ | 【确证】/3 色【未知】 |

- 五个数字与 numbers.json 全部一致（`contract_summary.json` → `numbers_check` 五项 equal=true）。无值级差异，口径措辞 Proposal 见 §9。【确证】
- 底层 JQuick 运行时另注册 20 个组件标签（§2.4），与 12 个 nvue ElmApi 元素不是同一集合；两者不要混计。【确证】

## 1. 取证方法与证据文件

| 证据 | 内容 | 置信 |
|---|---|---|
| `evidence/L4-03/extract_contract.py` | 读 `libs/libfalcon.so` 与 L3-01 派生表：ELF 节/符号解析 + capstone 解码 ADRP/ADD/LDR 字符串引用与 MOVZ/MOVK 内联串；生成全部 TSV/JSON | 【确证】 |
| `evidence/L4-03/callers_scan.py` | 扫描 `.text` 32 位 BL 立即数，目标映射到符号或 `.plt` 桩（`.rela.plt[i]` → 符号）；产生 `callers.tsv` | 【确证】 |
| `evidence/L4-03/contract_summary.json` | 复算汇总、与 numbers.json 比对、工具版本 | 【确证】 |
| `evidence/L4-03/manifest.json` | 证据包 E 编号 → sha256 → 文件 | 【确证】 |

复现（cwd = 工作区根）：

```powershell
$env:PYTHONIOENCODING='utf-8'
python ydpen-atlas\evidence\L4-03\extract_contract.py libs\libfalcon.so ydpen-atlas\evidence\L3-01 ydpen-atlas\evidence\L4-03
python ydpen-atlas\evidence\L4-03\callers_scan.py libs\libfalcon.so ydpen-atlas\evidence\L3-01\dynsym_named.tsv ydpen-atlas\evidence\L4-03\callers.tsv
python ydpen-atlas\evidence\L4-03\build_manifest.py
```

## 2. nvue 元素参考表（12）

注册来源：`Vue::_initElmApiCls` @0x36c3f0（8,068 B）引用 11 个 `*ElmApi` 类名 + 11 个标签；`JQuick::gst::VideoElmApiRegister` @0x30d740（5,692 B）引用 `VideoElmApi`、`video` + 5 个基类方法 + 10 个视频方法。【确证】（`refs_nvue_elements.txt`，E-b492f2cd6e86；本卡 `elements.tsv`）

| # | 标签 | ElmApi 类 | JS 属性访问器 | 元素特有方法（数） | 合计 | 置信 |
|---|---|---|---|---|---|---|
| 1 | `div` | DivElmApi | — | —（0） | 0 | 【确证】 |
| 2 | `text` | TextElmApi | `innerText`（getter+setter） | innerText（1，按访问器计 1 项） | 1 | 【确证】 |
| 3 | `img` | ImgElmApi | — | reload（1） | 1 | 【确证】 |
| 4 | `image` | ImageElmApi | — | reload（1） | 1 | 【确证】（注册串）/实现【未知】 |
| 5 | `image-frame` | ImgFrameElmApi | — | start, stop, resume, pause（4） | 4 | 【确证】 |
| 6 | `input` | InputElmApi | — | appendText, popBack, commitComplete, commitText, inputMethod, getCursorPosition, setCursorPosition, unFocus（8） | 8 | 【确证】 |
| 7 | `textarea` | TextareaElmApi | — | appendText, popBack, commitComplete, commitText, getValue, getCurrentLineValue, getCurrentLine, setCurrentLineValue, replaceValue, getCursorPosition, setCursorPosition, moveCursor, unFocus（13） | 13 | 【确证】 |
| 8 | `scroller` | ScrollerElmApi | — | scrollLeft, scrollTop, resetLoadmore, cancelGesture（4） | 4 | 【确证】 |
| 9 | `slider` | SliderElmApi | — | slideTo（1） | 1 | 【确证】 |
| 10 | `lottie` | LottieElmApi | — | play, resume, pause, cancel（4） | 4 | 【确证】 |
| 11 | `surface` | SurfaceElmApi | — | getSurface（1） | 1 | 【确证】 |
| 12 | `video` | `JQuick::gst::VideoElmApi` | — | play, resume, pause, stop, seekto, setSrc, setRate, setAudioDeviceType, setVideoSurface, getRate（10） | 10 | 【确证】 |
| — | **合计** | 12 类 | 1 个访问器 | 元素特有 **48**；+ BaseElmApi 5 = **53** | 53 | 【确证】 |

- 符号级交叉核对：11 个类的 out-of-line 成员符号（方法名按 Itanium 长度前缀解析）与 48 项清单逐个一致（`element_method_symbols.tsv`，48 行）；`innerText` 由 `TextElmApi::innerTextGetter` @0x37fe70（404 B）与 `innerTextSetter` @0x380010（1,656 B）确认；`SetProtoAccessor<TextElmApi>` 模板实例存在。【确证】
- `DivElmApi` 无特有方法（0），只继承 BaseElmApi。【确证】
- `ImageElmApi` 在 `.dynsym` 中没有独立方法符号，`reload` 仅见于 `_initElmApiCls` 的注册串；是否复用 `ImgElmApi` 实现未定位。【确证/未知】

### 2.1 BaseElmApi 基础方法（5）

`BaseElmApi::genTemplate` @0x370f80（1,892 B）依次引用 5 个串（`base_elmapi.tsv`，E-af3fb4beca6c）：`ref`、`setStyle`、`disallowInterceptTouch`、`clearTouchTargets`、`focus`。`VideoElmApiRegister` 也直接引用同一组 5 个串，说明 12 元素共享该原型方法集。【确证】（`BaseElmApi` 另有 `SetProtoAccessor<BaseElmApi>` 模板实例，但其访问器名未解析出【未知】。）

### 2.2 元素属性候选（底层 WX 组件的属性串）

方法：对 `JQuick::WX*::setProperty`、`WXInput::parseAttributes`、`WXText/WXRichText::doUpdateAttributes`、`Component::setProperty` 做 capstone 字符串引用解码，原始串见 `element_attrs.tsv`（E-71e42e375196）。

| 元素（推断映射） | 底层组件 | 属性字符串（源自函数引用，确证） | 证据函数 @地址（大小） | 置信 |
|---|---|---|---|---|
| 全部元素（基类） | Component | focusable, drawingCache | `Component::setProperty` @0x3b2740（284 B） | 串【确证】/适用面【推断】 |
| `div` | Component | 同基类两项 | 同上 | 【推断】 |
| `text` | WXText | value, marqueeSpeed, marqueeGap | `WXText::setProperty` @0x3d9520（960 B） | 串【确证】/映射【推断】 |
| `textarea` | WXTextarea | value, cursorColor, cursorSize, softInputEnable, showCursor, overScroll, overFling, overGravity | `WXTextarea::setProperty` @0x3dc790（924 B） | 串【确证】/映射【推断】 |
| `input` | WXInput | value, placeholder, placeholderColor, maxLength, disabled；cursorColor, cursorSize, softInputEnable, password | `WXInput::parseAttributes` @0x3c95c0（808 B）；`WXInput::setProperty` @0x3cb440（472 B） | 串【确证】/映射【推断】 |
| `img` / `image` | WXImage | src, resize, cacheDir, scale | `WXImage::setProperty` @0x3c4cb0（1,232 B） | 串【确证】/映射【推断】 |
| `image-frame` | WXImageFrame | src, autoPlay, loopCount, interval | `WXImageFrame::setProperty` @0x3c7a80（1,128 B） | 串【确证】/映射【推断】 |
| `scroller` | WXScroller | upperThreshold, loadmoreoffset, lowerThreshold, scrollEventInterval, scrollable, scrollWithAnimation, scrollAnimationDuration, showScrollbar, offsetAccuracy, recyclable, overScroll, overFling, overGravity, scrollDirection, horizontal, flexDirection, scrollSpeedMultiplier, touchSlop | `WXScroller::setProperty` @0x3ce780（2,496 B） | 串【确证】/映射【推断】 |
| `slider` | WXExternalSlider | min, max, step, disabled, value, lvalue, backgroundColor, activeColor, trackSize, handleSize, handleColor, handleInnerColor, disabledColor, changingInterval, range, borderRadius | `WXExternalSlider::setProperty` @0x3bd840（1,440 B） | 串【确证】/映射【推断】 |
| `slider` | WXSlider | interval | `WXSlider::setProperty` @0x3d5690（156 B） | 串【确证】/映射【推断】 |
| `lottie` | WXLottie | lottieFile, assetsFolder, speed, loopCount, stretch, autoPlay | `WXLottie::setProperty` @0x428e30（3,140 B） | 串【确证】/映射【推断】 |
| `video` | `JQuick::gst::WXGStreamer` | src, enable_audio | `WXGStreamer::setProperty` @0x30edc0（344 B） | 串【确证】/映射【推断】 |
| `surface` | — | 未定位到属性处理函数 | — | 【未知】 |

- 原始解码中的 `true`、`1`、`file://`、`0123456789`、`column`、报错模板串等属值字面量/内部串，未计入属性名；`WXText`/`WXRichText` 的 `doUpdateAttributes` 另见 `value`（`WXRichText` 对应底层 richtext，不属 12 个 nvue ElmApi 标签）。【推断】
- 以上是底层 `WX*` 组件的属性处理函数命中串；nvue 模板里是否以同名 attr 传入、以及每个 ElmApi 元素的完整属性白名单，未做运行验证。【未知】

### 2.3 元素注册与实例化调用链

| 边 | 调用点 | 证据 | 置信 |
|---|---|---|---|
| `Vue::OnCtor` @0x36edf0 → `Vue::_initJSE` @0x36ebf0 | 0x36efcc（BL→PLT） | `callers.tsv` | 【确证】 |
| `Vue::_initJSE` → `Vue::_initElmApiCls` @0x36c3f0；→ `Vue::_initModuleCls` @0x36e380 | 0x36ec08；0x36ec14 | `callers.tsv` | 【确证】 |
| `VNode::_getOrCreateElmApi` @0x358670 → `Vue::createElmApi` @0x36f450 | 0x35879c | `callers.tsv` | 【确证】 |
| `ElmApiHolder::resolve` @0x3527b0 → `Vue::createElmApi` | 0x352850 | `callers.tsv` | 【确证】 |
| `Vue::createElmApi` → `Vue::getElmApiCls` @0x36f310 | 0x36f474 | `callers.tsv` | 【确证】 |
| `falcon::init_falcon_core` @0x3209b0 → `JQuick::init_runtime` @0x398420 | 0x320aac | `callers.tsv` | 【确证】 |
| `VideoElmApiRegister` @0x30d740 / `CSSStyleParser` 构造 @0x3e62c0 / `register_jq_jsapi` @0x75e3e0 的直接 BL | 扫描 0 命中（`register_jq_jsapi` 仅见自身 PLT 桩） | `callers.tsv` | 注册方式【未知】（推断经函数指针/注册表） |

- `JQuick::init_runtime` @0x398420（2,164 B）引用 **20 个** 底层组件标签：`red, div, container, img, image, image-frame, gif, input, slider, external-slider, seekbar, canvas, lottie, qrcode, surface`（rodata 直接引用）+ `text, textarea, scroller, hole, richtext`（MOVZ/MOVK 内联拼出）。这是 JQuick 运行时组件表，与 12 个 nvue ElmApi 元素是两套口径（例如 canvas/gif/qrcode/richtext 不在 12 元素内）。【确证】（复算：20 个标签；`JQuick::init_runtime` 0x398420）
- `Vue::_initJSE` @0x36ebf0 同时引用 `hook/_vComponent/class/staticClass/ref/attrs/children/directives/...` 等 VNode 字段串（`extract_contract.py` 解码，未单列证据表）。【确证】

## 3. 事件参考表（24）

口径：`JQuick::Component` 与各 `WX*` 类的 `onAddEvent(name)` 白名单，加 scroll 系列发出函数与 `WXImage::onLoad` 内联串；去重后 24。全表 `events.tsv`（E-e9c566b32614）、逐函数全部引用 `event_sources.tsv`（E-a02b6c14aedc）。

| # | 事件 | 来源函数（地址） | 来源数 | 置信 |
|---|---|---|---|---|
| 1 | `click` | `Component::onAddEvent` @0x3b2860；`WXRichText::onAddEvent` @0x40cbd0（重复） | 2 | 【确证】 |
| 2 | `longpress` | `Component::onAddEvent` @0x3b2860 | 1 | 【确证】 |
| 3 | `touchstart` | 同上 | 1 | 【确证】 |
| 4 | `touchmove` | 同上 | 1 | 【确证】 |
| 5 | `touchend` | 同上 | 1 | 【确证】 |
| 6 | `touchcancel` | 同上 | 1 | 【确证】 |
| 7 | `keydown` | 同上 | 1 | 【确证】 |
| 8 | `keyup` | 同上 | 1 | 【确证】 |
| 9 | `input` | `WXInput::onAddEvent` @0x3cb300 | 1 | 【确证】 |
| 10 | `confirm` | 同上 | 1 | 【确证】 |
| 11 | `focus` | 同上 | 1 | 【确证】 |
| 12 | `blur` | 同上 | 1 | 【确证】 |
| 13 | `changing` | `WXExternalSlider::onAddEvent` @0x3bcb10 | 1 | 【确证】 |
| 14 | `change` | 同上 | 1 | 【确证】 |
| 15 | `itemclick` | `WXText::onAddEvent` @0x3d9310；`WXRichText::onAddEvent` @0x40cbd0 | 2 | 【确证】 |
| 16 | `animationEnd` | `WXSlider::onAddEvent` @0x3d1ee0 | 1 | 【确证】 |
| 17 | `scroll` | `WXScroller::fireScrollEvent` @0x3cf710；`WXScroller::onScrollStop` @0x3d1710 | 2 | 【确证】 |
| 18 | `scrollstart` | `WXScroller::onScrollStart` @0x3ccc40 | 1 | 【确证】 |
| 19 | `scrollend` | `WXScroller::onScrollStop` @0x3d1710 | 1 | 【确证】 |
| 20 | `scrolltoupper` | `WXScroller::scrollToUpper` @0x3cdce0 | 1 | 【确证】 |
| 21 | `scrolltolower` | `WXScroller::onScrollToEnd` @0x3cd8e0；`WXScroller::scrollToLower` @0x3cded0 | 2 | 【确证】 |
| 22 | `viewappear` | `WRoot::viewAppear` @0x3bc4e0 | 1 | 【确证】 |
| 23 | `viewdisappear` | `WRoot::viewDisappear` @0x3bc660 | 1 | 【确证】 |
| 24 | `load` | `WXImage::onLoad` @0x3c3840（MOVZ/MOVK 内联构造，capstone 解码命中） | 1 | 【确证】 |

- 闭合性交叉核对：`.dynsym` 中已定义 FUNC 且名字含 `onAddEvent` 的只有 6 个类（Component、WXInput、WXExternalSlider、WXText、WXSlider、WXRichText），无第 7 个白名单来源；`WXRichText::onAddEvent` 的 BL 目标是 `Component::onAddEvent`（0x40cbe4），属复用而非新增事件。【确证】
- 去重求和：8（Component）+ 4（WXInput）+ 2（WXExternalSlider）+ 1（WXText itemclick）+ 1（WXSlider animationEnd）+ 5（WXScroller 系列）+ 1（load）+ 2（WRoot） = **24**（WXRichText 只重复 click/itemclick）。【确证】
- 分发符号：`Component::fireEvent` @0x3b1910（256 B，47 个真实 BL/PLT 调用者，另 1 条为自身 PLT 桩）；`JSBridge::fireEvent` @0x3a7b00（3,852 B）；`Vue::fireEvent` @0x368e10（1,016 B）；`WXInstance::fireEvent` @0x402610。事件为白名单回调、非 DOM 冒泡模型的判断沿用 L3-01（未逐指令复核分发边）。【确证/推断】
- 补充发现（未计入 24）：`GStreamerVideoView` 的 6 个 native 回调（`onCompleted` @0x318ed0、`onResumed` @0x319070、`onStateChanged` @0x31a7a0、`onError` @0x31ac00、`onBufferPercent` @0x31ba40、`onLoadingStatus` @0x31bec0）各自 BL 到 `Component::fireEvent`（0x318fa0/0x319134/0x31a8f4/0x31add8/0x31bb94/0x31c014），解码串含 `resumed`、`bufferPercent`、`loadingStatus`、`load_code` 等。这些 native 回调是否对应 JS 可注册事件、是否在 24 项白名单之外另开入口，未验证。【未知】
- 元素↔事件对应（推断）：ElmApi 类本身没有 `onAddEvent`；事件注册在底层 WX 组件上，按类名语义推断 `input`↔WXInput、`slider`↔WXExternalSlider/WXSlider、`text`↔WXText、`scroller`↔WXScroller、`img`/`image`↔WXImage、页面根↔WRoot，Component 的 8 个基础事件适用于全部组件。【推断】

## 4. JS API 261 分组参考表

计数口径：`jsapi_table.json`（E-ddab15299eaa）+ 本卡 `api_groups.tsv`（E-dda9b78ff2bf）。求和 **93 + 53 + 46 + 69 = 261**。【确证】

### 4.1 全局对象/模块 93（18 组）

| 组 | 数 | 成员 | 置信 |
|---|---|---|---|
| `$falcon` | 2 | launchApp, loadPage | 【确证】 |
| `$_Falcon` | 1 | initAppContext | 【确证】 |
| `$getTopApp` | 1 | $getTopApp() | 【确证】 |
| `__NAVIGATOR` | 5 | navToApp, navToPage, closePageById, closePageByName, closeApp | 【确证】 |
| `__TIMER` | 6 | setTimeout, setInterval, clearTimeout, clearInterval, requestAnimationFrame, cancelAnimationFrame | 【确证】 |
| `__JSCANVAS` | 1 | createCanvasContext | 【确证】 |
| `__JSIMAGETAG` | 2 | _createCanvasImageTag, src | 【确证】 |
| `$am` | 13 | getTopApp, moveToBack, hide, closeApp, hasWindowFocus, isAttachedToWindow, nativeWindowBootComplete, startAppNotShowPage, emitCancelTouchEvent, setTouchEventDisabledOnce, handleBackPressForJs, disableLeftSwipeBackForJs, caputrePictuer（原文拼写） | 【确证】（部分成员串联自初始化函数，逐项精确性见 L3-01【推断】） |
| `$input` | 3 | KeyChannel.unhandledKey, KeyChannel.injectKey, KeyChannel.close | 【确证】 |
| `$service` | 7 | Service.hasProvider, Service.removeProvider, Service.hasConnection, Service.disconnect, Service.sendCommand, Service.sendMessage, Service.finish | 【确证】 |
| `$service.Provider` | 5 | isConnected, disconnect, connect, sendCommand, finish | 【确证】 |
| `$service_provider` | 3 | linkToPointAsProvider, sendCommand, unlinkDLink | 【确证/推断】（同名导出回调） |
| `nvue` | 17 | Vue.dump, Vue.getRegisteredModules, Vue.getModule, Vue.getRegisteredComponentTags, Vue.convertRichtextChildren；VComponent.setClassJson, VComponent.updateVNodeTree, VComponent.updateVNodeTreeRaw, VComponent.setParentVnode, VComponent.getRefResolved；VNode.dumpVNodeTree；DomModule.scrollToElement, DomModule.getComponentRect；$animation.transition；$bindingx.bind, $bindingx.unbind, $bindingx.unbindAll | 【确证】 |
| `http` | 4 | request, downloadFile, downloadFileNoCache, downloadAndUnzip | 【确证】 |
| `storage` | 10 | setStorage, getStorage, getStorageInfo, removeStorage, clearStorage, setGlobalStorage, getGlobalStorage, getGlobalStorageInfo, removeGlobalStorage, clearGlobalStorage | 【确证】 |
| `globals` | 2 | $set, broadcast | 【确证】 |
| `pm` | 6 | installPackage, removePackage, getInstalledPackages, getSecondInstalledPackages, getPackageInfo, getPackagesByCategory | 【确证】 |
| `updater` | 5 | getUpdateInfo, startDownload, installUpdate, markCacheExpired, isReady | 【确证】 |
| **合计** | **93** | — | 【确证】 |

- 另有 `__JSAPI` 动态扩展注册表（`falcon::JSApi::init` @0x60ef60，3,712 B），成员由外部 `JSApiExtension::registerJSApi` 决定，无法静态计数，未计入 261。【推断】
- `$falcon.loadKeyframes` 未找到独立字符串，未计入 261（沿用 L3-01）。【确证/推断】

### 4.2 nvue 元素方法 53

见 §2 元素表：元素特有 48 + BaseElmApi 5（ref, setStyle, disallowInterceptTouch, clearTouchTargets, focus）= **53**。逐方法符号地址：`element_method_symbols.tsv`（E-624bbff1d210，48 行）。【确证】

### 4.3 Canvas 2D 46

注册函数 `falcon::JSCanvasContext::createCanvasContext` @0x3481c0（3,544 B，`refs_canvas.txt` E-0eae34df8ce0）；45 个成员名 + 渐变对象 `addColorStop` = 46。【确证】

| # | 成员（45 + 1） |
|---|---|
| 1–15 | fill, stroke, fillRect, strokeRect, clearRect, beginPath, closePath, moveTo, lineTo, rect, quadraticCurveTo, bezierCurveTo, arc, arcTo, save |
| 16–30 | restore, clip, scale, rotate, translate, transform, setTransform, resetTransform, fillText, strokeText, measureText, drawImage, getImageData, createImageData, putImageData |
| 31–45 | createLinearGradient, createRadialGradient, fillStyle, strokeStyle, lineWidth, lineCap, lineJoin, miterLimit, setLineDash, lineDashOffset, font, textAlign, textBaseline, globalAlpha, globalCompositeOperation |
| 46 | addColorStop（渐变对象方法，串在二进制中存在） |

### 4.4 jq 基础模块 13 个 / 69 项

> ⚠ 勘误（C-038，L4-04 复核）：jq 69 项口径有修正（crypto 7 项非 9；miniapp/sqlite3 为 accessor；fs 漏 Dirent.name）→ 69 → 68/67，见 docs/L4-04-jq模块.md 与 conflicts.md C-038。

注册入口 `register_jq_jsapi` @0x75e3e0（272 B，`refs_jq_modules.txt` E-c4b8291b9850）引用 13 个模块名；成员见 `api_groups.tsv`。成员逐项精确性以 L3-01 §10.3 为准（【确证/推断】），合计 69 为【确证】（表求和）。

| 模块 | 数 | 成员 | 注册函数（地址） |
|---|---|---|---|
| `fs` | 14 | readFile, readdir, stat, exists, mkdir, rm, statfs；Dirent.isBlockDevice, Dirent.isCharacterDevice, Dirent.isDirectory, Dirent.isFIFO, Dirent.isFile, Dirent.isSocket, Dirent.isSymbolicLink | jq::fs_init @0x76dae0 |
| `path` | 1 | join | jq::path_init @0x77c0b0 |
| `zip` | 1 | ZipFile.extractall（常量 ZIP_STORED/ZIP_DEFLATED/ZIP_BZIP2/ZIP_LZMA 未计） | jq::zipfile_init @0x7a6220 |
| `sqlite3` | 14 | Database.open, Database.close, Database.exec, Database.prepare；Statement.columnNameList, Statement.bindParameterList, Statement.bind, Statement.step, Statement.run, Statement.all, Statement.reset, Statement.clearBindings, Statement.finalize, Statement.path | jq::sqlite3_init @0x784e20 |
| `util` | 1 | setObjectBaseProto | jq::util_init @0x78c290 |
| `http (jq)` | 3 | request, download, postFormData | jq::http_init @0x762a60 |
| `storage (jq)` | 5 | setStorage, getStorage, removeStorage, clearStorage, getStorageKeys | jq::storage_init @0x78bb20 |
| `crypto` | 9 | md5, sha256, base64Encode, base64Decode；Hash.update, Hash.digest, Hash.hexdigest, Hash.hashFile, Hash.updateFile | jq::crypto_init @0x7a70b0 |
| `miniapp` | 4 | getAppDir, getAppid, getDataDir, getTopApp | jq::miniapp_init @0x775bc0 |
| `wpa` | 3 | doCommand, startWpaMonitorManager, stopWpaMonitorManager | jq::wpa_init @0x78d240 |
| `network` | 1 | getStatus | jq::network_init @0x77b8a0 |
| `net` | 7 | connect, close, send, localAddress, localPort, remoteAddress, remotePort | jq::net_init @0x7784a0 |
| `process` | 6 | exec；ChildProcess.kill, ChildProcess.killed, ChildProcess.pid, ChildProcess.exitCode, ChildProcess.signalCode | jq::process_init @0x77e080 |
| **合计** | **69** | — | — |

### 4.5 JS API 注册符号（关键锚点，`contract_symbols.tsv` E-ea19e55013d1）

| 符号 | 地址 | 大小 (B) | 作用 | 置信 |
|---|---|---|---|---|
| `installJSEnvironment` | 0x5fe9f0 | 720 | `$set`/`debug`/`logLevel`/`custom`/`buildTime`/`WXEnvironment` 等环境注册 | 【确证】 |
| `sharedpreferences::register_sp_jsapi` | 0x748cc0 | 1776 | storage 10 项 | 【确证】 |
| `register_http_jsapi` | 0x753690 | 896 | http 4 项 | 【确证】 |
| `falcon::JSNavigator::init` | 0x33af20 | 580 | `__NAVIGATOR` 5 项 | 【确证】 |
| `falcon::JSApi::init` | 0x60ef60 | 3712 | `__JSAPI` 动态扩展注册表 | 【确证】 |
| `Vue::_initModuleCls` | 0x36e380 | 2156 | nvue 模块（DomModule/AnimationModule/BindingXModule 等） | 【确证】 |
| `falcon::JSTimer::init` | 0x615f10 | 552 | setTimeout/setInterval/clearTimeout/clearInterval | 【确证】 |
| `falcon::JSTimerExtend::init` | 0x33f820 | 456 | requestAnimationFrame/cancelAnimationFrame | 【确证】 |
| `register_jq_jsapi` | 0x75e3e0 | 272 | 13 个 jq 模块名 | 【确证】 |
| `falcon::JSCanvasContext::createCanvasContext` | 0x3481c0 | 3544 | Canvas 45 成员 | 【确证】 |
| `falcon::ServiceProvider::sendCommand` | 0x5e7be0 | 1812 | `$service_provider.sendCommand` | 【确证】 |
| `falcon::ServiceProvider::linkToPointAsProvider` | 0x5ebf10 | 1456 | `$service_provider.linkToPointAsProvider` | 【确证】 |
| `falcon::ServiceProvider::unlinkDLink` | 0x5e41e0 | 156 | `$service_provider.unlinkDLink` | 【确证】 |
| `installServiceAPI` | 0x5e89d0 | 316 | `$service*` 安装（`onCreateApp` 的 BL 目标） | 【确证】 |

- 调用锚点（`callers.tsv`，E-755c2d52992b）：`FalconJSBridge::onCreateApp` @0x32d410 → `falcon::JSApi::init`（0x32dc20）；`ServiceAppImpl::createContext` → `JSApi::init`（0x5eed58）与 `installJSEnvironment`（0x5eed8c）；`WXJSBridge::onInit` → `installJSEnvironment`（0x342a34）；`JSCanvasContext::wrap_createCanvasContext` @0x34c2d4 → `createCanvasContext`。【确证】
- `falcon::JSApi::init` 有 3 条命中（含 1 条 PLT 桩自身）：2 个真实调用点；`installJSEnvironment` 同理。【确证】

## 5. 样式键 73

来源：`JQuick::CSSStyleParser::CSSStyleParser()` @0x3e62c0（7,788 B）构造器字符串解码 + 类内 `parse*<Component>` 成员方法交叉。全表 `style_keys.tsv`（E-faaabcdbf0e4）。【确证】

- rodata 引用 **65** 个键（含 `top`/`right`/`bottom` 复用 `padding-top`/`padding-right`/`padding-bottom` 尾部地址 0x8658a0 / 0x865890 / 0x8658b0）；MOVZ/MOVK 内联 **8** 个键：`position`、`overflow`、`left`、`minWidth`、`maxWidth`、`flex`、`flexGrow`、`flexWrap`；合计 **73**，与 `parse*<Component>` 成员方法数 73 完全对应（未映射 0）。【确证】

| 类别 | 数 | 键（* = 内联拼出） | 置信 |
|---|---|---|---|
| 布局/盒模型 | 27 | alignContent, alignItems, alignSelf, aspectRatio, bottom, columnGap, display, flex*, flexBasis, flexDirection, flexGrow*, flexShrink, flexWrap*, gap, height, justifyContent, left*, maxHeight, maxWidth*, minHeight, minWidth*, position*, right, rowGap, top, width, zIndex | 【确证】 |
| margin | 5 | margin, marginBottom, marginLeft, marginRight, marginTop | 【确证】 |
| padding | 5 | padding, paddingBottom, paddingLeft, paddingRight, paddingTop | 【确证】 |
| 边框 | 25 | border, borderBottom, borderBottomColor, borderBottomLeftRadius, borderBottomRightRadius, borderBottomStyle, borderBottomWidth, borderColor, borderLeft, borderLeftColor, borderLeftStyle, borderLeftWidth, borderRadius, borderRight, borderRightColor, borderRightStyle, borderRightWidth, borderStyle, borderTop, borderTopColor, borderTopLeftRadius, borderTopRightRadius, borderTopStyle, borderTopWidth, borderWidth | 【确证】 |
| 视觉/变换 | 11 | backgroundColor, backgroundImage, backgroundPosition, backgroundRepeat, backgroundSize, boxShadow, opacity, overflow*, transform, transformOrigin, visibility | 【确证】 |
| **合计** | **73** | — | 【确证】 |

- 27+5+5+25+11 = 73，与数值一致。【确证】
- 另有 L3-01 记载的 15 个文本组件消费键（lines、value、lineHeight、textAlign、textDecoration、fontStyle、fontFamily、fontWeight、textShadow、textOverflow、letterSpacing、color、fontSize、marqueeSpeed、marqueeGap）不计入 73；本卡未逐串复核。【推断】
- 这 73 个键属于共享解析器全集；单个元素是否实际消费某个键（按元素支持矩阵）未验证。【未知】

## 6. 具名颜色 148（getColor 145）

口径：148 = CSS 标准具名色列表，全部以 NUL 界定的 C 字符串出现在 `.rodata`；`JQuick::getColor` @0x3ea330（15,996 B）直接引用 128 个 + MOVZ/MOVK 内联拼出 17 个 = **145**；`blue`（0x8803f4）、`darkgrey`（0x8805d0）、`green`（0x8808e0）三个串存在但未在 `getColor` 的引用/内联解码中命中。`transparent`（0x8643a8）存在且被 `getColor` 引用，不计入 148。全表 `colors.tsv`（E-cea07eca6e84）。【确证/3 色未知】

| 映射方式 | 数 | 置信 |
|---|---|---|
| `getColor` rodata 引用（ref） | 128 | 【确证】 |
| `getColor` 内联 MOVZ/MOVK（inline） | 17 | 【确证】 |
| 未定位（unmapped） | 3：blue, darkgrey, green | 【未知】（conflicts.md C-006 open） |
| **合计** | **148** | 【确证】 |

| # | 颜色 | .rodata 地址 | getColor 映射 |
|---|---|---|---|
| 1 | `aliceblue` | 0x863cd8 | ref |
| 2 | `antiquewhite` | 0x863ce8 | ref |
| 3 | `aqua` | 0x863cf8 | ref |
| 4 | `aquamarine` | 0x863d00 | ref |
| 5 | `azure` | 0x863d10 | ref |
| 6 | `beige` | 0x863d18 | ref |
| 7 | `bisque` | 0x863d20 | ref |
| 8 | `black` | 0x863d28 | ref |
| 9 | `blanchedalmond` | 0x863d30 | ref |
| 10 | `blue` | 0x8803f4 | 未定位（C-006） |
| 11 | `blueviolet` | 0x863d40 | ref |
| 12 | `brown` | 0x863d50 | ref |
| 13 | `burlywood` | 0x863d58 | ref |
| 14 | `cadetblue` | 0x863d68 | ref |
| 15 | `chartreuse` | 0x863d78 | ref |
| 16 | `chocolate` | 0x863d88 | ref |
| 17 | `coral` | 0x863d98 | ref |
| 18 | `cornflowerblue` | 0x863da0 | ref |
| 19 | `cornsilk` | 0x8804f0 | 内联 |
| 20 | `crimson` | 0x863db0 | ref |
| 21 | `cyan` | 0x880528 | 内联 |
| 22 | `darkblue` | 0x880544 | 内联 |
| 23 | `darkcyan` | 0x880560 | 内联 |
| 24 | `darkgoldenrod` | 0x863db8 | ref |
| 25 | `darkgray` | 0x880598 | 内联 |
| 26 | `darkgreen` | 0x863dc8 | ref |
| 27 | `darkgrey` | 0x8805d0 | 未定位（C-006） |
| 28 | `darkkhaki` | 0x863dd8 | ref |
| 29 | `darkmagenta` | 0x863de8 | ref |
| 30 | `darkolivegreen` | 0x863df8 | ref |
| 31 | `darkorange` | 0x863e08 | ref |
| 32 | `darkorchid` | 0x863e18 | ref |
| 33 | `darkred` | 0x863e28 | ref |
| 34 | `darksalmon` | 0x863e30 | ref |
| 35 | `darkseagreen` | 0x863e40 | ref |
| 36 | `darkslateblue` | 0x863e50 | ref |
| 37 | `darkslategray` | 0x863e60 | ref |
| 38 | `darkslategrey` | 0x863e70 | ref |
| 39 | `darkturquoise` | 0x863e80 | ref |
| 40 | `darkviolet` | 0x863e90 | ref |
| 41 | `deeppink` | 0x880758 | 内联 |
| 42 | `deepskyblue` | 0x863ea0 | ref |
| 43 | `dimgray` | 0x863eb0 | ref |
| 44 | `dimgrey` | 0x863eb8 | ref |
| 45 | `dodgerblue` | 0x863ec0 | ref |
| 46 | `firebrick` | 0x863ed0 | ref |
| 47 | `floralwhite` | 0x863ee0 | ref |
| 48 | `forestgreen` | 0x863ef0 | ref |
| 49 | `fuchsia` | 0x863f00 | ref |
| 50 | `gainsboro` | 0x863f08 | ref |
| 51 | `ghostwhite` | 0x863f18 | ref |
| 52 | `gold` | 0x88088c | 内联 |
| 53 | `goldenrod` | 0x863f28 | ref |
| 54 | `gray` | 0x8808c4 | 内联 |
| 55 | `green` | 0x8808e0 | 未定位（C-006） |
| 56 | `greenyellow` | 0x863f38 | ref |
| 57 | `grey` | 0x880918 | 内联 |
| 58 | `honeydew` | 0x880934 | 内联 |
| 59 | `hotpink` | 0x863f48 | ref |
| 60 | `indianred` | 0x863f50 | ref |
| 61 | `indigo` | 0x863f60 | ref |
| 62 | `ivory` | 0x863f68 | ref |
| 63 | `khaki` | 0x863f70 | ref |
| 64 | `lavender` | 0x8809dc | 内联 |
| 65 | `lavenderblush` | 0x863f78 | ref |
| 66 | `lawngreen` | 0x863f88 | ref |
| 67 | `lemonchiffon` | 0x863f98 | ref |
| 68 | `lightblue` | 0x863fa8 | ref |
| 69 | `lightcoral` | 0x863fb8 | ref |
| 70 | `lightcyan` | 0x863fc8 | ref |
| 71 | `lightgoldenrodyellow` | 0x863fd8 | ref |
| 72 | `lightgray` | 0x863ff0 | ref |
| 73 | `lightgreen` | 0x864010 | ref |
| 74 | `lightgrey` | 0x864000 | ref |
| 75 | `lightpink` | 0x864020 | ref |
| 76 | `lightsalmon` | 0x864030 | ref |
| 77 | `lightseagreen` | 0x864040 | ref |
| 78 | `lightskyblue` | 0x864050 | ref |
| 79 | `lightslategray` | 0x864060 | ref |
| 80 | `lightslategrey` | 0x864070 | ref |
| 81 | `lightsteelblue` | 0x864080 | ref |
| 82 | `lightyellow` | 0x864090 | ref |
| 83 | `lime` | 0x880bf0 | 内联 |
| 84 | `limegreen` | 0x8640a0 | ref |
| 85 | `linen` | 0x8640b0 | ref |
| 86 | `magenta` | 0x8640b8 | ref |
| 87 | `maroon` | 0x8640c0 | ref |
| 88 | `mediumaquamarine` | 0x8640c8 | ref |
| 89 | `mediumblue` | 0x8640e0 | ref |
| 90 | `mediumorchid` | 0x8640f0 | ref |
| 91 | `mediumpurple` | 0x864100 | ref |
| 92 | `mediumseagreen` | 0x864110 | ref |
| 93 | `mediumslateblue` | 0x864120 | ref |
| 94 | `mediumspringgreen` | 0x864130 | ref |
| 95 | `mediumturquoise` | 0x864148 | ref |
| 96 | `mediumvioletred` | 0x864158 | ref |
| 97 | `midnightblue` | 0x864168 | ref |
| 98 | `mintcream` | 0x864178 | ref |
| 99 | `mistyrose` | 0x864188 | ref |
| 100 | `moccasin` | 0x880dcc | 内联 |
| 101 | `navajowhite` | 0x864198 | ref |
| 102 | `navy` | 0x880e04 | 内联 |
| 103 | `oldlace` | 0x8641a8 | ref |
| 104 | `olive` | 0x8641b0 | ref |
| 105 | `olivedrab` | 0x8641b8 | ref |
| 106 | `orange` | 0x859c28 | ref |
| 107 | `orangered` | 0x8641c8 | ref |
| 108 | `orchid` | 0x8641d8 | ref |
| 109 | `palegoldenrod` | 0x8641e0 | ref |
| 110 | `palegreen` | 0x8641f0 | ref |
| 111 | `paleturquoise` | 0x864200 | ref |
| 112 | `palevioletred` | 0x864210 | ref |
| 113 | `papayawhip` | 0x864220 | ref |
| 114 | `peachpuff` | 0x864230 | ref |
| 115 | `peru` | 0x880f70 | 内联 |
| 116 | `pink` | 0x864240 | ref |
| 117 | `plum` | 0x864248 | ref |
| 118 | `powderblue` | 0x864250 | ref |
| 119 | `purple` | 0x864260 | ref |
| 120 | `rebeccapurple` | 0x864268 | ref |
| 121 | `red` | 0x8617a0 | ref |
| 122 | `rosybrown` | 0x864278 | ref |
| 123 | `royalblue` | 0x864288 | ref |
| 124 | `saddlebrown` | 0x864298 | ref |
| 125 | `salmon` | 0x8642a8 | ref |
| 126 | `sandybrown` | 0x8642b0 | ref |
| 127 | `seagreen` | 0x8642c0 | ref |
| 128 | `seashell` | 0x8810dc | 内联 |
| 129 | `sienna` | 0x8642d0 | ref |
| 130 | `silver` | 0x8642d8 | ref |
| 131 | `skyblue` | 0x8642e0 | ref |
| 132 | `slateblue` | 0x8642e8 | ref |
| 133 | `slategray` | 0x8642f8 | ref |
| 134 | `slategrey` | 0x864308 | ref |
| 135 | `snow` | 0x864318 | ref |
| 136 | `springgreen` | 0x864320 | ref |
| 137 | `steelblue` | 0x864330 | ref |
| 138 | `tan` | 0x864340 | ref |
| 139 | `teal` | 0x881210 | 内联 |
| 140 | `thistle` | 0x864348 | ref |
| 141 | `tomato` | 0x864350 | ref |
| 142 | `turquoise` | 0x864358 | ref |
| 143 | `violet` | 0x864368 | ref |
| 144 | `wheat` | 0x864370 | ref |
| 145 | `white` | 0x864378 | ref |
| 146 | `whitesmoke` | 0x864380 | ref |
| 147 | `yellow` | 0x864390 | ref |
| 148 | `yellowgreen` | 0x864398 | ref |

- `getColor` 的 38 个真实 BL/PLT 调用者（另 1 条为自身 PLT 桩）包括 `JSCanvasContext::wrap_addColorStop`（0x347644）、`wrap_setStyle`（0x34ba7c）、`JQuick::init_runtime`（0x3984c8）、`parseColorKeyframe`（0x39c3ec）、`parseAnimationValue`（0x39ed60/0x39ed70）等，说明它同时服务样式解析、Canvas 与动画关键帧颜色解析。【确证】（`callers.tsv`）

## 7. 数据格式（契约表的机器可读形态）

| 文件 | 列 / 结构 | 行数/记录 |
|---|---|---|
| `elements.tsv` | tag, elm_api_class, method_count, methods_or_accessors, accessors, fill_template_addr, fill_template_strings, dynsym_crosscheck | 12 |
| `element_method_symbols.tsv` | tag, class, method, addr, size, mangled | 48 |
| `element_attrs.tsv` | elm_tag, wx_component, source, addr, size, raw_strings | 12 |
| `events.tsv` / `event_sources.tsv` | event, source_count, sources / symbol, addr, all_string_refs | 24 / 15 |
| `style_keys.tsv` | key, category, origin, rodata_addr | 73 |
| `colors.tsv` | idx, color, rodata_addr, getcolor_mapping, getcolor_ref_target | 148 |
| `api_groups.tsv` | layer, group, count, members | 18 全局 + 13 元素（含 base）+ 1 Canvas + 13 jq = 45 |
| `contract_symbols.tsv` | pattern, symbol, addr, size | 39 |
| `callers.tsv` | target, target_addr, caller_symbol, bl_pc, kind | 见文件 |
| `contract_summary.json` | binary / elements / events / style_keys / colors / jsapi / numbers_check / tools | 1 |

关键字符串（沿用 L3-01 `key_strings.json`）：`IoT Miniapp version=%s, apiVersion=%d` @0x85d568；`IoT Miniapp build time: %s` @0x85d5a8；构建时间常量 `2026-04-22 16:45` @0x85d590；`falcon_entry init_falcon` @0x8563d1。【确证】

## 8. Rubric B 其余要件（ELF / 导出符号 / 反向依赖 / 版本差异）

### 8.1 ELF 元数据与哈希（引自 L3-01，哈希本卡复核）

| 项 | 值 | 置信 |
|---|---|---|
| SHA-256 | `96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5` | 【确证】（本卡复核一致） |
| 大小 | 10,559,696 B | 【确证】 |
| 类型/架构 | ELF64 小端，`ET_DYN`，AArch64（e_machine=183） | 【确证】 |
| 程序头/节头 | 7 phdr / 27 shdr | 【确证】 |
| 调试信息 | 无 `.symtab`、无 `.debug*`、无 build-id note | 【确证】 |
| SONAME | `libfalcon.so` | 【确证】 |
| RPATH | 1 条 DT_RPATH（绝对构建路径，已脱敏，不入卡） | 【确证】 |
| 绑定 | `BIND_NOW`、`FLAGS_1=0x1` | 【确证】 |
| DT_NEEDED | 27 项（libquickjs.so、libJQuickBase.so、libjsapi_proxy.so、libsqlite3.so.0、libcpr.so、libcurl.so.4、libexpat.so.1、libz.so.1、gst 系 5 个、libpng16/libjpeg/libqrencode、libstdc++/libm/libgcc_s/libc/ld-linux、3 个 ydal/ydhal 库） | 【确证】 |

### 8.2 导出符号全表 / 分组全表

- `.dynsym` 共 19,831 项、有名 **19,828**（已定义 18,820：GLOBAL 10,330 / WEAK 8,464，FUNC 14,941 / OBJECT 3,879；未定义导入 1,008；Itanium 修饰名 17,865）。全表 `evidence/L3-01/dynsym_named.tsv`（E-3571a523a7c1，19,828 行）；分组表 `exports_grouped.tsv`（E-e747755804ff）。【确证】
- 与本卡契约相关的命名空间（定义符号数，引自 L3-01 分组）：JQuick 2,655（BoundFunctionImpl 344、bindingx 146、gst 137、Component 124、CSSStyleParser 82）；Vue 29、VNode 46、VComponent 21、VNodePatcher 18；falcon 758（FalconApp 67、JSCanvasContext 50、FalconStack 33、FalconPage 31、JSApi 27）；greenui 2,090；Yoga `YG*` 146 + `YGNode` 53；lottie 337、richtext 327、tex 1,405、lunasvg 96。【确证】
- 本卡补采的关键契约函数符号/地址见 §2、§4.5、`contract_symbols.tsv`（45 行）。【确证】

### 8.3 反向依赖（引自 L3-01 设备只读探测）

| 消费者 | 证据 | 置信 |
|---|---|---|
| `/usr/bin/miniapp`（6,032 B） | 串含 `falcon_entry`、`libfalcon.so`；运行期进程 maps 含 `/usr/lib/libfalcon.so` 可执行/只读段 | 【确证】 |
| `/oem/YoudaoDictPen/output/libs/libyddal_business_core.so`（1,716,232 B） | 设备 sha256 与样本一致；`.dynamic` NEEDED 47 项含 `libfalcon.so` | 【确证】 |
| `/oem/YoudaoDictPen/output/libs/libyddal_business.so`（2,026,552 B） | `strings` 中 `libfalcon.so` 与 `libquickjs.so`、`libJQuickBase.so` 同段相邻；未解析动态段 | 【推断】 |

- 覆盖边界：`/usr/lib`（2,040 个文件）与 `/userdisk` 未全量扫描；miniapp 是 DT_NEEDED 还是 dlopen 未用 readelf 复核。【未知】

### 8.4 版本差异

- 只有 SNAP-2026-12-15 单一版本（构建串 `2026-04-22 16:45`）；`IoT Miniapp version=%s, apiVersion=%d` 为模板串，运行期取值未取得。与其他固件版本的契约差异（元素/事件/API/样式键增删）无法比较。【未知】

### 8.5 关键调用链串联（契约视角）

1. 运行时初始化：`falcon::init_falcon_core` @0x3209b0 → `JQuick::init_runtime` @0x398420（注册 20 个底层组件标签）。【确证】
2. Vue 模板引擎初始化：`Vue::OnCtor` @0x36edf0 → `Vue::_initJSE` @0x36ebf0 → `Vue::_initElmApiCls` @0x36c3f0（12 元素原型）+ `Vue::_initModuleCls` @0x36e380（nvue 模块）。【确证】
3. 元素实例化：`VNode::_getOrCreateElmApi` @0x358670 / `ElmApiHolder::resolve` @0x3527b0 → `Vue::createElmApi` @0x36f450 → `Vue::getElmApiCls` @0x36f310。【确证】
4. 应用上下文：`FalconJSBridge::onCreateApp` @0x32d410 → `JSApi::init` @0x60ef60；`ServiceAppImpl::createContext` → `JSApi::init` + `installJSEnvironment`；`WXJSBridge::onInit` → `installJSEnvironment` @0x5fe9f0（环境/全局对象注册）。【确证】
5. Canvas：`JSCanvasContext::wrap_createCanvasContext` @0x34c2d4 → `createCanvasContext` @0x3481c0（45 成员注册）；`wrap_addColorStop`/`wrap_setStyle` → `getColor`。【确证】
6. 事件：`Component::onAddEvent` 等 6 个白名单函数 → `Component::fireEvent` @0x3b1910（47 个真实调用者）→ `JSBridge::fireEvent` @0x3a7b00 / `Vue::fireEvent` @0x368e10（分发细节沿用 L3-01 推断）。【确证/推断】

## 9. 数字口径与 Proposal

- 值级核对：`falcon_elements` 12、`falcon_events` 24、`falcon_jsapi` 261、`falcon_style_keys` 73、`falcon_named_colors` 148 五个数字与本卡复算全部一致，**无值级 Proposal**（`contract_summary.json` → `numbers_check`）。【确证】
- Proposal: numbers.json `falcon_jsapi` 的 source/method 建议写明「93 全局对象/模块 + 53 元素方法（48 特有 + 5 BaseElmApi）+ 46 Canvas + 69 jq 13 模块 = 261」。
- Proposal: numbers.json `falcon_events` 的 method 建议写明「23 个具名事件串 + WXImage::onLoad 内联 MOVZ/MOVK 解出的 load = 24；6 个 onAddEvent 重写去重」。
- Proposal: numbers.json `falcon_style_keys` 的 method 建议写明「CSSStyleParser 构造器 rodata 65 + 内联 8 = 73；parse*<Component> 成员方法 73 交叉一致」。
- Proposal: numbers.json `falcon_named_colors` 的 source/method 建议与 L3-01 提案一致：「148 = .rodata 中 CSS 标准具名色；getColor 直接映射 145（128 rodata 引用 + 17 内联）；blue/darkgrey/green 未定位（C-006 open）」。
- Proposal: numbers.json `falcon_elements` 的 method 建议写明「Vue::_initElmApiCls 11 类 + JQuick::gst::VideoElmApiRegister 1 类 = 12 标签」。
- 新增待登记项（供整合编辑判断是否开 conflict）：(a) `JQuick::init_runtime` 注册 20 个底层组件标签，与 nvue 12 元素不是同一口径，建议在 glossary 注明「nvue ElmApi 元素」限定语；(b) GStreamerVideoView 的 native 回调经 `Component::fireEvent` 发出 resumed/bufferPercent/loadingStatus 等串，是否属于对外事件待验证。

## 10. 证据索引（E 编号，manifest.json）

| 证据 | E 编号 | 大小 (B) |
|---|---|---|
| README.md | E-5d58e0f3df54 | 5202 |
| api_groups.tsv | E-dda9b78ff2bf | 4943 |
| base_elmapi.tsv | E-af3fb4beca6c | 196 |
| build_manifest.py | E-5d7ab23beb55 | 2741 |
| callers.tsv | E-755c2d52992b | 12805 |
| callers_scan.py | E-f816c10f8c89 | 5298 |
| colors.tsv | E-cea07eca6e84 | 5195 |
| contract_summary.json | E-05e33a958f42 | 3251 |
| contract_symbols.tsv | E-ea19e55013d1 | 4332 |
| element_attrs.tsv | E-71e42e375196 | 2732 |
| element_method_symbols.tsv | E-624bbff1d210 | 5107 |
| elements.tsv | E-aadf8b1ceaad | 1113 |
| elements_detail.json | E-25602e7e61ab | 4163 |
| event_sources.tsv | E-a02b6c14aedc | 1440 |
| events.tsv | E-e9c566b32614 | 2608 |
| extract_contract.py | E-8ec4d032ed15 | 23743 |
| style_keys.tsv | E-faaabcdbf0e4 | 2543 |
| manifest.json | （索引本身，不设 E 编号） | — |

上游引用：`evidence/L3-01/manifest.json`；其中 `verify_report.json`、`jsapi_table.json`、`refs_events.txt`、`refs_nvue_elements.txt`、`refs_css_ctor.txt`、`refs_getcolor.txt`、`refs_canvas.txt`、`refs_jq_modules.txt`、`refs_jsapi_globals.txt`、`dynsym_named.tsv`、`exports_grouped.tsv`。【确证】

## 11. 未知与边界

见 front-matter `unknowns`。摘要：(1) 深度 II，无运行期验证；(2) 元素属性映射为推断（底层 WX 串确证）；(3) ImageElmApi 无独立符号；(4) 3 个颜色未定位（C-006）；(5) native fireEvent 串是否属对外事件未知；(6) 外部 ElmApi 扩展未验证；(7) 样式键按元素支持矩阵未知；(8) 单版本，无版本差异证据。
