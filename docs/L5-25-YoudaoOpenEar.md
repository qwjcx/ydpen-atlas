---
id: L5-25
layer: L5
title: YoudaoOpenEar
rubric: A
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 应用/UI · Youdao OpenEar（appid 8001736586947101，2.8.10）静态解剖 + 只读设备比对
owner: w7
reviewer: ""
evidence: evidence/L5-25/manifest.json
unknowns:
  - "未打开小程序 UI、未抓包、未反编译 QuickJS 字节码：生命周期触发顺序、页面路由参数、native 桥调用方向与入参为 atom 共现推断"
  - "设备只读探针显示 miniapp(PID 260) 的 maps 对 appid 命中 0、data/ 为空且无本应用日志命中 → 无运行期证据，深度收在 II"
  - "自有 libjsapi_youdao_openear.so 的 JSYoudaoOpenEarProxy 仅见 OnGCCollect；JS 侧是否/如何调用自有模块未证（JS atom 只见平台 bluetooth/httpbridge/logmanager/global 的 getter）"
  - "云端请求的 URL 拼接、test atom 语义、签名/鉴权步骤未反编译未抓包；host 字面量不含协议前缀"
  - "疑似硬编码 OpenAPI 凭据字面量（证据中已 [REDACTED]）的有效性与轮换状态未知，需安全复核；keyId/secretKey 的具体使用方式未证"
  - "安装树两个 .so 被改名（后缀 _1115050035）且体积大于预设（22,424→135,664；51,096→77,728），与 cert 路径不一致的生成机制未裁定（对照 C-004/C-044/C-050）"
  - "蓝牙 JSBlueToothProxy 与 JSHttpBridgeProxy 的方法签名/事件负载未在本桶重扫平台库（以 L4-01 为准），调用点方法名绑定未证"
  - "4 张仅出现在字节码常量区的图片（unreferenced_by_atoms）由哪个组件/路径拼接引用未反编译确认"
updated_at: 2026-12-16
---

# L5-25 YoudaoOpenEar（appid 8001736586947101）

> rubric A（应用/UI）。快照 SNAP-2026-12-15；设备只读探针 2026-12-16。本卡数字可用 `evidence/L5-25/` 脚本复算；证据短别名 `L5-25#n` 映射见 [manifest](../evidence/L5-25/manifest.json)，方法与限制见 [README](../evidence/L5-25/README.md)。

## 0. 口径、原料与深度判定

- 【确证】原料为 rootfs_x 预设包 `oem/secondary/etc/miniapp/resources/presetpkgs/8001736586947101.amr`，**18,722,130 B**，sha256 `88f4b76b…efe099`；魔数 `504b0304`（ZIP），**316** 成员全部 deflate（create_system=3），解压合计 **19,351,542 B**，压缩合计 **18,666,622 B**；无重复名、无越界名、无 zip64，CRC 全通过（L5-25#1、E-3b5e5bfb708b；#3、E-748ddad8da49）。
- 【确证】成员构成：根 7（5 × `*.js.bin` + `manifest.json` + `app_icon.png`）、`images/` 304、`libs/` 2、`assets/` 3。扩展名合计 bin 5 / png 305 / jpg 3 / json 1 / so 2（L5-25#3）。
- 【确证】`manifest.json` 41,294 B，sha256 `136e52793250d51dcab9e4c09b86a68c64edc178287676aed47bc5ef60b7707d`；8 个顶层键 `appName/version/appid/icon/quickjs/meta/props/cert`。`appName=Youdao OpenEar`，`version=2.8.10`，`appid=8001736586947101`，`icon=app_icon.png`，`quickjs={version:"20200705", bigNum:false}`，`meta={otaVersion:"4.8.6"}`（L5-25#1、#3）。
- 【确证】`cert` 为完整性与一致性清单（非签名）：**314** 条 `{size,md5}`，键格式与 md5 格式全合规，路径全部相对；按 `cert` 逐条重算 **314/314** size+md5 一致。cert 扩展名 = bin 5 + png 304 + jpg 3 + so 2；**未覆盖** `manifest.json` 与根 `app_icon.png`（与 L4-06 口径一致：cert 不是签名）。
- 【确证】设备只读探针（`<pen-ip>`，2026-12-16 10:11:51 CST）：已安装树在 **`/userdisk/secondary/miniapp/data/mini_app/pkg/8001736586947101/a`**，槽位 `a`，`data/` 为空目录；共 **316** 文件（png 305 / jpg 3 / so 2 / js.bin 5 / manifest 1）；两个 `.so` 位于 `a/libs/` 且被改名（见 §11）（L5-25#10、E-65a7f1811e6a）。
- 【确证】安装对比（L5-25#9、E-663353ca7a72）：`cert` 的 314 条中 **312** 条在安装树同路径存在且 md5 一致，0 条不一致；2 条 `libs/arm64-orange/*.so` 因安装期改名而“缺失”，安装树多出 2 个改名 .so + `app_icon.png` + `manifest.json`。安装的 `manifest.json`、`app.js.bin`、`app_icon.png`、`index.js.bin` sha256 均与预设逐字节相等。
- 【确证】证据包其余条目：summary.json（#2，E-43ffda260a30）、README（#11，E-277729af5f85）；脚本 analyze_amr.py（#12，E-0cb636a96371）、elf_scan.py（#13，E-814eaf39fc15）、so_strings.py（#14，E-1b6a453a082b）、verify_installed.py（#15，E-1a460dc7cb3f）、summarize.py（#16，E-d3f6bd32206f）、make_manifest.py（#17，E-582085b01483）、pen_probe.sh（#18，E-d8cf6b76c8ef）。
- 【确证】深度 = **II**：静态解剖（ZIP/manifest/cert/5 个 js.bin 的 atom 表与依赖图/304 张图片对账/2 个 .so 的 ELF 与字符串/设备安装一致性）已完成。未达 III 的原因：未操作 UI、未抓包、未反编译字节码；探针显示 `/proc/260`（comm=`miniapp`）maps 对本 appid 命中 **0**，设备无本应用日志命中，`data/` 为空 → 关键主张缺少运行期时序/回调证据。

