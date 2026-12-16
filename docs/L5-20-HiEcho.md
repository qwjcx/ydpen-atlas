---
id: L5-20
layer: L5
title: HiEcho
rubric: A
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 应用/UI · 小程序 8001712908385557（Hi Echo；预设包 2.8.10 静态解剖 + 设备已安装只读比对）
owner: w7
reviewer: ""
evidence: evidence/L5-20/manifest.json
unknowns: ["未打开应用、未抓包、未反编译字节码：页面切换、生命周期触发、桥调用时序无运行证据（深度收在 II）", "native JSHiEchoProxy::requestData 与 OnRequestDataResult 的 JS 调用点未在 atom 表中直接命中（TalkView/ApolloTalkView 仅见 getHiEchoManager/createMessageId），JS 如何接收 SSE 事件未确认", "基础页面与 Apollo 变体（TalkView/ReportDetailPage/IELTSDetail/SceneIntroPage 等成对并存）的运行时选择条件未确认（manifest addDesktop 中 apollo_platform=false）", "端点路径与各页面动作的先后顺序、字段级 schema 与签名算法未反编译/未抓包，仅字符串与 atom 证据", "设备已安装 .so 改名并放大（lib*_hiecho_1476917132.so）的生成机制未裁定（与 C-044–C-050 同型）", "/index、/systemSelectionApollo、/unloggedPage、/wifi、/100 五个斜杠 atom 属路由/参数还是端点未逐一确认", "设备只读探针时 miniapp 进程 maps 未命中 hiecho 段，无法判断应用是否被加载过；无本应用运行日志/截图"]
updated_at: 2026-12-15
---

# L5-20 HiEcho

> rubric A（应用/UI）。快照 SNAP-2026-12-15。本卡数字由 `evidence/L5-20/` 脚本可复算；证据别名 `L5-20#n` → E 编号见 [manifest](evidence/L5-20/manifest.json)。
> 名称口径：manifest `appName` = `Hi Echo`（带空格），包名/模块名 `hiEcho`，C++ 命名空间 `YHIECHO`，类 `JSHiEchoProxy` / `YHiEchoManager`；本卡 id 用 `HiEcho`。

## 0. 口径、原料与深度判定

- 【确证】原料 = 服务器 rootfs_x 预设包 `oem/secondary/etc/miniapp/resources/presetpkgs/8001712908385557.amr`：**177,054,107 B**，sha256 `a1c1df1f61c09a272d810b0632e727cde8458a895159bd4251c7dffb0b40d346`（L5-20#22）。
- 【确证】ZIP 容器：809 成员、0 重复名、无 zip64、压缩法全 8（deflate）、成员日期全 2026-04-22、注释空；未压缩合计 179,027,372 B，压缩后 176,912,403 B；`testzip` 无坏成员（L5-20#22、#23）。
- 【确证】解包 809 文件 = 根 `*.js.bin` **57**（1,391,600 B）+ `images/` **743**（176,705,854 B：PNG 724 + GIF 19）+ `assets/` **5**（385,949 B：PNG 2 + MP3 3）+ `libs/arm64-orange/` 2 个 `.so`（413,552 B）+ `manifest.json`（103,830 B）+ `app_icon.png`（26,587 B）；分项合计 = 179,027,372 B（L5-20#4、#9、#7）。
- 【确证】预设包 manifest：`appName=Hi Echo`、`version=2.8.10`、`appid=8001712908385557`、`icon=app_icon.png`、`quickjs={version:"20200705", bigNum:false}`、`meta={otaVersion:"4.8.6"}`（L5-20#4）。
- 【确证】版本作用域：设备只读探针读到已安装 `b/manifest.json` 的 `version=2.8.10`、cert 807、md5 `7105ff4ad7af41ba96389efd886b22cf`（= 预设 manifest md5）、`app.js.bin` md5 `874c6b646cfd02eeeffdb642cabb3574`（= 预设 app.js.bin）→ 代码/资源与预设 2.8.10 一致；仅 `libs/` 两个 .so 被改名放大（§11）。
- 【确证】深度 = **II**：rubric A 关键主张（依赖图 / 生命周期钩子 / 页面路由 / native 桥调用点）只有静态证据（atom 表 + dynsym + 字符串），未运行应用、未抓包、未反编译；达不到 III。

## 1. manifest 与完整性清单

| 字段 | 值 | 置信 |
|---|---|---|
| appName | Hi Echo | 【确证】 |
| version | 2.8.10（设备已安装同版本，§11） | 【确证】 |
| appid | 8001712908385557 | 【确证】 |
| icon | app_icon.png（根目录，26,587 B，不在 cert） | 【确证】 |
| quickjs | `{version: 20200705, bigNum: false}` | 【确证】 |
| meta | `{otaVersion: 4.8.6}` | 【确证】 |
| props 键 | supportUnInstall / addDesktop / Icons（仅 3 键） | 【确证】 |
| props.supportUnInstall | true | 【确证】 |
| props.addDesktop | 15 个平台键，仅 `melon_platform`、`olive_platform` 为 true，其余 13 个 false（含 apollo_platform=false、y03/y05/y06/y07 无/ false） | 【确证】 |
| props.Icons | theme-popcorn → assets/images/app_icon/theme-popcorn/app_icon.png；theme-y02-1 → 同 popcorn 图标；theme-y07 → assets/images/app_icon/theme-y07/app_icon.png | 【确证】 |
| cert | 807 条，每条 `{size, md5}`，size 合计 178,896,955 | 【确证】 |

- 【确证】manifest 顶层仅 8 键（appName/version/appid/icon/quickjs/meta/props/cert）；**无** permissions / signature 字段；cert 是 size+md5 完整性清单而非签名（L5-20#4）。
- 【确证】cert 构成：`*.js.bin` 57、`*.so` 2、PNG 726、GIF 19、MP3 3；逐条 size+md5 对账 **807/807 一致、0 失配**；盘上不在 cert 的只有 `app_icon.png` 与 `manifest.json`（L5-20#4）。
- 【确证】cert 的 2 条 .so：`libs/arm64-orange/libbusiness_hiecho.so`（309,160 B，md5 `2883f02e1604b81960162c70682a998b`）与 `libjsapi_hiecho.so`（104,392 B，md5 `437d8cdebd07d0687e355cbf97d8f3de`），均在包内且与盘上 md5 一致（L5-20#4）。
- 【确证】manifest.json 自身：103,830 B，sha256 `0bab648b656e8d2d07e7a142612550f4ff290dbb01036d5fc24fcdce3ce728a5`，md5 `7105ff4ad7af41ba96389efd886b22cf`（L5-20#4、#9）。

## 2. 页面清单

【确证】`app.js.bin`（187 atom，29,689 B）的 pages 表共 **14 项**（8 个基础页面 + 6 个 Apollo 变体），14 个入口 `*.js.bin` 全部在包内，且 14 个入口入度均为 0（由运行时按 pages 配置装载）。依据 L5-20#5（pages.json）、#2（depgraph.json）、#1（atom_tables.json）。

