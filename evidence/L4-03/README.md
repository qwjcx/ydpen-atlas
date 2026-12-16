# L4-03 falcon_API事件样式 · 证据包（evidence/L4-03）

- 对象：`libfalcon.so`（设备路径 `/usr/lib/libfalcon.so`；本地只读副本 `libs/libfalcon.so`）。
- 哈希：SHA-256 `96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5`，10,559,696 字节；与 L3-01 一致。【确证】
- 快照：SNAP-2026-12-15。Tier 1（公开脱敏）：只含脚本与派生文本表，不含二进制本体、设备序列号、密钥或本机绝对路径。
- 工具链：Python 3.14.6 + capstone 5.0.7（本机）；全部为静态离线解析（replay）。

## 一、复现命令（cwd = 工作区根，含 `libs/` 与 `ydpen-atlas/`）

```powershell
$env:PYTHONIOENCODING='utf-8'
python ydpen-atlas\evidence\L4-03\extract_contract.py libs\libfalcon.so ydpen-atlas\evidence\L3-01 ydpen-atlas\evidence\L4-03
python ydpen-atlas\evidence\L4-03\callers_scan.py libs\libfalcon.so ydpen-atlas\evidence\L3-01\dynsym_named.tsv ydpen-atlas\evidence\L4-03\callers.tsv
python ydpen-atlas\evidence\L4-03\build_manifest.py
```

输入读取：二进制摘要 + `.dynsym` + L3-01 派生表（`jsapi_table.json`、`verify_report.json`、`refs_events.txt`）。不修改 L3-01 与四个单一事实源文件。

## 二、产物清单

| 文件 | 说明 |
|---|---|
| `extract_contract.py` | 主提取脚本：要素表/属性/事件/样式键/颜色/JS API 表/汇总复算 |
| `callers_scan.py` | `.text` 原始 BL 扫描 + PLT 桩映射，找关键契约符号的调用者 |
| `elements.tsv` | 12 个 nvue 元素：标签、ElmApi 类、方法/访问器、数量、dynsym 交叉核对 |
| `elements_detail.json` | 元素明细：dynsym 成员、accessor、方法表 |
| `element_method_symbols.tsv` | 48 条元素特有方法的修饰名/地址/大小 |
| `element_attrs.tsv` | WX 组件 `setProperty/parseAttributes` 命中的属性字符串（标签映射为推断） |
| `base_elmapi.tsv` | BaseElmApi 5 个基础方法 + `genTemplate` 引用串 |
| `events.tsv` / `event_sources.tsv` | 24 个事件 → 白名单/触发函数（去重来源）；各来源函数全部字符串引用 |
| `style_keys.tsv` | 73 个样式键：类别、来源（rodata/inline）、rodata 地址 |
| `colors.tsv` | 148 个 CSS 具名色：序号、名称、rodata 地址、getColor 映射方式 |
| `api_groups.tsv` | 261 项 JS API 的分组明细（全局对象 93 / 元素 53 / Canvas 46 / jq 69） |
| `contract_symbols.tsv` | 契约相关关键符号（地址/大小） |
| `callers.tsv` | 关键契约符号的直接/PLT 调用者（调用点 PC） |
| `contract_summary.json` | 复算汇总 + 与 numbers.json 的一致性检查 |
| `manifest.json` | E 编号 → sha256 → 文件 |

## 三、复算结果摘要

```
elements 12  (element-specific methods 48 + BaseElmApi 5 = 53)
events 24    (23 named refs + load inline-decoded in WXImage::onLoad)
style keys 73 = rodata 65 + inline 8; CSSStyleParser::parse*<Component> methods = 73
colors 148 present (NUL-bounded in .rodata); getColor maps 145 = 128 refs + 17 inline;
       unmapped = blue, darkgrey, green; transparent mapped
jsapi 93 (18 global groups) + 53 (48 element + 5 base) + 46 (Canvas) + 69 (13 jq modules) = 261
```

与 numbers.json 的 5 个数字（12 / 24 / 261 / 73 / 148）全部一致，见 `contract_summary.json` → `numbers_check`。

## 四、补充证据（相对 L3-01 新增）

- 元素方法符号级交叉核对：11 个 ElmApi 类的 out-of-line 符号与 jsapi_table 方法名完全一致；`ImageElmApi` 无独立 out-of-line 符号（reload 仅在注册串中）。
- 属性候选：解码 `JQuick::WX*::setProperty` / `WXInput::parseAttributes` / `WXText::doUpdateAttributes` / `WXRichText::doUpdateAttributes` / `Component::setProperty`，得到各 WX 组件接受的属性名（如 WXImage: src/resize/cacheDir/scale；WXExternalSlider: min/max/step/interval 等）。
- 事件白名单封闭性：`.dynsym` 中 `onAddEvent` 重写共 6 个类（Component/WXInput/WXExternalSlider/WXText/WXSlider/WXRichText），与 L3-01 的白名单来源一致，未见第 7 个类。
- 调用链：`Vue::OnCtor` → `Vue::_initJSE` → `Vue::_initElmApiCls` + `Vue::_initModuleCls`；`falcon::init_falcon_core` → `JQuick::init_runtime`；`Vue::createElmApi` 的调用者为 `VNode::_getOrCreateElmApi`、`ElmApiHolder::resolve`。
- `JQuick::init_runtime` 引用 20 个底层组件标签（red/div/container/img/image/image-frame/gif/input/slider/external-slider/seekbar/canvas/lottie/qrcode/surface/text/textarea/scroller/hole/richtext），与 12 个 nvue ElmApi 元素不是同一集合。
- `GStreamerVideoView` 的 6 个 native 回调（onCompleted/onResumed/onStateChanged/onError/onBufferPercent/onLoadingStatus）调用 `Component::fireEvent`，字符串为 resumed/bufferPercent/loadingStatus 等；是否暴露为 JS 可注册事件未验证。

## 五、边界与脱敏

- 全部为静态证据（深度 II）；未运行 JS、未调用 API、未修改设备。
- 标签 → WX 组件的属性映射为推断（类名字面语义对应），原始字符串断言为确证。
- 未写入二进制、原始抓包、设备地址或本机路径；表内只保留相对仓库路径与文件偏移/虚拟地址。