## 1. manifest、props 与主题

| 字段 | 值 | 置信 |
|---|---|---|
| appName | `Youdao OpenEar` | 【确证】 |
| version | 2.8.10 | 【确证】 |
| appid | 8001736586947101（与文件名一致） | 【确证】 |
| icon | `app_icon.png`；包内存在，13,661 B，sha256 `c5a6d06a…01a6ec`；不在 cert 内 | 【确证】 |
| quickjs | version `20200705`，bigNum `false` | 【确证】 |
| meta | `otaVersion=4.8.6` | 【确证】 |
| props.addDesktop | 6 键：`orange_platform`、`popcorn_platform`、`y02_1_platform`、`y03_platform` = true；`y08_platform`、`y09p_platform` = false | 【确证】 |
| props.Icons | 5 主题键 → 3 个文件：`theme-olive-orange`→theme-olive；`theme-y02`/`theme-popcorn`/`theme-y02-1`→theme-popcorn；`theme-y07`→theme-y07 | 【确证】 |
| props.AppTitle | 仅 `theme-y02-1: "OpenEar"` | 【确证】 |
| 其它字段 | 无 `signature`/`permissions`/`pages` 顶层字段 | 【确证】 |

- 【确证】`app.js.bin` 的 atom 含 21 个 `theme-*`（theme-almond/apollo/coco/exam/melon/olive/olive-orange/peach/pear/pineapple/plum/popcorn/x3s/y02/y02-1/y03/y05/y07/y08/y09/y09p），另有 `themes/styles/lessPaths/style`；其余 4 个 js.bin 也各带 19–25 个主题样式后缀 atom（index 25、BackButton 23、useGuidePage 22、page 19）（L5-25#1）。
- 【确证】3 个主题图标资产：`theme-olive/app_icon.png` 32,306 B、`theme-popcorn/app_icon.png` 32,306 B（与 olive 同一 sha256 `7efa825c…923a0a`）、`theme-y07/app_icon.png` 12,495 B（L5-25#1）。
- 【推断】`addDesktop=true` 的 4 个平台 + Icons/AppTitle 主题映射表明该 app 会在 orange/popcorn/y02-1/y03 平台出现在桌面（或可按主题显示图标），标题仅对应主题 y02-1 显示为 “OpenEar”；确切桌面入口行为未运行验证。

## 2. 页面清单

- 【确证】`app.js.bin`（87 atom）的 `pages` 值 atom 恰 **3** 条：`pages/index/index.js`、`pages/page/page.vue`、`pages/page/UseGuidePage.js`；同表含 `Page`、`App`、`$falcon`、`onLaunch`、`onShow`、`onHide`、`onDestroy`、`isSingleJsBundle`、`options`、`otaVersion`（L5-25#1、#5、E-35b69a3a267d）。与 L5-00 汇总表（5 模块/2 边/3 页/2 库）一致。

| 页面路由（app.js atom） | 源文件（`__file` 类 atom） | 所在 js.bin | 页面级 atom 特征 | 置信 |
|---|---|---|---|---|
| `pages/index/index.js` | `src/pages/index/index.vue`、`src/pages/index/vIndex.vue` | index.js.bin（1739 atom） | `onLoad`/`onShow`/`onHide`/`onUnload`、`pageShowing`/`pageHidden`、`created`/`mounted`/`beforeDestroy`、`$root.setRootComponent`、`index onShow:`；组件 `Guide`/`InputPage`/`PurchasePage`/`EarDetail` 及 y02 变体 | 【确证】atom；【推断】入口/主页 |
| `pages/page/page.vue` | `src/pages/page/page.vue` | page.js.bin（86 atom） | `page`/`$page`/`$app`/`$falcon`、`data`、`jump`、`finishApp`、`finishPage`、`methods`；仅 86 atom，含 greeting/按钮样式 | 【确证】atom；【推断】示例/占位页 |
| `pages/page/UseGuidePage.js` | `src/pages/page/UseGuidePage.vue`、`src/pages/page/vUseGuidePage.vue` | useGuidePage.js.bin（247 atom） | `onLoad`/`onShow`/`onHide`/`onUnload`、`pageShowing`/`pageHidden`、`onNewOptions`、`BasePage`/`BackButton`/`StatusBar`；宽 atom `使用指南` | 【确证】atom；【推断】使用指南页 |

- 【确证】`app.js.bin` 无 `render`/`staticRenderFns`/`__file` atom；4 个页面/组件 bundle（BackButton、index、page、useGuidePage）均含 `render`、`staticRenderFns`、`_compiled`、`_withStripped`、`_scopeId`、`__file`、`$createElement` 各 1 个。
- 【推断】`index.js.bin` 内的 `navTo` + `useGuidePage` + `launchMode=multi-instance` + `inAnimation/outAnimation` 共现，表明主页可跳到使用指南页（应用内路由 `pages/page/UseGuidePage.js`，不是跨应用 URI）。
- 【推断】`page.vue` 仅带 `greeting`/按钮/内联样式（`#41b883`、`#727272` 等 Vue 样板色），且含 `jump`/`finishPage`，疑似模板/占位页，业务代码集中在 index.js.bin。
- 【未知】3 条 pages 的运行时注册/加载顺序、入口优先级与是否条件分包，未反编译、未运行。

## 3. 模块依赖图（require 边重建）