| # | pages path（app.js） | 入口模块（atom/宽/字节） | 出度 | 主要 UI 词条（宽 atom 样本） |
|---|---|---|---|---|
| 1 | pages/index/index.js | index.js.bin（16/0/616） | 1 | （壳；无宽 atom，见下） |
| 2 | pages/page/scene/SceneIntroPage.js | SceneIntroPage.js.bin（248/5/25,572） | 7 | 场景介绍 / 目标 / 挑战 / 开始对话 / 请检查网络 |
| 3 | pages/page/TalkView.vue | TalkView.js.bin（885/29/115,112） | 13 | 点击说话 / 自由对话 / 场景对话 / 雅思考试 / 教学模式 / 儿童模式 / 查看报告 / 对话创建失败，请重试 |
| 4 | pages/page/teach/TeachDetailPage.js | TeachDetailPage.js.bin（247/1/23,012） | 5 | 请检查网络 |
| 5 | pages/page/ielts/IELTSDetail.js | IELTSDetail.js.bin（287/2/23,261） | 11 | 先练习 / 模拟考试 |
| 6 | pages/page/ChildTopicDetailPage.vue | ChildTopicDetailPage.js.bin（206/3/13,950） | 5 | 话题选择 / 开始对话 / 请检查网络 |
| 7 | pages/page/ReportDetailPage.vue | ReportDetailPage.js.bin（629/18/94,449） | 9 | 发音评分 / 语法评分 / 高频词汇 / 常用表述 / AI 建议 / AI 润色 / 对话轮数 / 范文 |
| 8 | pages/simulator/simulator.js | simulator.js.bin（32/0/958） | 2 | （模拟器页；无宽 atom） |
| 9 | pages/page/apollo/ApolloSceneIntroPage.vue | ApolloSceneIntroPage.js.bin（207/5/15,413） | 7 | 场景介绍 / 目标 / 挑战 / 开始对话 / 请检查网络 |
| 10 | pages/page/apollo/TalkView.vue | ApolloTalkView.js.bin（1,308/34/155,030） | 20 | 自由对话 / 场景对话 / 雅思考试 / 教学模式 / 儿童模式 / 松手发送 / 松手撤回 / 历史报告 / 翻译 / 设置 / 「对话内容由AI生成」 |
| 11 | pages/page/apollo/TeachDetailPage.vue | ApolloTeachDetailPage.js.bin（200/1/12,701） | 5 | 请检查网络 |
| 12 | pages/page/apollo/IELTSDetail.vue | ApolloIELTSDetail.js.bin（243/0/14,096） | 11 | （无宽 atom） |
| 13 | pages/page/apollo/ReportDetailPage.vue | ApolloReportDetailPage.js.bin（748/19/132,022） | 9 | 发音建议 / 地道表达 / 高级表达 / AI 润色 / 评分 / 范文 / 「对话内容由AI生成」 |
| 14 | pages/page/apollo/RolePage.vue | RolePage.js.bin（12/0/286，壳）→ RolePage-adbf4bac.js.bin（367 atom 实现，入度 2） | 8 | 人物选择 / 立即使用 / 正在使用 / 保存失败 |

- 【确证】14 个页面入口合计 **5,268 atom**（占全包 13,678 的 38.5%）；入口最大为 ApolloTalkView（1,308 atom / 155,030 B），其次 TalkView（885）、ApolloReportDetailPage（748）、ReportDetailPage（629）（L5-20#1、#10）。
- 【确证】最大模块并非页面入口：`indexPage-86648561.js.bin`（1,329 atom / 212,678 B，入度 2、出度 15）是基础首页实现；`FreeTalkRobot-f6a15ba6.js.bin`（1,184 atom / 128,359 B）是对话/报告组件；`apolloIndex-9998b16e.js.bin`（806 atom）是 Apollo 首页实现（L5-20#9）。
- 【确证】入口壳 `index.js.bin`（16 atom）require 1 个模块 `./echo-8c7b1507.js.bin`（模块名带 `echo`），含 `onLoad`、`onNewOptions`、`onShow`、`onHide`、`onUnload`、`setRootComponent`、`$root`、`pageShowing`、`pageHidden` → 【推断】壳在 onLoad 里 setRootComponent 挂载根组件，并由 echo-8c7b1507 这个「输出分发」模块承载页面（未反编译）。
- 【确证】app.js.bin 的 pages 表之后紧跟 2 个基础共享组件路径（`components/report-detail/Vocabulary.vue`、`CommonExpression.vue`）与 2 个 Apollo 变体（`components/apollo/report-detail/Vocabulary.vue`、`CommonExpression.vue`）；它们是独立根模块（入度 0），不在 14 项页面表内（L5-20#1、#2）。
- 【确证】页面日志前缀：`[HIECHO自由对话]`、`[HIECHO]关闭提示框closeTip》…`、`[HIECHO无网络提示]》…`、`HiEcho_chat_enter`、`HiEcho_chat_quit`、`HiEcho_report_view`、`echo_dialog`（L5-20#1）。
- 【推断】功能面（由宽 atom + 路径 atom 归纳，非产品文档）：AI 英语口语私教——自由对话 / 场景对话 / 雅思口语（Part 1、Part 2&3）/ 教学模式 / 儿童模式 / 人物（role）选择与音色 / 对话设置（发音、语速、等级、阶段、难度）/ 语音评测与对话报告（发音、语法、词汇、流利度评分、AI 润色、高频词汇、常用表达、范文）/ 积分商城（仅 ApolloTalkView 有 points 相关 atom）。

## 3. 模块依赖图（require 边重建）

- 【确证】图规模：**57 节点 / 242 条去重边**（边 = atom 以 `./` 开头、`.js` 结尾且去 `./` 加 `.bin` 命中同包文件；0 悬空、0 重复）。见 L5-20#2（depgraph.json）。
- 【确证】根（入度 0）**19 个** = 14 个页面入口 + `app.js.bin` + 4 个独立组件模块（CommonExpression、Vocabulary、ApolloCommonExpression、ApolloVocabulary）；出度为 0 的模块 **19 个**；出度之和 = 242。
- 【确证】入度 Top 10：VerticalScroller-2736f438（22）、index-769c19d5（17）、BackButton-747936d2（16）、BackButton-4d54e94f（14）、globalManager-842ef7f6（14）、Constant-995dda7d（13）、retry_icon-e042accb（13）、HorizontalScroller-bb43ef7f（9）、ColorButton-8393bdb6（8）、ColorButton-c15ee06b（8）。
- 【确证】出度 Top 10：ApolloTalkView（20）、index-41e092c4（19）、vIndex-793be609（19）、apolloIndex-9998b16e（18）、indexPage-86648561（15）、TalkView（13）、ApolloIELTSDetail（11）、IELTSDetail（11）、ApolloReportDetailPage（9）、ReportDetailPage（9）。
- 【确证】`index-769c19d5.js.bin`（34 atom，出度 0）被 17 个模块 require，是统一 HTTP 桥封装（hiEcho/baseUrl/httpBridge，见 §6）；`Constant-995dda7d.js.bin`（13 入度）是共享常量表（含 ScanTransl/Settings/UserCenter/Zanzan 平台名）。
- 【推断】边方向 = 「模块 → 其 require 的模块」（webpack 风格 `./X.js` 路径串 + 同包文件名）；运行时按需装载未验证。
- 【确证】存在**基础/Apollo 双实现**：TalkView / ApolloTalkView、ReportDetailPage / ApolloReportDetailPage、IELTSDetail / ApolloIELTSDetail、SceneIntroPage / ApolloSceneIntroPage、TeachDetailPage / ApolloTeachDetailPage、CommonExpression / ApolloCommonExpression、Vocabulary / ApolloVocabulary；Apollo 版通常 atom 更多（如 TalkView 885 → ApolloTalkView 1,308），并新增 points-service、词卡查词、y05 主题样式 atom。

| 模块（去 .js.bin） | 出度 | 指向（短名） |
|---|---|---|
| app | 1 | logManager-ae4935c9 |
| index | 1 | echo-8c7b1507 |
| TalkView | 13 | index-769c19d5、VerticalScroller、HorizontalScroller、ColorButton、RequestNetwork-ccf0d986、globalManager、soundPlayerManager、talk_mask、BaseToolIcon、Constant 等（全表 L5-20#2） |
| ApolloTalkView | 20 | FreeTalkRobot、Constant、logManager、globalManager、soundPlayerManager、Loading-66b9474b、BackButton-747936d2、BaseToolIcon、brightness、hiEcho 等（全表 L5-20#2） |
| indexPage-86648561 | 15 | RolePage、RequestNetwork-706dc5aa、TitleBar、globalManager、logManager、BaseToolIcon、Constant、confirm_color、userCenterManager 等 |
| index-769c19d5（HTTP 桥） | 0 | 仅 atom：hiEcho/HiEcho/getHiEchoManager/baseUrl/httpBridge/GET/params/timeout/useCookies/code/data |
| exit2-f9a3e43c（录音服务客户端） | 1 | BackToolButton-bd094f9e |

注：表格为阅读用短名；权威清单以 L5-20#2 为准。

## 4. 生命周期钩子

