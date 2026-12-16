# L4-05 页面栈与路由 · 证据包（evidence/L4-05）

- **对象**：`libfalcon.so`（设备路径 `/usr/lib/libfalcon.so`；本地只读副本 `libs/libfalcon.so`，sha256 `96f5b1f9…c7b7e5`，10,559,696 B，锚定见 `evidence/L3-01/elf_meta.json`）。
- **辅助对象**：`/etc/miniapp/resources/framework/*.js.bin` 三个 QuickJS 字节码文件（只留派生 ASCII 串与哈希，二进制本体不随证据包分发）。
- **Tier 1（公开脱敏）**：本目录全部是派生文本/JSON/脚本，不含二进制、不含设备 SN、密钥、本机绝对路径。
- **快照**：SNAP-2026-12-15。

## 一、复现（cwd = 同时含 `libs/`、`ydpen-atlas/`、`sub_falcon/_vendor/` 的工作目录）

```powershell
python ydpen-atlas\evidence\L4-05\extract_framework_strings.py <framework_bin_dir> ydpen-atlas\evidence\L4-05
python ydpen-atlas\evidence\L4-05\count_classes.py ydpen-atlas\evidence\L3-01\dynsym_named.tsv ydpen-atlas\evidence\L4-05\class_counts.json
python ydpen-atlas\evidence\L4-05\scan_uri_refs.py libs\libfalcon.so ydpen-atlas\evidence\L4-05\uri_refs.txt 0x883c70=falcon:// 0x883cd0=arg0_must_be_appid_serviceName 0x883d30=arg0_must_be_appid_pageName 0x85d930=launchMode 0x85d980=launchMultiPage 0x85d998=MultiPage_eldest 0x85e478=backpressed 0x85de30=eval_loadPage_fail 0x85dd78=eval_launchApp_fail 0x85e5b0=navToApp 0x85e5c0=navToPage 0x85e5d0=closePageById 0x85e5e0=closePageByName
python ydpen-atlas\evidence\L4-05\dis_routing.py libs\libfalcon.so ydpen-atlas\evidence\L4-05\dis_routing.txt
python ydpen-atlas\evidence\L4-05\dis_navigator.py libs\libfalcon.so ydpen-atlas\evidence\L4-05\navigator_wrappers.txt
python ydpen-atlas\evidence\L4-05\dump_callgraph.py libs\libfalcon.so ydpen-atlas\evidence\L4-05\callgraph_spec.json ydpen-atlas\evidence\L4-05\callgraph_routing.txt
python ydpen-atlas\evidence\L4-05\find_callers.py libs\libfalcon.so ydpen-atlas\evidence\L4-05\callers_spec.json ydpen-atlas\evidence\L4-05\callers_routing.txt
python ydpen-atlas\evidence\L4-05\build_manifest.py
```

- `<framework_bin_dir>`：快照镜像根下的 `etc/miniapp/resources/framework/`（三个 `.js.bin` 可从 `rootfs_x` 取回，sha256 见 `framework_bins.json`）。
- 工具：本地 Python 3.14.6 + capstone 5.0.7（`sub_falcon/_vendor`）。脚本只依赖标准库 + capstone（仅反汇编脚本需要）。
- `L3-01/dynsym_named.tsv` 是 `.dynsym` 全量导出（19,828 行），本包不复制它。

## 二、产物清单

| 文件 | 说明 |
|---|---|
| `extract_framework_strings.py` → `*.strings.txt` / `framework_bins.json` | 三个 js.bin 的可打印 ASCII 串（长度≥3）与哈希/字节数 |
| `count_classes.py` → `class_counts.json` | 路由相关类的已定义 .dynsym 符号计数（复刻 L3-01 的 itanium_comps 分组规则） |
| `scan_uri_refs.py` → `uri_refs.txt` | ADRP 扫 .text，定位引用 `falcon://`、两类 arg0 报错串、`launchMode`/`launchMultiPage`/`MultiPage…`、`backpressed`、`__NAVIGATOR` 名字等 rodata 的函数 |
| `dis_routing.py` → `dis_routing.txt` | 关键函数反汇编摘录（隐藏 URI 处理器、navToApp/navToPage thunk、JSNavigator::init、wrap_navToApp/wrap_navToPage、launchPage 的 index/launchMode 判定、栈访问器、popPage、handleBackPress） |
| `dis_navigator.py` → `navigator_wrappers.txt` | JSNavigator::init 与 5 个 `__NAVIGATOR` wrapper 的 BL 目标/字符串摘要 |
| `dump_callgraph.py` + `callgraph_spec.json` → `callgraph_routing.txt` | 45 个路由/生命周期函数的 BL 目标（.dynsym + .rela.plt 解析）与字符串引用 |
| `find_callers.py` + `callers_spec.json` → `callers_routing.txt` | 反向边：哪些函数 BL 到 launchPage/createApp/createPage/popPage/closePage 等（经 PLT 名字匹配） |
| `list_routing_symbols.py` → `routing_class_symbols.tsv` | 8 个路由核心类的直接成员函数全表（178 行：class/addr/size/method/mangled） |
| `demangle_sigs.py` → `demangled_signatures.txt` | 22 个路由相关符号的 Itanium 反修饰签名（std::string/ map 简写） |
| `summary.json` | 机器可读的关键结论/地址/计数汇总 |
| `build_manifest.py` / `manifest.json` | 哈希清单与 E 编号（E-<sha256[:12]>） |