- 【确证】图规模：**5 节点 / 2 条 require 边**；边 = 某模块 atom 中以 `./` 开头且以 `.js` 结尾者，去掉 `./` 与 `.js` 后加 `.bin` 命中同包文件（L5-25#4、E-dea04991510b；#1）。
- 【确证】两条边：`index.js.bin → BackButton-e1e6dce0.js.bin`（atom `./BackButton-e1e6dce0.js`）与 `useGuidePage.js.bin → BackButton-e1e6dce0.js.bin`（同 atom）；`BackButton-e1e6dce0.js.bin` 入度 **2**；无悬空 atom；`app.js.bin` 的裸 `./` 不构成边。入度 0 的节点 4 个：app、index、page、useGuidePage。
- 【确证】5 个 `*.js.bin` 合计 362,734 B / **2,349** atom / 38 条宽 atom（unique 37）；atom 表结束偏移之后为 QuickJS 字节码（未反编译，逐文件 unparsed bytes 见 #3）。

| 文件 | 字节 | atom | 宽 atom | 表结束偏移 | sha256 | 出边（requires） | 源路径 atom 数 |
|---|---:|---:|---:|---:|---|---|---:|
| `BackButton-e1e6dce0.js.bin` | 15,660 | 190 | 0 | 2,295 | `14cf3ed4…45addaa` | 0 | 6（均 haasui commons） |
| `app.js.bin` | 8,650 | 87 | 0 | 1,168 | `ecc3ab05…8385f5` | 0 | 3（pages 表） |
| `index.js.bin` | 313,991 | 1,739 | 37 | 27,318 | `02f803ff…aef7fe` | 1 → BackButton | 17 条（16 .vue + 1 require） |
| `page.js.bin` | 5,084 | 86 | 0 | 776 | `4ff4cf86…b42972` | 0 | 1 |
| `useGuidePage.js.bin` | 19,349 | 247 | 1 | 2,457 | `dc38cae4…b0d4d9` | 1 → BackButton | 4 条（3 .vue + 1 require） |

- 【确证】30 个互异源路径 atom（31 次出现）：共享 `../../../../yd-dictpen-haasui/ui/commons/` 组件与 `node_modules/.store/falcon-ui@2.0.2/.../qr-code/index.vue`、本地 `src/pages/index/*`、`src/components/*`（含 y02 变体）、`src/pages/page/*`。
- 【推断】边方向为「模块 → 其 require 的模块」；`app.js.bin` 不 require 页面模块，页面由框架按 pages 路由装载（与依赖图中 app 为独立根一致）。运行时按需装载时序未验证。

## 4. 生命周期钩子

- 【确证】钩子 atom 全包合计 12 种：`onLaunch`、`onShow`、`onHide`、`onDestroy`、`onLoad`、`onUnload`、`onNewOptions`、`pageShowing`、`pageHidden`、`created`、`mounted`、`beforeDestroy`（L5-25#5、E-35b69a3a267d）。
- 【确证】分布：
  - `app.js.bin`：`onLaunch`×1、`onShow`×1、`onHide`×1、`onDestroy`×1，同表 `App`/`Page`/`$falcon`；
  - `index.js.bin`：`onLoad`、`onShow`、`onHide`、`onUnload`、`onNewOptions`、`pageShowing`、`pageHidden` 各 1；Vue 侧 `created`、`mounted`、`beforeDestroy` 各 1；`$root`、`setRootComponent`、`$nextTick`、`$refs`、`$set`、`$emit` 共现；
  - `useGuidePage.js.bin`：`onLoad`、`onShow`、`onHide`、`onUnload`、`onNewOptions`、`pageShowing`、`pageHidden`、`$root`/`setRootComponent`；
  - `page.js.bin`：未见上述页面钩子 atom，仅 `page`/`$page`/`$app`/`navTo`/`finishApp`/`finishPage`/`jump`；
  - `BackButton-e1e6dce0.js.bin`：未见钩子 atom（纯组件，`$emit`/`$falcon`）。
- 【推断】`onLaunch/onShow/onHide/onDestroy` 属于 `App({...})`；`onLoad/onNewOptions/onUnload/pageShowing/pageHidden` 属于页面/base page；index 的 `pageShowing` 邻近日志字符串 `youdao-openear-bt===pageShowing`（`pageHidden` 同构），并出现 `index onShow:` 与 `$root.setRootComponent`，推断页面显示/隐藏时切换根组件、刷新蓝牙状态与日志。未见调用体，条件不结论。
- 【未知】钩子实际触发时序与参数（options）未取运行日志。

## 5. 原生库、.so API 全表、JSAPI 与 native 桥

### 5.1 包内 .so（2 个，rubric A「.so API 全表」）

| 文件（包内相对路径） | 字节 | sha256 | ELF64 | dynsym | 导出 | 导出函数 | 导入 | DT_NEEDED | RPATH 段数（原值不公开） |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|
| `libs/arm64-orange/libjsapi_youdao_openear.so` | 22,424 | `0ee8ca92…2938ea` | aarch64 | 75 | 28 | 16 | 46 | 67 | 14 |
| `libs/arm64-orange/libbusiness_youdao_openear.so` | 51,096 | `44e088f7…11fa7e` | aarch64 | 139 | 83 | 60 | 55 | 66 | 14 |

（L5-25#7、E-c17a38f9b171；#3。NEEDED 全表与全部导出/导入名在 #7；此处给出 API 分组全表。两库均含 libcurl/libcpr/libssl/libcrypto/libquickjs/libfalcon/libyddal_* 等依赖，libjsapi 另 NEEDED `libbusiness_youdao_openear.so`。）

**libjsapi_youdao_openear.so 导出 API 全表（按类/命名空间分组）**

| 类 / 命名空间 | 导出成员（demangled） | 置信 |
|---|---|---|
| `JSYoudaoOpenEarProxy` | `OnGCCollect`（唯一方法；vtable `_ZTV20JSYoudaoOpenEarProxy`） | 【确证】ELF |
| `JQBaseObject` | `OnCtor`、`OnGCMark`、`OnInit`（基类弱/模板导出） | 【确证】ELF；归属【推断】 |
| `JQuick` / `JQuick::REF_BASE` | `Mutex`（c1/c2/d1/d2）、`UNREF` | 【确证】ELF |
| C 导出（unmangled） | `youdao_openear_module_init_jsapis`（20 B，FUNC GLOBAL）、`custom_init_jsapis`（28 B，FUNC GLOBAL） | 【确证】ELF |