- 【确证】`app.js.bin` 含应用级钩子 atom：`beforeVueInstantiate`、`App`、`onLaunch`、`onShow`、`onHide`、`onDestroy`、`Page`、`__AppClazz`、`__loadModuleDefault`、`__pages`、`useDefaultBasePageClass`。
- 【确证】`index.js.bin` 含页面壳钩子：`Page`、`onLoad`、`onNewOptions`、`onShow`、`onHide`、`onUnload`、`setRootComponent`、`$root`、`pageShowing`、`pageHidden`（无 `onNewOptions` 之外的创建钩子）。
- 【推断】`Page({...})`/`App({...})` 在 `$falcon` 下注册页面/应用类；`beforeVueInstantiate` 为 Vue 实例化前扩展钩子；`pageShowing`/`pageHidden` 为框架页面可见性回调。

| 钩子/键 | 出现模块数（精确 atom 匹配） | 置信 |
|---|---|---|
| beforeVueInstantiate / onLaunch / onDestroy | 各 1（仅 app） | 【确证】 |
| onLoad / onUnload / onNewOptions | 各 5 | 【确证】 |
| onShow / onHide | 各 6 | 【确证】 |
| pageShowing / pageHidden | 各 8 | 【确证】 |
| created | 20 | 【确证】 |
| mounted | 23 | 【确证】 |
| beforeDestroy | 12 | 【确证】 |
| destroyed | 4 | 【确证】 |
| updated / activated / deactivated / beforeCreate / beforeMount / beforeUpdate / errorCaptured | 各 0 | 【确证】 |
| render | 41 | 【确证】 |
| staticRenderFns | 40 | 【确证】 |
| _scopeId / __file | 各 40 | 【确证】 |
| watch | 6 | 【确证】 |
| computed | 27 | 【确证】 |
| methods | 30 | 【确证】 |
| mixins | 5 | 【确证】 |
| themes | 41 | 【确证】 |
| launchMode | 10 | 【确证】 |
| backpressed | 6 | 【确证】 |

- 【确证】`launchMode` 的取值 atom 为 `multi-instance`（TalkView、ApolloTalkView 的 `navTo ReportDetailPage` 均带 `multi-instance`、`inAnimation/outAnimation`）。
- 【确证】`$falcon` 在 36 个模块出现；`Page` 在 6 个、`App` 在 1 个；`$service_proxy` 在 10 个模块（L5-20#1、#8）。

## 5. 原生库与 .so API 全表

### 5.1 两个 ELF（预设包 `libs/arm64-orange/`；aarch64 ELF64 LSB，ET_DYN，.symtab 缺失=已 strip）【确证】

| 文件 | 字节 | sha256（前 12） | dynsym | 导出（FUNC/OBJECT/SECTION/NOTYPE） | UND | NEEDED | 节数 |
|---|---|---|---|---|---|---|---|
| libbusiness_hiecho.so | 309,160 | a7e874c788d0 | 826 | 666（510 / 147 / 2 / 7） | 160 | 66 | 25 |
| libjsapi_hiecho.so | 104,392 | 79e845f9039a | 366 | 224（175 / 40 / 2 / 7） | 142 | 67 | 25 |

- 【确证】口径：dynsym 为 `readelf -W --dyn-syms -D` 解析出的符号行数（不含 NULL 符号行）；导出 = ndx≠UND；UND = 未定义导入；两者相加等于 dynsym（666+160=826；224+142=366）。完整 sha256 见 L5-20#3 / #4。
- 【确证】SONAME 均为自身文件名；两者均有 RPATH（值含构建机绝对路径，已脱敏为 `<build-path-redacted>`），无 RUNPATH（L5-20#3）。
- 【确证】`libbusiness_hiecho.so` NEEDED（66）含 `libquickjs.so`、`libJQuickBase.so`、`libfalcon.so`、`libjsapi_proxy.so`、`libyddal_business.so`、`libyddal_business_core.so`、`libyddal_base_dict.so`、`libyocr.so`、`libYoudaoStitch.so`、`libmini-llm.so`、`libqwen2translate.so`、`libyddal_base_nmt.so`、`libmini-nmt.so`、`libsqlite3.so.0`、`libcpr.so`、`libcurl.so.4`、`libssl.so.1.1`、`libcrypto.so.1.1`、`libubus.so`/`libubox.so`、`libavcodec.so.58` 等（全表 L5-20#3）。
- 【确证】`libjsapi_hiecho.so` NEEDED（67）首项为 `libbusiness_hiecho.so`，其后与 business 基本同集合（含 `libquickjs.so`、`libJQuickBase.so`、`libfalcon.so`、`libjsapi_proxy.so` 等）→ JS 库依赖业务库（L5-20#3）。

### 5.2 JS 可见原生 API 全表 —— 模块 `hiEcho`（JSHiEchoProxy + JSHttpProxy）【确证】

- 【确证】模块注册痕迹（libjsapi 字符串/符号）：`hiEcho_module_init`（`JS_NewCModule`/`JS_SetModuleExport`/`JS_AddModuleExport` 导入）、`registerCModuleLoader`、模块名 `hiEcho`（另有 `HiEcho`、`HIECHO`）、plain 导出 `custom_init_jsapis`（64 B，GLOBAL FUNC）（L5-20#3、#17）。
- 【确证】JQ 模板绑定实例：`JQFunctionTemplate::SetProtoMethod<JSHiEchoProxy>`；`JQObjectTemplate::Set<JSHiEchoProxy, int, string, string>`（对应 OnRequestDataResult 三参信号）（L5-20#3、#17）。

| 类 | 方法 | 形态 | 符号形态 / 字节 |
|---|---|---|---|
| JSHiEchoProxy（2 JS 可调） | requestData | API | `JSHiEchoProxy::requestData(JQFunctionCallbackInfo&)`，**1,172 B**，GLOBAL FUNC |
| | createMessageId | API | `JSHiEchoProxy::createMessageId(JQFunctionCallbackInfo&)`，**132 B**，GLOBAL FUNC |
| JSHiEchoProxy（6 其他） | initObserver | 内部 | `JSHiEchoProxy::initObserver()`，**744 B**，GLOBAL FUNC |
| | OnRequestDataResult | 回调/信号 | `(int, string const&, string const&)`，**208 B**，GLOBAL FUNC |
| | OnGCCollect | GC | `JSHiEchoProxy::OnGCCollect()`，**140 B**，GLOBAL FUNC |
| | ~JSHiEchoProxy ×3 | 析构 | 156 / 156 / 40 B，WEAK FUNC（D0/D1/D2） |
| JSHttpProxy（3，WEAK 共享代理类） | baseUrl | API | `JSHttpProxy::baseUrl(JQFunctionCallbackInfo&)`，**296 B**，WEAK FUNC |
| | httpBridge | API | `JSHttpProxy::httpBridge(JQAsyncCallbackInfo&)`，**4,192 B**，WEAK FUNC（+ lambda `operator()(cpr::Response const&)` 528 B） |

- 【确证】libjsapi plain 导出（GLOBAL OBJECT，各 8 B）：`secretKey`、`appId`、`url`、`keyId`、`testUrl`、`module`；另有 `custom_init_jsapis`（FUNC 64 B）及 `_edata/__bss_start/_end` 等链接器符号（L5-20#11、#16）。
- 【确证】libjsapi 字符串含注册名 `baseUrl`、`createMessageId`、`httpBridge`、`onRequestDataResult`、`requestData`，以及 `appId`/`keyId`/`secretKey`/`testUrl`、`POST`、`isPost`、`isUseCookies`、`cookies`、`timeout`、`method`（L5-20#17）。
- 【推断】JS 侧 `getHiEchoManager()` 取得的对象即 native 模块 `hiEcho` 的代理（含 JSHiEchoProxy 的 requestData/createMessageId 与 JSHttpProxy 的 baseUrl/httpBridge）；JS atom `hiEcho` 被 13 个模块引用，`getHiEchoManager` 被 3 个模块引用。未反编译，方法归属以 dynsym 名称为准。

### 5.3 libbusiness_hiecho.so 实现面（无 JS 类）【确证】