## 三、关键摘录

1. **应用启动链**：`FalconStack::startApp` @0x2e1b40（`mov w5,#1; b startAppInternal`）→ `FalconStack::startAppInternal` @0x2e0a20 → BL `FalconApp::start` @0x326550 → BL `FalconJSBridge::createApp` @0x32c280 → `JQuick::bind` + `Handler::run` → `onCreateApp` @0x32d410（字符串 `$falcon`/`app.js`/`launchApp`；`execFalconJS`）。
2. **页面创建链**：`FalconApp::launchPage` @0x327720 → `FalconPage` 构造、`WXInstance::newInstanceId/setBundleUrl/registerJSBridge` → `FalconJSBridge::createPage` @0x32c4d0 → `JQuick::bind` + `Handler::run` → `onCreatePage` @0x32f020（字符串 `$falcon`/`loadPage`；`init_page_modules`；`JS_Call`）。
3. **页面栈结构**：`FalconApp` 在 +0x128/+0x130 持有 `FalconPage*` vector（begin/end），+0x120 是当前页指针；`hasPage()` 判非空；`safeGetTopPage()` 取 `*(end-8)`；`popPage()` 要求向量至少 2 项，弹出栈顶并把当前页指针设为新栈顶；仅剩 1 页时跳到把 `[app+0xfa]=1` 的分支（退出/关闭路径）。【确证·静态】
4. **返回键**：`FalconApp::handleBackPress` @0x324930 读栈顶：栈空返回 0；有 `[app+0x118]` 标志时走 `supportBack()` 判定；否则先比较页名与 `index`——名为 `index` 直接调 `FalconPage::onBackPressed()` 返回 1，非 `index` 时 `supportBack()` 为真则 `popPage()`，否则同样 `onBackPressed()`。
5. **导航 API**：`JSNavigator::init` @0x33af20 注册 `__NAVIGATOR{navToApp,navToPage,closePageById,closePageByName,closeApp}`；wrapper 经 `Handler::run`/`Handler::postDelayed` + `JQuick::bind` 异步投递；`falcon::navToApp` @0x33a5b0 尾跳到 `JQuick::startApp`；`falcon::navToPage` @0x33a5c0 尾跳到 `FalconApp::launchPage(..., show=1)`。
6. **falcon:// URL 方案**：`ParseFalconSchema` @0x5f9a90 引用 `falcon://` 与 `?`，并调 `JQuick::exchangeAppidIfNeeded`；页面形式的隐藏处理器（0x5e4c00 区）引用 `arg0 must be falcon://{appid}/{pageName} or {pageName}` → `JS_ThrowTypeError` → `ParseFalconSchema` → `JSValue2Dictionary` → `JQuick::startApp(appId, pageName, options)`；服务形式（0x5e488c、0x5e5040 区）引用 `falcon://{appid}/{serviceName} or {serviceName}` → `ParseFalconSchema` → `ServiceStack::instance`。两个服务形式与页面形式处理器不在 .dynsym 定义符号内（static/hidden）。
7. **launchPage 的 launchMode**：`launchPage` 引用 `launchMode`、`multi-instance`、`launchMultiPage`、`MultiPage instance > %u, pop the eldest one(%s).`、`index`、`appAnimation`、`fade`，并构造含两个应用 id 串的集合：`8001661999525016`、`8080222501178405`（L5-24 的 Constant 表分别记作 ChineseBook、UserCenter）。
8. **JS 框架侧**（QuickJS 字节码派生串）：`START JS FRAMEWORK 0.0.32, Build 2021-10-28 16:11. (Vue: 2.6.12)`；`App.{onLaunch,onShow,onHide,onDestroy,onError}`、`Page.{onLoad,onNewOptions,onUnload}`；命令名 `launchApp/showApp/hideApp/destroyApp/loadPage/unloadPage/showPage/hidePage/newPageOptions`；`$falcon.navTo`、`falcon://`、`navToApp`、`navToPage`、`__NAVIGATOR`、`parseUri`（scheme/host/path/query/hash）。

## 四、限制与脱敏

- 深度 II：全部为静态解析；未在设备上运行小程序、未取 logcat/抓包；页面切换时序、回调实际触发顺序未运行期验证。
- 反汇编摘录为人工挑选的区间，非完整反编译；`<hidden/static>` 表示该引用所在地址无 .dynsym 定义符号（库无 .symtab）。
- JS 框架 `.js.bin` 是 QuickJS 字节码，只能取串/原子，未反编译逻辑；「JS 串 → 语义」处均标【推断】。
- 本目录不含任何本机绝对路径、设备 IP、SN、密钥或固件二进制。