**libbusiness_youdao_openear.so 导出 API 全表（按类/命名空间分组）**

| 类 / 命名空间 | 导出成员（demangled） | 置信 |
|---|---|---|
| `YDALAPI::YYoudaoOpenEarModule` | `YYoudaoOpenEarModule`（C1/C2/D1/D2）、静态成员 `instance` | 【确证】ELF |
| `YDALAPI::Internal::YYoudaoOpenEarModulePrivate` | `requestData`、`addAppParams`、`packCommonGetResponse`、`checkResponse`（+ C1/C2/D1/D2） | 【确证】ELF |
| `cpr::Parameter`、`rapidjson::*`、`std::*` | 模板/内联实例化与 typeinfo（GenericDocument/GenericReader/GenericValue/MemoryPoolAllocator/UTF8/SkipWhitespace/FastPath/Stack/StreamLocalCopy/Parameter 等）+ `__bss_start` 等链接符号 | 【确证】ELF；非业务 API【推断】 |

- 【确证】libbusiness 自身导入的关键业务 API：`YDALBASEAPI::YHttpManager::Instance`、`YHttpManager::asyncGet(callback, url, params, priority, timeout, cookies)`；`YHttpCanceler::createIdWrap/add/remove`；`YDALAPI::YHttpCommonParams::getCommonParams(cpr::Parameters&)`；`YDALAPI::YLoginModule::Instance/getLoginCookies`；`YDALAPI::YAppHelper::{getOsAppName,getOsAppVersion,getOsAppCategory,getOsAppDataDir}`；`YDALAPI::YRapidJsonHelper::toString`；`YLogger::Instance/LogStream`（#7 导入全表）。
- 【确证】libjsapi 导入：`JS_NewCModule`、`JS_AddModuleExport`、`JS_NewObject`、`JS_SetModuleExport`、`JS_SetPropertyStr`、`JQFunctionTemplate::New/InstanceTemplate/GetFunction`、`JQBaseObject::OnCtor`、`JQuick::REF_BASE::UNREF`、`YDALAPI::YYoudaoOpenEarModule::instance` 等（#7）。
- 【确证】libjsapi 字符串：`youdao_openear`（模块名）、`YoudaoOpenEar`、`YoudaoOpenEarJSapi`、`youdao_openear_module_init_jsapis`、`custom_init_jsapis`、`registerCModuleLoader`、`YoudaoOpenEar`、`default`、`OnGCCollect`（L5-25#8、E-cbbf6c68e1d3）。
- 【确证】libbusiness 字符串（过滤后）：`YYoudaoOpenEarModulePrivate start`、`~YYoudaoOpenEarModulePrivate ended`、`has error`、`is_success`、`db_is_full`、`checkResponse`、`request error`、`request result parse error, text: `、`document===json: `、`code`、`requestData`、`=lw==funcName=`、`=lw=request==`、`osAppName/osAppVersion/osAppCategory/osAppId`、`JSON  `；另见字符串 `YMathBookPrivate`（疑似宿主/复制粘贴残留，语义【未知】）与 `pinYinPos`/`pinyinWithNum`（静态链接残留，未用）（#8）。
- 【推断】libbusiness 的 `requestData(url, …, callback(std::function<bool(bool,string,string)>), …)` 通过 cpr + YHttpManager::asyncGet 发 HTTP GET；`addAppParams` 追加 osApp* 参数；`checkResponse` 用 rapidjson 解析响应（`code`、`is_success`、`has error`、`db_is_full` 等分支）后回调；**库内无任何 URL 字面量**，URL 由调用方传入。
- 【推断】libjsapi 是框架可加载的模块型 JSAPI：导出 `custom_init_jsapis` + `youdao_openear_module_init_jsapis`，模块名 `youdao_openear`，代理类 `JSYoudaoOpenEarProxy` 只有 GC 生命周期方法 `OnGCCollect` → **未发现任何 JS 可调用的业务方法**。已导出符号表里也没有更多 `JS*Proxy` 类。

### 5.2 JS 侧模块与平台 JSAPI（本桶不重扫平台库，类归属引 L4-01）

- 【确证】`index.js.bin` 开头 atom：`bluetooth`、`./BackButton-e1e6dce0.js`、`httpbridge`、`logmanager`；同表 getter atom：`getBluetoothManager`、`getHttpBridgeManager`、`getLogManager`、`getGlobalManager` 各 1；其余含 `httpBridge`、`logSpy`、`rlogs`、`GET`、`keys`、`forEach`、`useCookies`、`isOpenApi`、`isRequestError`。`index.js.bin` 另有 17 个 `get*` atom：二维码库内部 14 个（getBCHDigit、getBCHTypeInfo、getBCHTypeNumber、getBestMaskPattern、getErrorCorrectPolynomial、getLength、getLengthInBits、getLostPoint、getMask、getModuleCount、getPatternPosition、getRSBlocks、getRsBlockTable、getContext）与 getConnectSrc、getDisconnectSrc、getTitleBarHeight 3 个（#1、#5）。
- 【确证】全包 atom 中 `$service_proxy` **0**、`falcon://` **0**、`$jump` **0**、`$dom` **0**、`storage` **0**、`jsapi` **0**、`userCenterCommon` **0**（L5-25#5、#1）。`$falcon` 5/5 个 js.bin 均出现。与 L5-00「Youdao OpenEar 无 falcon://」一致。
- 【推断，依 L4-01】`bluetooth` → `JSBlueToothProxy`（`bluetooth_module_init_jsapis`；L4-01 记 39 app 使用，20 同步方法/17 信号/2 生命周期）；`logmanager` → `JSLogManagerProxy`；`httpbridge` → `JSHttpBridgeProxy`（1 异步方法 `httpBridge`）；`getGlobalManager` → `JSGlobalProxy`。本桶未重扫平台库，仅确认 JS 侧模块名/getter atom 与调用字面量。
- 【推断】JS 侧自有模块 `youdao_openear` 无导入 atom、也没有对应业务 getter atom（`getYoudaoOpenEar*` 0 命中）；唯一出现的 `YoudaoOpenEar` 字样是日志/文件名与业务字符串 → JS 很可能只调用平台模块（蓝牙/HTTP 桥/日志/全局），自有 .so 仅由框架按约定 init 装载。