| 顶层命名空间（导出 FUNC 分组） | 符号数 |
|---|---|
| std（含模板实例） | 330 |
| nlohmann | 110 |
| **YHIECHO** | **28** |
| YDALBASEAPI（httpSSE + observer） | 16 |
| cpr | 17 |
| 其他（typeinfo/vtable/void 模板实例等） | 剩余 |

- 【确证】YHIECHO 关键符号：`YHiEchoManager`（ctor 372 B、dtor 268 B、`requestData(...)` 180 B GLOBAL）、`YHiEchoManagerPrivate`（ctor 388 B、dtor 328 B、`requestData(...)` **3,084 / 1,904 / 56 B** 多实例 WEAK、`writeTTSAudio(const string&, const string&, const string&)` **432 / 148 / 56 B** 多实例 WEAK、`clearTTSFiles()` 384 B）、`extract_sse_data(const string&)` 244 B GLOBAL、`writeTTSFileThread`、`clearTTSFilesThread`、`ImageDataOutput(unsigned char)` 16 B、`ImageDataOutputString`、`operator<<(ostream&, cpr::Multipart const&)` 136 B、`sseData`/`sseTmpData`（L5-20#12、#3）。
- 【确证】YDALBASEAPI 16 符号含 `httpSSE::v0::YHttpSSE::asyncSSE<string, cpr::WriteCallback, map<string,string>, cpr::Multipart, int, cpr::Cookies>`、`YHttpSSE::clearCompletedTasks`、`YHttpSSE::reset`、ctor/dtor；`observer::detail::ObserverImpl<int,string,string>::emit<YHIECHO::RequestResultType, ...>` 实例 3 个；`youdao_str_hash`（L5-20#12）。
- 【确证】libbusiness 自带 cpr/nlohmann 模板实例与 `httpSSE::v0::YHttpSSE`（SSE HTTP 客户端）+ `cpr::Multipart`（multipart 上传/流式响应）→ 【推断】对话流式响应与 TTS 写入均由 native 业务层完成。
- 【确证】libbusiness 字符串（L5-20#16）：`text/event-stream`、`application/json`、`Content-type`、`Accept`、`[DONE]`、`dictpen_keyid`、`content`、`content_latex`、`messageImages`、`multipart`、`tts_sentence`、`dictpen_show_text`、`dictpen_receive_done`、`sse_failure_msg`、`ttsAudios/`、`tts_audio.mp3`、`requestData === header Content-type: `、`requestData === isSseFailureMessage return.`、`requestData === splitTransformData: `、`requestData === sseTmpData: `、`YHttpSSE created:`、`task finish `、`tasks is full: `、`writeTTSAudio`、`clearTTSFiles`、SSML 模板 `<speak ...><voice ...><prosody rate="%s">%s</prosody></voice></speak>`。

## 6. JS→native 桥调用点

### 6.1 应用自有桥（hiEcho → JSHiEchoProxy / JSHttpProxy → YHiEchoManagerPrivate）

- 【确证】atom 精确命中（L5-20#1、#10）：模块名 `hiEcho` 被 **13** 个模块引用：ApolloIELTSDetail、ApolloReportDetailPage、ApolloSceneIntroPage、ApolloTalkView、IELTSDetail、ReportDetailPage、RolePage、SceneIntroPage、TalkView、apolloIndex-9998b16e、index-41e092c4、index-769c19d5、vIndex-793be609。
- 【确证】`getHiEchoManager` 在 **3** 个模块：TalkView、ApolloTalkView、index-769c19d5；`createMessageId` 在 **2** 个：TalkView、ApolloTalkView；`baseUrl` 与 `httpBridge` 各在 **1** 个：index-769c19d5。
- 【确证】`requestData` atom 仅出现在 apolloIndex-9998b16e 与 indexPage-86648561（两处均为 Vue 侧话题请求方法名，邻近 `$npage`/`cardList`）；`onRequestDataResult` atom 在 57 个 js.bin 中 **0 命中**；原始字节扫描 57 个 js.bin 同样确认 TalkView/ApolloTalkView 无 `requestData` 字节串（L5-20#1、#10）。→【未知】native `JSHiEchoProxy::requestData` 与 `OnRequestDataResult` 在 JS 侧的实际调用/接收方式未确认；【推断】对话流式请求仍由 native 侧完成（libjsapi 注册名 requestData/onRequestDataResult + libbusiness `/teacherp/chat/ask/sse`、[DONE]、dictpen_show_text/tts_sentence 字段）。
- 【推断】`index-769c19d5` 的 `getHiEchoManager()` → `baseUrl()` 取基址 → `httpBridge({method, url, params, timeout, useCookies})`（默认 `GET`，`isArray`/`stringify` 组参，日志 `fe log request: `）→ 解析 `code`/`data`；与 libjsapi 字符串的 `method/timeout/POST/useCookies/params/isPost/isUseCookies/cookies/osAppVersion/yduuid/keyfrom/abtest/userVoice` 吻合。

| # | JS 模块 | 桥入口 atom（确证存在） | 推断调用链/参数 |
|---|---|---|---|
| 1 | index-769c19d5.js.bin（34 atom，出度 0，入度 17） | `hiEcho`、`HiEcho`、`getHiEchoManager`、`baseUrl`、`httpBridge`、`GET`、`method`、`url`、`params`、`timeout`、`useCookies`、`isArray`、`stringify`、`fe log request: `、`code`、`data` | 【推断】统一 HTTP 桥封装：取 hiEcho 代理基址 → httpBridge 发 GET/POST（params/timeout/useCookies）→ 回 code/data |
| 2 | TalkView.js.bin（885 atom） | `hiEcho`、`getHiEchoManager`、`createMessageId`、`startSpeech`、`stopSpeech`、`setSpeechInfo`、`getWhetherConnect`、`chatWithEcho`、`uploadVoice`、`uploadVoiceEvalute`、`initChat`、`getSuggest`、`appendChat`、`stopChat`、`robotMessageEnd`、`cancelSendMessage`、`asrResultStringChanged`、`isSendingMessage`、`taskId`、`recordContent`、`chatRounds`、`maxChatCount`、`currentTalkType`（freeTalk/sceneTalk/ielts/teach）、`sampleEssay` | 【推断】对话主控：initChat(/chat/topic/create→taskId) → 按住说话（record-service）→ uploadVoice(/chat/topic/voice/upload，wav 落盘 `/userdisk/record/fromHiEchoRecordContentStop.wav`) → chatWithEcho（native SSE）→ getSuggest → evaluate → 结束跳报告 |
| 3 | ApolloTalkView.js.bin（1,308 atom） | 同 TalkView + `$service_proxy`、`falcon://8001691056137658/points-service`、`httpGetPoints`/`httpGetMallGoodsList`/`httpGetHeadFrameList`/`httpGetSignFacade`/`httpRetCode` 等积分/商城/头像框方法名、`LookupWordPopView.vue === onShowLookupWordResult`、`ScanTransl`、`onHideLookupWordResult`、`robotName` | 【推断】Apollo 版对话：在 TalkView 能力上叠加积分任务/商城/头像框（points-service）与查词跳转（ScanTransl） |
| 4 | index-769c19d5.js.bin + userCenterManager-fb2bbe2b.js.bin | `getUserCenterManager`、`falcon://8080282263329158/userCenter`、`/unloggedPage`、`checkAndOpenLoginView`、`islogin` | 【推断】登录态检查与未登录跳转 |
| 5 | exit2-f9a3e43c.js.bin（463 atom） | `$service_proxy`、`falcon://8001670668055425/record-service`、`startRecord`、`stopRecord`、`setSpeechInfo`、`getWhetherConnect`、`connectSignal`、`setOnDisconnectedFunc`、`setOnConnectFunc`、`onShortAsrResultChanged`、`onShortServiceStateChanged`、`getAsrTransServiceState`、`badwordsSent`、`breakStreamResult`、`fromHiEchoRecordContentStart`/`Stop` | 【推断】录音/ASR 客户端：连接 record-service，短语音识别结果与断连/脏词信号回调，录音文件落 `/userdisk/record/fromHiEchoRecordContent{Start,Stop}` |
| 6 | indexPage-86648561.js.bin（1,329 atom） | `hiEcho`、`getUserCenterManager`、`/user/setting/get`、`/child/user/setting/get`、`/user/setting/save`、`/chat/topic/recommend`、`/chat/topic/teach/recommend`、`/role/list`、`/ielts/topic/list`、`/child/homepage`、`requestData`（Vue 方法）、`navTo`、`SceneIntroPage`、`IELTSDetail`、`ChildTopicDetailPage`、`RolePage` | 【推断】首页：读设置/角色/推荐话题/雅思题库；进入 SceneIntroPage、IELTSDetail、ChildTopicDetailPage 或 RolePage |
| 7 | ReportDetailPage.js.bin / ApolloReportDetailPage.js.bin | `hiEcho`、`/chat/topic/report/get`、`/chat/topic/report/get/more`、`/ielts/report/summary`、`taskId`、`summaryRequestCount`、`requestReportDetail`、`requestSummary`、`getCommonExpressions` | 【推断】报告详情：按 taskId 拉取报告/更多/雅思总结与常用表达 |
| 8 | FreeTalkRobot-f6a15ba6.js.bin（1,184 atom） | `/chat/topic/report/list`、`/user/setting/get`、`/user/setting/save`、`requestReport`、`requestSettings`、`saveSettings`、`reportName`、`dialogueBeginTime`、`dialogueEndTime` | 【推断】对话历史/报告列表与对话设置表单（发音/语速/阶段/级别） |
| 9 | RolePage-adbf4bac.js.bin（367 atom） | `hiEcho`、`/role/list`、`/user/setting/save`、`/assets/echo_v1.mp3`、`/assets/daniel_v1.mp3`、`/assets/sherry_v1.mp3`、`robotNameChanged`、`isUsing`、`roleKey` | 【推断】人物/音色选择：拉角色列表、试听本地音色 mp3、保存设置 |
| 10 | SceneIntroPage / ApolloSceneIntroPage / TeachDetailPage / ApolloTeachDetailPage / IELTSDetail / ApolloIELTSDetail / ChildTopicDetailPage | `hiEcho`、`/chat/topic/create`、`/chat/topic/start`（部分含 `/ielts/topic/list`） | 【推断】进入对话前准备页：创建/开始话题对话 |

### 6.2 宿主/系统服务桥（`$service_proxy`，10 个模块）【确证字面量 + 推断语义】

| 模块 | 服务字面量 | 置信 |
|---|---|---|
| userCenterManager-fb2bbe2b.js.bin | `falcon://8080282263329158/userCenter` + `falcon://8001650599023931/mediaPlayerService` + `/unloggedPage` | 【确证】字面量；语义【推断】用户中心 + 播放器 |
| exit2-f9a3e43c.js.bin | `falcon://8001670668055425/record-service` | 【确证】；语义【推断】录音/ASR（startRecord/stopRecord/onShortAsrResultChanged） |
| ApolloTalkView.js.bin | `falcon://8001691056137658/points-service` | 【确证】；语义【推断】积分/任务/商城（httpGetPointsMissionList/httpGetMallGoodsList/httpGetHeadFrameList 等方法名） |
| lookupServiceManager-c8477f3d.js.bin | `falcon://8080252464522508/lookup` | 【确证】；语义【推断】查词（TalkView/ApolloTalkView 词卡点击） |
| 其它 6 模块（TalkView、ApolloVocabulary、Vocabulary、apolloIndex-9998b16e、index-41e092c4、vIndex-793be609） | `$service_proxy` atom（无固定服务串） | 【确证】出现；具体服务【未知】 |

- 【确证】`$falcon` atom 出现在 36 个模块；`navTo` 12 个模块；`launchMode` 10 个模块；`$service_proxy` 10 个模块（L5-20#1、#8）。
- 【确证】宿主级 JSAPI（libjsapi_export*.so 及 L4-01/L4-02 类表）不在本桶重扫，归属以那些桶为准（【未知】本桶未做宿主 JSAPI 交叉表）。

## 7. 请求协议与云端端点

### 7.1 原生字符串端点（L5-20#13、#14、#15、#16、#17）

| 字符串 | 来源库 | 含义 | 置信 |
|---|---|---|---|
| `https://echo.youdao.com` | libjsapi | HTTP 基址（生产） | 【确证】出现；生产角色【推断】 |
| `https://echo-test.youdao.com` | libjsapi | 测试基址 | 【确证】出现；测试角色【推断】 |
| `https://dictpen-server.youdao.com` | libbusiness | SSE/TTS 基址（生产） | 【确证】出现；生产角色【推断】 |
| `https://dictpen-server-test.youdao.com` | libbusiness | 测试基址 | 【确证】出现；测试角色【推断】 |
| `/teacherp/chat/ask/sse` | libbusiness | 对话 SSE 路径 | 【确证】路径 |
| `/zhiyun/tts` | libbusiness | 智云 TTS 路径 | 【确证】路径；调用方是否为 HiEcho 对话【未知】 |
| `/userdisk/record/fromHiEchoRecordContentStop.wav` | JS atom（TalkView/ApolloTalkView） | 录音落盘路径 | 【确证】atom；用途【推断】 |

- 【确证】libbusiness 上下文（URL 邻近 ±700B）：`dictpen-server(-test)` 紧邻 `HIECHO`、`YHttpSSE`、`json.exception`、`~YHiEchoManagerPrivate` 等 → 两基址属 HiEcho 模块常量池（L5-20#15）。
- 【确证】libjsapi 上下文：`echo(-test).youdao.com` 邻近 `8001712908385557`、一个 32 字符硬编码凭据串（已掩码）、`dictpen-virtual-human`、`HIECHO`、`JSHttpProxy`、`r.text/r.url/r.status_code/r.error.message`、`method/timeout/POST/useCookies/isPost/isUseCookies/cookies/osAppVersion/params/AppStore/vendor/network/yduuid/dictpen/keyfrom/abtest/userVoice`（L5-20#15、#17）。

### 7.2 JS atom 相对路径（API 形态 19 条 + 非 API 5 条，L5-20#1、#8）

| 路径 atom | 出现模块 | 推断语义 |
|---|---|---|
| `/chat/topic/create` | TalkView、ApolloTalkView、IELTSDetail、ApolloIELTSDetail、SceneIntroPage、ApolloSceneIntroPage | 创建话题对话（返回 taskId/intro/introVoiceUrl） |
| `/chat/topic/start` | TalkView、ApolloTalkView | 开始一轮对话（带 dialogueId/userContent） |
| `/chat/topic/end` | TalkView、ApolloTalkView | 结束对话（邻近 `POST`、`/chat/topic/report/get`） |
| `/chat/topic/evaluate` | TalkView、ApolloTalkView | 评测本轮用户语音 |
| `/chat/topic/suggest` | TalkView、ApolloTalkView | 获取提示/建议 |
| `/chat/topic/voice/upload` | TalkView、ApolloTalkView | 上传录音（userVoice） |
| `/chat/topic/report/get`、`/chat/topic/report/get/more` | TalkView、ApolloTalkView、ReportDetailPage、ApolloReportDetailPage | 报告详情 / 更多常用表达 |
| `/chat/topic/report/list` | FreeTalkRobot、indexPage-86648561 | 报告列表（带 types/pageNum） |
| `/chat/topic/recommend` | indexPage-86648561、apolloIndex-9998b16e | 推荐话题 |
| `/chat/topic/teach/recommend` | indexPage-86648561、apolloIndex-9998b16e | 教学推荐话题 |
| `/user/setting/get` | TalkView、ApolloTalkView、FreeTalkRobot、apolloIndex、indexPage | 读取对话设置（langType/speedType/stage） |
| `/user/setting/save` | FreeTalkRobot、RolePage-adbf4bac、indexPage-86648561 | 保存设置（langTypeKey/levelKey/speedKey/roleKey） |
| `/role/list` | TalkView、ApolloTalkView、RolePage-adbf4bac、apolloIndex、indexPage | 角色列表（Daniel / Sherry / Echo，isUsing） |
| `/ielts/topic/list` | indexPage-86648561、apolloIndex-9998b16e | 雅思话题列表（Part 1 / Part 2&3） |
| `/ielts/report/summary` | ReportDetailPage、ApolloReportDetailPage | 雅思报告总结 |
| `/child/homepage` | indexPage-86648561 | 儿童模式首页（childFreeTalk / childModelType） |
| `/child/user/setting/get`、`/child/user/setting/save` | indexPage-86648561 | 儿童模式设置读写 |