### 5.3 native 桥调用点（JS atom → 推断语义）

| # | JS 位置（均 index.js.bin，除非注明） | 桥 / atom（确证存在） | 推断用途 | 置信 |
|---|---|---|---|---|
| 1 | 蓝牙管理 | 模块名 `bluetooth`、`getBluetoothManager`；`btGetInfo`、`btGetBattery`、`btGetColor`、`btMacAddr`、`btName`；`scanStart`/`scanStop`、`startConnect`/`stopConnect`、`connectDevice`/`disconnectDevice`、`removeDevice`、`deviceListChanged`、`pairedListChanged`、`bluetoothScanChanged`、`bluetoothSwitchChanged`、`onBatteryChanged`、`colorChanged`、`btError` | 获取蓝牙管理器；耳机信息/电量/颜色；扫描、连接、断开、移除；设备列表与配对/扫描/开关/电量/颜色事件 | 【确证】atom；【推断】语义 |
| 2 | 云端请求 | 模块 `httpbridge` + `getHttpBridgeManager` + `httpBridge`；`GET`、`url`、`method`、`params`、`timeout`、`useCookies`、`isOpenApi`、`appId`、`dictpen_keyid`、`keyId`、`secretKey`、`keys`/`forEach`/`stringify`/`isArray`、`isRequestError`、`code`、`qrCodeString` | 组装 OpenAPI GET 请求（含 appId/keyId/secretKey 等字段）→ 取响应 code/qrCodeString；失败走 isRequestError | 【确证】atom；【推断】语义/字段角色 |
| 3 | 日志/埋点 | 模块 `logmanager` + `getLogManager` + `logSpy` + `rlogs`；字符串 `fe log request: `、`purchase data:`、`purchase error:`、`Youdao openear_click`、`Youdao openear_buy_click`、`Youdao openear_Purchase address_click`、`youdao-openear-bt===pageShowing`/`===pageHidden` | 日志/埋点（页面/点击/购买/地址/请求） | 【确证】字面量；【推断】语义 |
| 4 | 全局管理器 | `getGlobalManager`、`currentAppId`、`showToast`（同表 atom） | 全局状态/当前 appid/提示 | 【确证】atom；【推断】用途 |
| 5 | 页面退出（page.js.bin） | `$page`/`$app`/`$falcon`、`finishApp`、`finishPage`、`jump`、`navTo` | 页面 finish/jump 框架 API | 【确证】atom；【推断】用途 |

- 【未知】上述桥方法名中，哪些是 JS 直接调用、哪些只是事件名/对象键，未反编译无法逐条区分；蓝牙/HTTP 桥的入参 schema 与回调方向未取运行证据。

## 6. 云端端点与请求字段

- 【确证】全包静态扫描（atom 表 + 字节码常量区 + 两个 .so）结果：
  - atom 中 http/https/ws/falcon URL **0 条**；`.so` 中仅 W3C 命名空间字符串 `http://www.w3.org/2001/10/synthesis` 与 `https://www.w3.org/2001/mstts`（两库都有，属静态链接 TTS 库残留，非本 app 端点）；
  - 唯一业务域名：**`hardware-os-server.youdao.com`**（index.js.bin atom）；同表另有 `test` atom、`GET`、`url`、路径 **`/purchase/earphone/info`**（L5-25#1、#6、E-f17008f9836d）；
  - 全包 `falcon://` 0 条（无服务代理/无跨应用 URI）。
- 【确证】请求相关 atom（均 index.js.bin，各 1 次）：`method`、`url`、`GET`、`appId`、`dictpen_keyid`、`keyId`、`secretKey`、`params`、`timeout`、`useCookies`、`isOpenApi`、`isArray`、`stringify`、`keys`、`forEach`、`test`、`hardware-os-server.youdao.com`、`/purchase/earphone/info`、`qrCodeString`、`isRequestError`、`fe log request: `、`purchase data:`、`purchase error:`（L5-25#5）。
- 【推断】购买页（PurchasePage）通过平台 `getHttpBridgeManager()` 的 `httpBridge({method:'GET', url: <host>+<path>, params:{appId, keyId, secretKey, …}, timeout, useCookies, isOpenApi}) ` 请求 **`hardware-os-server.youdao.com/purchase/earphone/info`**，读取响应 `code`/`qrCodeString`，生成购买二维码；失败时置 `isRequestError` 与 `purchase error:` 日志、`retryRequestClicked` 重试。协议（http/https）在字面量中缺失，未断定。
- 【未知】签名/鉴权：JS 侧出现 `dictpen_keyid`/`keyId`/`secretKey` 字段名与 **1 条疑似凭据字面量**（已整体 `[REDACTED]`，见 §12）；具体加签步骤、是否传 secretKey 原值、是否由 httpBridge 原生层加签均未反编译、未抓包 → 不下结论。`test` atom 的语义（环境切换/前缀）也未证。
- 【未知】response schema 除 `code`/`qrCodeString` 外的字段未解析。

## 7. 功能面（由 atom 共现与 UI 字面量重建）