- 【确证】另 5 个斜杠 atom 不属于上述 API 形态：`/index`（Apollo 首页组件内）、`/systemSelectionApollo`、`/unloggedPage`（userCenter 跳转）、`/wifi`（RequestNetwork 跳转 `falcon://Settings/wifi` 的拼接片段）、`/100`（FreeTalkRobot，疑似进度/阈值参数）→ 【未知】是否均为路由片段，未逐一确认。
- 【确证】请求字段/响应 atom：`method`、`url`、`params`、`timeout`、`useCookies`、`POST`、`taskId`、`dialogueId`、`userVoice`、`userContent`、`types`、`pageNum`、`roleKey`、`langTypeKey`、`levelKey`、`speedKey`、`subType`、`category`、`offset`、`part`、`topicId`、`code`、`data`、`httpRetCode`（L5-20#1）。
- 【确证】native 侧 SSE/TTS 协议字段：`text/event-stream`、`application/json`、`Content-type`、`Accept`、`[DONE]`、`dictpen_keyid`、`content`、`content_latex`、`messageImages`、`multipart`、`tts_sentence`、`dictpen_show_text`、`dictpen_receive_done`、`sse_failure_msg`、`tTSAudios/`、`tts_audio.mp3`；日志串 `requestData === isSseFailureMessage return.`、`requestData === splitTransformData: `、`requestData === sseTmpData: `、`task finish `、`tasks is full: `（L5-20#16）。
- 【未知】签名/鉴权算法：未见可用 sign 步骤描述；JS 侧用 `appId` atom（TalkView/ApolloTalkView），native libjsapi 有 `appId`/`keyId`/`secretKey`/`testUrl` 全局对象符号与同名字符串；具体加签步骤未反编译、未抓包 → 不在本卡下结论；凭据值已脱敏（§12）。

## 8. 资源清单

- 【确证】`images/` 743 文件（176,705,854 B）：PNG 724 + GIF 19（32 位 hex 文件名平铺）；最大为 19 个 GIF（前 5：15,734,622 / 13,319,646 / 12,504,072 / 12,406,396 / 9,687,907 B）；`assets/` 5 文件（385,949 B）：`daniel_v1.mp3`、`echo_v1.mp3`、`sherry_v1.mp3`、`images/app_icon/theme-popcorn/app_icon.png`、`images/app_icon/theme-y07/app_icon.png`（L5-20#4、#22、#7）。
- 【确证】图片引用对账（L5-20#7）：atom 中 `images/<hex>.png|gif` 引用 **706** 个且全部命中盘上（0 缺失）；未静态引用 **37** 张；19 个 GIF 全部被引用。
- 【确证】assets 引用：2 个图标由 app.js 的 `Icons`/`props.Icons` 引用；3 个 mp3 由 `RolePage-adbf4bac` 以带前导斜杠的 atom `/assets/echo_v1.mp3`、`/assets/daniel_v1.mp3`、`/assets/sherry_v1.mp3` 引用（→ 5 个 assets 全部有引用）。注：`img_audit.json` 的 `referenced_assets_static=2` 只统计无前导斜杠的 atom，`stats_extra.json.assets_refs_all=5` 为修正口径（L5-20#7、#10）。
- 【确证】6 个图片桩模块（atom < 14 且含 images/ path）：button_background-60f63aec、confirm_color-681ad8ad、learn_icon-7fa629e3、retry_icon-e042accb、sequence_icon-88f3aa7d、talk_mask-3b7b8c09。
- 【确证】UI 文案：220 条 UTF-16LE 宽 atom（去重 121），分布于 17 个模块；Top：indexPage-86648561（39）、ApolloTalkView（34）、TalkView（29）、FreeTalkRobot（27）、ApolloReportDetailPage（19）、ReportDetailPage（18）、apolloIndex（11）、SceneIntroPage/ApolloSceneIntroPage（各 5）、RolePage-adbf4bac（4）、ChildTopicDetailPage（3）、ApolloCommonExpression/CommonExpression（各 3）、ApolloTeachDetailPage（1）、ApolloVocabulary（1）、Vocabulary（1）、IELTSDetail（2）、HorizontalSelecter（2）、Loading-66b9474b（2）；全量见 L5-20#6。
- 【确证】宽 atom 功能词条（去重口径）：对话、自由对话、场景对话、雅思考试、教学模式、儿童模式、发音评分、语法评分、高频词汇、常用表述、AI 润色、范文、人物选择、对话设置、发音设置、语速设置、对话阶段设置、级别选择、难度设置、历史报告、查看报告、立即使用、正在使用、松手发送、松手撤回。
- 【确证】未见独立 .css/.less/字体文件：样式以内联对象 + `themes`/`style`/`styles` atom 存储；`data-v-*` 作用域 id **136** 个；`.vue` 源路径 atom 150 个互异（如 `src/pages/page/TalkView.vue`、`src/components/ExitDialog.vue`、`src/components/apollo/SettingSelectButton.vue`、`src/pages/page/apollo/RequestNetwork.vue`、`src/pages/page/RequestNetwork.vue` 等）。

## 9. 渲染路径

- 【确证】框架为 falcon（`$falcon` 36 模块、`Page` 6 模块、`App` 1 模块、`__AppClazz`、`__loadModuleDefault`、`__pages`、`useDefaultBasePageClass`、`beforeVueInstantiate`、`$falcon.env.custom.theme`、`themeName`、`_classSuffix`、`isY05`、`isY03Theme`）；页面为 Vue 2 编译产物：`_compiled`、`_withStripped`、`$createElement`、`_self`、`render`（41 模块）、`staticRenderFns`（40）、`_scopeId`/`__file`（各 40）【确证】。
- 【确证】theme atom：`app.js.bin` 列出 14 个（theme-coco、theme-almond、theme-x3s、theme-plum、theme-melon、theme-olive、theme-popcorn、theme-apollo、theme-hermes-plus、theme-y03、theme-y06、theme-y02-1、theme-y05、theme-y07）；全部模块合计 **22** 个互异 theme-* atom（另含 theme-exam、theme-hermes、theme-pear、theme-pineapple、theme-y03-270、theme-y07-270、theme-y09、theme-y11）（L5-20#9）。
- 【确证】app.js 的 `isSingleJsBundle`、`__KEYFRAMES`（多组 anim-in/out 关键帧 + translate/scale/rotate 变换）、`env.process.NODE_ENV=development`、`logSpy`/`rlogs`/`$log`、`useDefaultBasePageClass`。
- 【确证】页面 props/配置 atom：`addDesktop` 15 平台、`Icons`（popcorn/y02-1/y07）、`supportUnInstall`、`otaVersion 4.8.6`、`hi-echo`、`version 2.8.10`；`launchMode=multi-instance`（10 模块）。
- 【推断】加载顺序：`app.js.bin`（App/Page + pages 表 + themes + props）→ 运行时装载页面入口 → `index.js.bin` 的 `onLoad` 里 `setRootComponent` 挂载 `echo-8c7b1507` 根组件 → Vue `render`/`staticRenderFns` 渲染并套 `data-v-*`/`themes`；基础版与 Apollo 版的切换条件未确认（【未知】）。

## 10. 跨应用导航

| 触发模块 | 机制 | 目标字面量/常量 | 携带参数 atom | 置信 |
|---|---|---|---|---|
| userCenterManager-fb2bbe2b | `$service_proxy` | `falcon://8080282263329158/userCenter`、`falcon://8001650599023931/mediaPlayerService` | `checkAndOpenLoginView`、`getIsBusy`、`getWhetherConnect` | 【确证】字面量；语义【推断】 |
| exit2-f9a3e43c | `$service_proxy` | `falcon://8001670668055425/record-service` | `startRecord`、`stopRecord`、`setSpeechInfo` | 【确证】；语义【推断】录音/ASR |
| ApolloTalkView | `$service_proxy` | `falcon://8001691056137658/points-service` | `httpGetPoints`、`httpGetPointsMissionList`、`httpGetMallGoodsList`、`httpGetSignFacade` | 【确证】；语义【推断】积分/商城 |
| lookupServiceManager-c8477f3d | `$service_proxy` | `falcon://8080252464522508/lookup` | — | 【确证】；语义【推断】查词 |
| RequestNetwork-706dc5aa / RequestNetwork-ccf0d986 | `navTo` | `falcon://` + `Settings` + `/wifi` | `requestCloseDialog`、`requestNetwork` | 【确证】atom；语义【推断】去设网络 |
| TalkView / ApolloTalkView | `navTo` | `ReportDetailPage` / `ApolloReportDetailPage` | `multi-instance`、`inAnimation`/`outAnimation`、`reportDetail`、`taskId` | 【确证】atom；语义【推断】看报告 |
| indexPage-86648561 | `navTo` | `SceneIntroPage`、`IELTSDetail`、`ChildTopicDetailPage`、`RolePage`、`IELTSDetail`（params/subType/category/offset） | `part`、`topicId`、`subType`、`category`、`offset` | 【确证】atom；语义【推断】 |
| userCenterManager-fb2bbe2b / apolloIndex / indexPage | `navTo` | `UserCenter` + `/unloggedPage`；`ScanTransl`；`Zanzan` | `ScanTransl`（词卡查词跳转，`LookupWordPop.vue === lookupAndJumpToScanTransPage === navto==scantransl`） | 【确证】atom；语义【推断】 |
| ApolloVocabulary / Vocabulary | `$jump`/`navTo` | `falcon://` + `ScanTransl` + `/index` | — | 【确证】atom；语义【推断】查词 |

- 【确证】`Constant-995dda7d.js.bin` 是共享常量表（含平台名 ScanTransl/Settings/UserCenter/Zanzan）；本包 appid 8001712908385557 出现在 libjsapi 字符串与 libbusiness 字符串（appId 字段）、以及各凭据上下文（L5-20#1、#16、#17）。
- 【未知】`falcon://` 前缀 + 常量名拼接的其它 navTo 目标未逐一解析；L5-00 统计的 targets（ScanTransl/index 3、Settings/wifi 2、Zanzan/index 1、UserCenter/unloggedPage 2）与本卡 atom 命中一致但未 decompile 确认。

## 11. 设备安装形态与运行态证据（recorded）

### 11.1 只读探针（L5-20#18、#33）

- 【确证】已安装树 `/userdisk/secondary/miniapp/data/mini_app/pkg/8001712908385557/`：`b/`（代码）与 `data/`（空目录，0 文件）。
- 【确证】`b/` 共 **809** 文件 = 57 `*.js.bin` + 743 images + 5 assets + 2 `.so` + manifest.json + app_icon.png（与预设包 809 一致）。
- 【确证】`b/manifest.json`：version=2.8.10、appid=8001712908385557、appName=Hi Echo、cert 807 条、md5 `7105ff4ad7af41ba96389efd886b22cf`（= 预设 manifest md5）；`b/app.js.bin` md5 `874c6b646cfd02eeeffdb642cabb3574`（= 预设 app.js.bin md5）→ 安装内容与预设 2.8.10 一致。
- 【确证】`b/libs/` 两个 .so 被改名并放大：`libbusiness_hiecho_1476917132.so` **443,352 B**（预设 309,160，+134,192）、`libjsapi_hiecho_1476917132.so` **222,880 B**（预设 104,392，+118,488）；均不在本包 manifest cert 的键（cert 记 `libs/arm64-orange/libbusiness_hiecho.so` / `libjsapi_hiecho.so` 及预设大小）→ 设备自身树与其 manifest cert 的 .so 名/大小不一致（同 C-044–C-050 型）。
- 【确证】`du -sh` 该 pkg 目录 173M；`/usr/bin/miniapp` 进程 pid 260（root）；探针时 `/proc/260/maps` 中 `hiecho` 命中 **0** 行 → 该时刻未装载本应用 .so（无法判断是否曾在前台）。
- 【确证】L5-00 记录（W5）该 appid：apps.json `active_dir=b`、`size_kb=176904`、`cert_entries=807`、`libs=libbusiness_hiecho_1476917132.so(443352)/libjsapi_hiecho_1476917132.so(222880)`，与本桶探针一致（两套独立记录相互印证）。
- 【未知】无本应用日志/抓包/截图；无法给出页面切换、ASR/SSE 时序、报告渲染的运行证据。

### 11.2 预设 2.8.10 与设备已安装对比

| 项 | 预设 2.8.10（.amr） | 设备 b/（只读探针） | 置信 |
|---|---|---|---|
| 文件总数 | 809 | 809 | 【确证】 |
| js.bin | 57 | 57 | 【确证】 |
| manifest md5 | 7105ff4ad7af41ba96389efd886b22cf | 同 | 【确证】 |
| app.js.bin md5 | 874c6b646cfd02eeeffdb642cabb3574 | 同 | 【确证】 |
| libbusiness .so | libbusiness_hiecho.so 309,160 B | libbusiness_hiecho_1476917132.so 443,352 B | 【确证】 |
| libjsapi .so | libjsapi_hiecho.so 104,392 B | libjsapi_hiecho_1476917132.so 222,880 B | 【确证】 |
| data/ | — | 空（0 文件） | 【确证】 |

- 【推断】设备安装期对 .so 的改名/放大/段重排（同 C-044–C-050、L5-19 §11.2 模式）是平台安装行为，不是应用包内容差异；本例因 manifest 与全部 js/资源哈希一致，可直接确认「代码 = 预设 2.8.10」。

## 12. 安全与脱敏

- 【确证】libjsapi_hiecho.so 可读字符串含一个 **32 字符混合字母数字硬编码凭据串**，紧邻 `8001712908385557`、`dictpen-virtual-human`、`keyId`/`secretKey`/`appId`/`testUrl`（全局对象符号）→ 【推断】App 级 key/secret 对；本卡与证据包已置 `[REDACTED]`，不导出（L5-20#15、#17）【确证】。
- 【确证】libbusiness_hiecho.so 字符串含 `dictpen_keyid` 字段名与一个 `@`/`#` 形态的 key 值串（已置 `[REDACTED]`）；邻近 `/teacherp/chat/ask/sse`、`[DONE]`、`dictpen_show_text` 等 → 【推断】用于 SSE 请求鉴权（L5-20#16）。
- 【确证】manifest 无 signature/sign/premissions 字段；cert=size+md5 清单不防连同 manifest 重写；不在 cert 的只有 manifest.json 与 app_icon.png（L5-20#4）。
- 【确证】.so SQL 字符串计数 0 → 【推断】本包数据主要走 HTTP/SSE + 本地文件（录音 wav、tts_audio.mp3/ttsAudios/），不用 SQLite（L5-20#13）。
- 【确证】本卡与证据包脱敏状态：无完整 SN、无完整密钥/凭据值、无本机绝对路径、无盘符路径、无内网 IP、无构建路径源码（仅去除构建路径行，RPATH 值不入库）；脚本用 `__dirname`（L5-20#32）。
- 【确证】设备探针只读（ls/find/grep/md5sum/ps/du），未写入设备；未导出任何用户数据（data/ 为空）。

## 13. 与单一事实源的关系（Proposal 仅写在卡内，未改任何源文件）