- 【确证】宽 atom 共 **38** 条（unique 37）：index.js.bin 37、useGuidePage.js.bin 1（`使用指南`）。全部中文文案（去重）包括：`继续`、`好哒，我知道`、`开启AI新体验`、`跳过`、`加载中...`、`请重试`、`扫码购买`、`断网进入教材专辑，无网络界面点击返回后闪屏`、`定时器开始++++`、`滚动时间：=========`、`最多可输入`、`个字符`、`输入名称`、`名称不超过`、`字符`、`名称`、`已连接`、`MAC地址`、`使用指南`、`立即连接`、`未连接`、`打开耳机盒开启蓝牙`、`重新连接`、`连接中...`、`蓝牙未打开`、`找不到蓝牙设备`、`打开蓝牙失败`、`关闭蓝牙失败`、`连接蓝牙失败`、`断开蓝牙连接失败`、`移除蓝牙设备失败`、`操作失败...`、`识别到您有多款耳机，请选择配对耳机`、`手机扫码购买`、`名称不能超过20个字符`、`请输入名称`、`确认`（L5-25#1、#2）。

| 功能面 | 关键 atom / 字符串（均确证存在于 atom 表） | 置信 |
|---|---|---|
| 耳机详情/电量/改名入口 | 组件 `EarDetail`（`src/components/EarDetail.vue` 与 y02 变体）、`batteryValue`、`currentEarColor`、`currentEarAddr`、`currentEarName`、`earNameClicked`、`editFinished`、`editCanceled`、`progressBarStyle`、`battery-icon`、`ear-addr`、`ear-name`；宽文案 `已连接`、`MAC地址`、`未连接` | 【确证】atom；语义【推断】 |
| 连接状态机 | `isInitStatus`、`isConnecting`、`isFinishConnect`、`isRetryConnect`、`isHasOtherDevices`、`isOpened`、`isBtOpen`、`connectButtonClicked`、`devicesButtonClicked`、`startConnect`、`stopConnect`、`connectDevice`、`disconnectDevice`、`statusChange`、`connectAnimation`、`disconnectAnimation`、`interval`/`autoPlay`/`loopCount`、`ct`… | 【确证】atom；状态迁移【推断】 |
| 蓝牙扫描/设备列表 | `scanStart`、`scanStop`、`deviceListChange`、`pairedListChanged`、`bluetoothScanChanged`、`devicesList`、`filter`、`find`、`isYouDaoBt`、`connectedEar`、`currentBtValue`、`btGetInfo`、`btGetBattery`、`btGetColor`、`btMacAddr`、`btName`、`removeDevice`；宽文案 `打开耳机盒开启蓝牙`、`找不到蓝牙设备`、`识别到您有多款耳机，请选择配对耳机` | 【确证】atom；语义【推断】 |
| 蓝牙开关与错误处理 | `bluetoothSwitchChanged`、`btError`、`close`/`open`/`connect`/`disconnect`/`remove` 动作字面量；错误文案 `蓝牙未打开`、`打开蓝牙失败`、`关闭蓝牙失败`、`连接蓝牙失败`、`断开蓝牙连接失败`、`移除蓝牙设备失败`、`操作失败...` | 【确证】atom；语义【推断】 |
| 名称输入（改名） | 组件 `InputPage`（`src/components/InputPage.vue`）、`defaultText`、`autofocus`、`showCursor`、`placeholder`、`textChanged`、`focusEnterInput`、`reachUpperLimit`、`clearButtonClicked`、`closeTextInputState`、`startTextEdit`、`setCursorPosition`、`commitText`、`clearTextEditContent`、`attachInputMethod`、`keyboardId`、`maximumLength`、`enterButtonText`、`ZhCNPreferred`；宽文案 `输入名称`、`名称不超过`、`个字符`、`最多可输入`、`名称不能超过20个字符`、`请输入名称`、`确认` | 【确证】atom；语义【推断】 |
| 购买/二维码 | 组件 `PurchasePage`（+ `src/components/y02/PurchasePage.vue`）、`FlQRCode`/`FlQrcode`/`CorrectLevel`/`_oQRCode`/`createCanvasContext`/`encodeURI`（内嵌 qr-code 2.0.2）、`qrcode`、`qrCodeString`、`requestEarphoneInfo`、`retryRequestClicked`、`loading`、`isRequestError`、`purchasePage`、`purchaseButtonClicked`、`closePurchaseDialog`、`purchase error:`；宽文案 `扫码购买`、`手机扫码购买`、`加载中...`、`请重试` | 【确证】atom；语义【推断】 |
| 引导/使用指南 | 组件 `Guide`（+ y02 变体）+ `guideImageSrc`、`buttonText`、`guideImgStyle`、`bottomButtonClicked`、`exitClicked`、`isGuideVisible`、`skip-button`、`useGuidePage`、`guideFinish`；宽文案 `好哒，我知道`、`开启AI新体验`、`跳过`、`继续`、`使用指南`；独立路由 `pages/page/UseGuidePage.js` | 【确证】atom；语义【推断】 |
| 提示/表格 | `showToast`、`isArray`、`stringify`、`currentAppId`、`save`/`restore`/`clearRect`（QR 绘制）等 | 【确证】atom；用途【推断】 |

- 【推断】典型用户旅程：打开首页（index）→ 蓝牙状态检测（`isBtOpen`…）→ 扫描/连接 Youdao 耳机（立即连接/重新连接/连接中.../已连接）→ 失败分支（找不到蓝牙设备、各“失败”文案、重新扫描）→ 未购买则进购买页（GET /purchase/earphone/info 取 qrCodeString 渲染二维码，扫码购买）→ 耳机详情（电量、颜色、MAC、改名、断开/移除）→ 使用指南页（navTo useGuidePage）。该旅程是 atom 与文案的命名推断，未操作设备、未抓包验证。
- 【未知】`requestInputPassword`/`ignoreClicked` atom 在 index.js.bin 存在，推测与输入/口令弹层有关，但无上下文可证；`isHero...` 等主题判断仅见 `isHermes`/`isHermesPlus`/`isY03Theme` 三个 atom。

## 8. 资源清单