- 【确证】`numbers.json` 中与本桶 appid 相关键为 0（无 `app_8001712908385557_*` 键）；既有通用键 `apps_total=38`、`app_buckets_L5=39` 与本卡口径不冲突（38 已安装目录 vs 39 预设 .amr）。
- Proposal: numbers 新增 `app_8001712908385557_files`=809、`app_8001712908385557_cert_entries`=807、`app_8001712908385557_cert_matched`=807、`app_8001712908385557_amr_bytes`=177054107、`app_8001712908385557_amr_sha256`=a1c1df1f61c09a272d810b0632e727cde8458a895159bd4251c7dffb0b40d346（口径 §0–§1，L5-20#4/#22/#9）。
- Proposal: numbers 新增 `app_8001712908385557_js_bin`=57、`app_8001712908385557_js_atoms`=13678、`app_8001712908385557_wide_atoms`=220、`app_8001712908385557_wide_unique`=121、`app_8001712908385557_require_edges`=242、`app_8001712908385557_pages`=14、`app_8001712908385557_roots`=19（口径 §2–§4，L5-20#1/#2/#5/#9）。
- Proposal: numbers 新增 `app_8001712908385557_images`=743、`app_8001712908385557_images_png`=724、`app_8001712908385557_images_gif`=19、`app_8001712908385557_assets`=5、`app_8001712908385557_libs_so`=2、`app_8001712908385557_vue_files`=150、`app_8001712908385557_scope_ids`=136、`app_8001712908385557_themes`=22、`app_8001712908385557_themes_app_js`=14、`app_8001712908385557_pages_atoms`=5268（口径 §8–§9，L5-20#1/#7/#9/#10）。
- Proposal: numbers 新增 `app_8001712908385557_jsapi_classes`=2（JSHiEchoProxy、JSHttpProxy）、`app_8001712908385557_jsapi_methods`=5（requestData/createMessageId/baseUrl/httpBridge/httpBridge 重载）、`app_8001712908385557_jsapi_exported_func`=175、`app_8001712908385557_business_exported_func`=510、`app_8001712908385557_so_business_bytes`=309160、`app_8001712908385557_so_jsapi_bytes`=104392、`app_8001712908385557_endpoints`=2（native 路径 /teacherp/chat/ask/sse、/zhiyun/tts）+ JS API 形态路径 atom 19（另非 API 5）（口径 §5–§7，L5-20#3/#11/#13/#14/#16/#17）。
- Proposal: numbers 新增设备口径 `app_8001712908385557_installed_version`=2.8.10、`app_8001712908385557_installed_cert_entries`=807、`app_8001712908385557_installed_files`=809、`app_8001712908385557_installed_business_so_bytes`=443352、`app_8001712908385557_installed_jsapi_so_bytes`=222880（口径 §11，L5-20#18）。
- Proposal: 术语/别名 —— manifest appName「Hi Echo」，coverage title「HiEcho」，模块/类/库名 hiEcho / JSHiEchoProxy / JSHttpProxy / lib*_hiecho.so，C++ 命名空间 YHIECHO；建议 glossary 记（HiEcho = Hi Echo = hiEcho = YHIECHO，appid 8001712908385557）。
- Proposal: conflicts 观察 —— 设备已安装 `.so` 改名放大（libbusiness 309,160→443,352 B；libjsapi 104,392→222,880 B，后缀 `_1476917132`），与预设 manifest cert 条目名/大小不一致，而同包 manifest 与全部 js/资源 md5 与预设一致；与 C-044–C-050 同型，建议合并登记一条作用域/数值观察（本桶未改 conflicts.md）。
- 【确证】未发现与 L4-06 `amr_scan.json`（本 app 预设 .amr 809 成员 / 807 cert / 0 失配）相矛盾的数值；本卡未修改 numbers.json / coverage.json / glossary.md / conflicts.md / SPEC.md。

## 14. 证据索引（Tier 1，公开脱敏；完整 sha256 见 manifest.json；别名 ↔ E 编号）

| 别名 | E 编号 | 文件 | 用途 |
|---|---|---|---|
| L5-20#1 | E-4d3c314ec5d8 | atom_tables.json | 57 个 js.bin 的 QuickJS atom 表（13,678 atom；宽 220/去重 121） |
| L5-20#2 | E-56feac144aec | depgraph.json | 依赖图 57 节点 / 242 边 + 度数/根 |
| L5-20#3 | E-0dc0721410bd | elf_report.json | 两个 .so 的 ELF/section/NEEDED/dynsym 全量（readelf 2.42 + c++filt） |
| L5-20#4 | E-ac8fdea27907 | app_audit.txt | manifest/cert/清单对账（807/807 一致） |
| L5-20#5 | E-4cbe04ba1db3 | pages.json | pages 表 14 项与入口映射 |
| L5-20#6 | E-434f63ba4f49 | ui_strings.json | 220 条宽 atom（去重 121）按模块 |
| L5-20#7 | E-9222016c56f8 | img_audit.json | images 743 + assets 引用对账（706 引用命中、37 未引用、0 缺失） |
| L5-20#8 | E-6ae422725617 | kw_matrix.txt | 93 关键词→模块矩阵 |
| L5-20#9 | E-496fdde050c5 | stats.json | 汇总计数与哈希 + module_summary |
| L5-20#10 | E-b4e380417c18 | stats_extra.json | 派生计数：页面入口 atom、assets 引用（5）、hiEcho 桥 atom 分布 |
| L5-20#11 | E-0552b987194e | jsapi_methods.json | JSHiEchoProxy / JSHttpProxy 方法分类与 plain 导出 |
| L5-20#12 | E-3bbdea39d52b | business_classes.json | libbusiness 导出符号按类汇总与方法名（YHIECHO 28 / YDALBASEAPI 16） |
| L5-20#13 | E-5555726dee81 | so_strings_filtered.txt | 两个 .so 的 URL/SQL/路径/文件名/模块桥提示（已去构建路径） |
| L5-20#14 | E-435a55d2cf53 | so_strings_probe.json | 两个 .so 的 URL、路径与协议关键词 |
| L5-20#15 | E-e6c9bd1cfda5 | so_path_context.json | 端点/URL 邻近 ±700B 字符串上下文（凭据已掩码） |
| L5-20#16 | E-d3842428de9f | so_strings_all_libbusiness_hiecho.txt | libbusiness 可读字符串（已掩码/去构建路径） |
| L5-20#17 | E-bbb62a96a2c7 | so_strings_all_libjsapi_hiecho.txt | libjsapi 可读字符串（已掩码） |
| L5-20#18 | E-8c0711a1d3e7 | device_probe.txt | 设备只读探针（安装树/计数/so 大小/md5/maps） |
| L5-20#19 | E-bb4c5145ba4a | README.md | 方法、复现命令、关键结论、脱敏与限制 |
| L5-20#20 | E-0817a552a473 | analyze_app.py | 静态解剖脚本 |
| L5-20#21 | E-e9f560ddbbe0 | srv_zip_inspect.py | 服务器只读 ZIP 结构/manifest 检查脚本 |
| L5-20#22 | E-475fbddd33f8 | srv_zip_inspect.out | ZIP 结构/manifest 检查输出 |
| L5-20#23 | E-bc4b012ea5ce | srv_unpack.py | 服务器临时目录解包脚本 |
| L5-20#24 | E-8005b407a639 | srv_elf_analyze.py | 服务器端 ELF/dynsym/JS API/字符串采集脚本 |
| L5-20#25 | E-4c8728597e64 | decode_elf_payload.js | 解码 ELF 载荷为 elf_report/jsapi_methods/business_classes/so_strings_filtered |
| L5-20#26 | E-ff2f3657e507 | srv_so_strings_probe.py | 服务器端 .so URL/路径/协议字符串采集脚本 |
| L5-20#27 | E-473630410b24 | srv_so_ctx_probe.py | 服务器端端点/URL 邻近字符串采集脚本 |
| L5-20#28 | E-27a5712a9bf2 | srv_so_allstrings.py | 服务器端可读字符串采集脚本 |
| L5-20#29 | E-a8b1ff8d223a | decode_str_payload.js | 解码 so_strings_probe.json / so_path_context.json |
| L5-20#30 | E-a1b6af7100f7 | decode_all.js | 解码 so_strings_all_*.txt |
| L5-20#31 | E-8828a106f1aa | post_stats.js | 派生计数脚本 → stats_extra.json |
| L5-20#32 | E-4b339451f068 | redact_evidence.js | 证据脱敏脚本 |
| L5-20#33 | E-c38279304720 | device_probe.sh | 设备只读探针脚本 |
| L5-20#34 | E-10c576ab3d59 | make_manifest.js | 生成 manifest（E 编号 = sha256[:12]） |