- 【确证】`images/` **304** 文件，合计 **18,783,226 B**：PNG **301** + JPG **3**（32 位 hex 文件名，平铺）；全部在 cert 内（L5-25#1、#3）。
- 【确证】图片引用对账：atom 中形如 `images/<32hex>.(png|jpg)` 的引用 **300** 张（BackButton 6、index 292、useGuidePage 2；无缺失、无重复 token）；对 5 个 `.js.bin` 的字节码常量区做同正则再得 **304** 张（全部为包内成员）。4 张仅出现在字节码常量区、未出现在 atom 表：`images/29ded4eb…d4d4.png`、`images/49714743…b87.png`、`images/550537f3…cceb.png`（PurchasePage 区域）、`images/5914b43b…eb87.png`（L5-25#1）。
- 【确证】`assets/` **3** 文件，均为主题图标：`assets/images/app_icon/theme-olive/app_icon.png` 32,306 B、`.../theme-popcorn/app_icon.png` 32,306 B（与 olive 同 sha256）、`.../theme-y07/app_icon.png` 12,495 B；manifest Icons 的 5 个主题键全部指向这 3 个文件。根 `app_icon.png` 13,661 B 单独存在（#1）。
- 【确证】包内无字体/音频/视频/CSS 文件（扩展名合计仅 bin/json/png/jpg/so）；样式以内联对象字符串 + `themes/styles/lessPaths` atom 存储，字体族字符串 `OPPOSans`、`HarmonyOS Sans SC`（字体文件不在包内，推断来自系统）。内嵌 falcon-ui `qr-code@2.0.2` 组件（其 index.vue 在 index.js.bin 的源路径 atom 中）。
- 【确证】`data-v-*` 作用域 id 共 **27** 个：index 16、BackButton 6、useGuidePage 3、app 1、page 1（L5-25#1）。
- 【推断】4 张 raw-only 图片为运行时字符串拼接引用（例如路径被拆散或由变量拼出），具体拼接处未反编译确认（【未知】）。

## 9. 渲染路径

- 【确证】框架为 falcon + Vue 2 编译产物：全部 5 个 js.bin 含 `$falcon`；`app.js.bin` 含 `Page`/`App`/`isSingleJsBundle`/`themes`/`lessPaths`/`styles`；BackButton/index/page/useGuidePage 均含 `render`、`staticRenderFns`、`_compiled`、`_withStripped`、`_scopeId`、`__file`、`$createElement` 各 1 个；index 还含 `$root.setRootComponent`、`$nextTick`、`$refs`、`$set`、`$emit`。
- 【确证】30 个互异源路径 atom（含 require 路径 `./BackButton-e1e6dce0.js` 与 pages 路由名）：共享 haasui commons（VerticalScroller/ToolButton/BaseToolIcon/BackToolButton/CloseToolButton/BackButton/Button/ApolloPage/PageBackground/TitleBar/apollo BackToolButton/DialogCloseToolButton/BasePage）+ falcon-ui qr-code + 本地 `src/components/{Guide,InputPage,PurchasePage,EarDetail}`、`src/components/y02/{Guide,PurchasePage,EarDetail}`、`src/pages/index/{index,vIndex}.vue`、`src/pages/page/{page,UseGuidePage,vUseGuidePage}.vue`。
- 【推断】加载顺序：`app.js.bin`（App/Page + 3 条 pages 路由 + themes/style）→ 框架按路由装载页面 bundle（index.js.bin 为主业务 + useGuidePage.js.bin 指南页 + page.js.bin 占位页），各页面 require `BackButton-e1e6dce0.js.bin` → Vue render 函数按主题 class 后缀（`-y05`、`-y02`、`-hermes`、`-hermes-plus`、`-olive` 等）与 `data-v-*` 作用域作用域化渲染；`index.js.bin` 内嵌的二维码库用 canvas（`createCanvasContext`/`getContext`/`fillRect`/`draw`）画购买二维码。均为静态推断，未运行。
- 【确证】`isHermes`、`isHermesPlus`、`isY03Theme` atom 在 index.js.bin 各 1；`-y05`、`-hermes`、`-hermes-plus`、`-y03`、`-olive` class 后缀 atom 广泛存在（#1）。
- 【未知】主题分发布尔条件、`vIndex.vue` 与 `index.vue` 的选择逻辑未反编译。

## 10. 跨应用导航

| 触发模块 | 机制 | 字面量 / atom | 参数 atom | 置信 |
|---|---|---|---|---|
| index.js.bin | `navTo`（应用内） | `useGuidePage`、`$root.setRootComponent`、`$refs` | `launchMode`、`multi-instance`、`inAnimation`、`outAnimation`、`none` | 【确证】atom；目标=guides 页【推断】 |
| page.js.bin | `finishApp` / `finishPage` / `jump` / `navTo` | 无外部 URI atom | `$page`、`$app`、`$falcon` | 【确证】atom；语义【推断】 |
| 全包 | 服务代理/外部 URI | `$service_proxy` 0、`falcon://` 0、`$jump` 0 | — | 【确证】无跨应用服务/路由字面量 |

- 【确证】本包没有 `falcon://` 任何字面量（与 L5-00 列出的 3 个无 falcon:// app 一致：录音服务、Youdao OpenEar、小P控制台）；没有 `$service_proxy`。
- 【推断】唯一可识别的路由跳转是 index.js.bin 内 `navTo` + `useGuidePage` 到使用指南页（参数 `launchMode=multi-instance`、`inAnimation/outAnimation` 控制转场），属应用内页面跳转；未发现拉起其它小程序的入口。
- 【未知】是否通过系统事件/桌面图标/平台服务间接唤起其它 app，本包内无证据。

## 11. 设备安装形态与运行态证据（recorded）

### 11.1 只读探针（2026-12-16 10:11:51 CST，未改动设备）

- 【确证】安装槽位 `/userdisk/secondary/miniapp/data/mini_app/pkg/8001736586947101/` 下同时有 `a/`（代码）与 `data/`（空目录，只有 . 和 ..）；`/userdata` 侧未发现该 appid（find maxdepth 9 只命中 /userdisk 路径与 jsapi_dump 文件）（L5-25#10、E-65a7f1811e6a）。
- 【确证】`a/` 顶层：5 个 `*.js.bin` + `manifest.json` 41,294 B + `app_icon.png` 13,661 B + `images/` + `assets/` + `libs/`；共 **316** 文件，`du -sb` 19,544,662 B；png 305、jpg 3、so 2、js.bin 5。
- 【确证】`a/libs/`：`libjsapi_youdao_openear_1115050035.so` **135,664 B**（md5 `62025617e386efe1b34e394eedf0edfd`，预设 cert 的 libjsapi 22,424 B）与 `libbusiness_youdao_openear_1115050035.so` **77,728 B**（md5 `f2243eb75b06791e083292169f1645eb`，预设 cert 的 libbusiness 51,096 B）。安装路径与文件名均不同于预设 `libs/arm64-orange/*.so`（L5-25#9、#10）。
- 【确证】`/userdisk/jsapi_dump/8001736586947101__libjsapi_youdao_openear_1115050035.so` 存在：135,664 B，sha256 `7df8ec8ae696d3fe06de8fa544dfaf8c2b15fbb025e7ed6c4197294b7e5e5e11`（与安装 libjsapi 同体积）。（#10）
- 【确证】key 文件哈希：安装 `manifest.json` sha256 `136e5279…b7707d` / md5 `74be35857ac7f6a7e7c631889ebdac4c`；`app.js.bin` sha256 `ecc3ab05…8385f5` / md5 `de746d85054c65267a221c917c62eddf`；`index.js.bin` sha256 `02f803ff…aef7fe` / md5 `dc6f8baf903df991e435c0767861a2ed`；`app_icon.png` sha256 `c5a6d06a…01a6ec`。四者 sha256 均与预设相等（#9、#10）。
- 【确证】进程 maps：仅 `/proc/260`（comm=`miniapp`）被枚举，`grep 8001736586947101 maps` 命中 **0** → 快照时该 app 的两个 .so 未被框架映射；日志位置检查（/var/log、/userdisk/log、messages/syslog）未命中 appid/openear（#10）。

### 11.2 运行态

- 【未知】无本 app 的启动日志、页面切换时序、蓝牙连接记录、HTTP 抓包或 JSAPI 调用日志 → 全部运行期主张不结论；深度 II。
- 【确证】未读取用户数据（data/ 为空），未写设备，未打开 UI。

## 12. 安全与数据发现

- 【确证】atom 层敏感扫描：http/https/ws/falcon URL **0**；IPv4 **0**；email **0**；`PRIVATE KEY` 标记 **0**；长 hex（≥24）atom **0**；raw 字节扫描 IPv4/email/私钥均 **0**（L5-25#6、E-f17008f9836d）。
- 【确证·重要】`index.js.bin` 的 atom 中在 OpenAPI 字段 `appId`、`dictpen_keyid`、`keyId`、`secretKey` 相邻处存在 **1 条疑似凭据字面量**（位于 `keyId` 与 `secretKey` 之间）。本卡与公开证据**不写其值、不写前缀**：派生 JSON 中该 atom 已整体替换为 `[REDACTED]`（`sensitive_scan.txt` 只记计数 1）。→ 建议安全复核并在服务端确认是否需轮换；该字面量究竟是 keyId 值、secretKey 值还是其它凭据，未反编译确认（【未知】）。
- 【确证】同模块的 `test`、`GET`、`hardware-os-server.youdao.com`、`/purchase/earphone/info`、`qrCodeString`、`retryRequestClicked`、`purchaseButtonClicked`、`closePurchaseDialog` atom 表明这是一条带 OpenAPI 字段的购买信息 GET 请求；原生库 `requestData` 也以 osApp* 与 login cookies 作为公共参数（#1、#7）。【未知】加签细节。
- 【确证】`.so` 含厂商构建路径字符串（每库 2 条，RPATH 14 段），公开证据只保留计数不落原值（#7、#8）。
- 【确证】cert 仅为 {size,md5} 完整性清单（非签名），manifest 无 signature/permissions 字段；与 L4-06 口径一致。

## 13. 与相邻桶的关系与未决项

- 【确证】与 L5-00《应用通用框架》一致：Youdao OpenEar 为 5 js.bin / 2 require 边 / 3 页面路由 / 2 .so，槽位 `a`，无 `falcon://`；页面路由清单三条与 L5-00 逐字一致。
- 【确证】本包使用平台模块字面量 `bluetooth`/`httpbridge`/`logmanager` 与 getter `getBluetoothManager`/`getHttpBridgeManager`/`getLogManager`/`getGlobalManager`；平台库类归属引 L4-01（bluetooth→JSBlueToothProxy，logmanager→JSLogManagerProxy，httpbridge→JSHttpBridgeProxy），本桶未重扫平台库。
- 【推断】与 L5-19 小P老师/ L5-18 AI拍照 同款的 httpBridge 取数模式（appId + dictpen_keyid + keyId/secretKey + params/timeout/useCookies/isOpenApi + isRequestError）在本包再次出现，且凭据字段位于 JS bundle 内；提示 W7 可汇总为横切「JS 内嵌 OpenAPI 凭据字面量」观察。
- 【未知】未决项见 front-matter unknowns（8 条）：运行期时序、.so 安装改名扩容机制、自有 JSAPI 方法面为空、URL 拼接/签名、凭据有效性、平台桥方法绑定、raw-only 图片引用、页面加载顺序。
- 数字口径未发现与 `numbers.json` 冲突（`numbers.json` 无 8001736586947101 / L5-25 键）；本卡未修改 numbers.json / coverage.json / glossary.md / conflicts.md / SPEC.md。
