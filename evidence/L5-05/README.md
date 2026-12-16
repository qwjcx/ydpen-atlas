# L5-05 应用商店 · 证据包（Tier 1 / 公开脱敏）

- bucket: L5-05　layer: L5　rubric: A　snapshot: SNAP-2026-12-15
- appid: `8001657592345846`　appName: `应用商店`　预设包 version: `2.8.10`　已安装 version（只读探针）: `2.23.1`
- 原始物（Tier 0，不复制进公开仓库）: `rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001657592345846.amr`，1,548,882 B，sha256 `dbf2356f3c6181bda997305b56bc31797a07f8fda1e5ef2ad2a67389df28ec8e`。
- 本目录内全部文件为 **Tier 1 公开脱敏**：脚本 + 摘录 + 输出，均以相对路径/参数化路径描述输入。

## 1. 方法（静态，不执行字节码）

1. `app_audit.py`：解 .amr（ZIP）读 manifest/cert，逐条重算 size+md5（133/133），统计成员/扩展名/顶层目录。
2. `atom_table.py`：递归解析 37 个 `*.js.bin` 的 QuickJS atom 表（version/atom_count/逐条 varint 头），得 8,659 atom（宽字符 129，分布于 16 个模块）。
3. `depgraph.py`：atom 中以 `./` 开头、`*.js` 结尾且去 `./` 加 `.bin` 命中同包文件的串为边 → 37 节点 / 127 边 / 8 根。
4. `elf_dump.py` + 脱敏：纯标准库 ELF64 解析两个 `.so`（sha256/section/DT_NEEDED/dynsym 全表/JS*Proxy 类/导入）；输出前把 RPATH 中的构建机路径替换为 `<build-path-redacted>`。
5. `strings_scan.py`：ASCII/UTF-16LE 可打印串按关键词过滤；剔除 `_Z*`、构建路径与超长行。
6. `xref_endpoints.py`（服务器端只读，capstone 5.0.7）：在 `libbusiness_appstore.so` 的 `.text` 中线性反汇编，解析 ADRP+ADD 对端点字符串的引用并映射到最近 `.dynsym` 函数 → 14 串 / 32 处引用。
7. `summary_tables.py`：模块表 / 钩子矩阵 / JSAPI 桥 atom 矩阵 / 宽 atom / 图片与 appid 引用统计 → `stats.json`、`tables.txt`、`ui_bridge_matrix.json`、`ui_strings.json`、`module_table.tsv`。
8. `installed_diff.py`：预设 `app.js.bin` 与笔上已安装 `app.js.bin` 的 atom 集对照 + 两版 manifest 版本/cert 对照。
9. 设备只读探针（`device_probe.txt`）：经 stdin 脚本 `sh -s` 在笔上 `ls/find/wc/grep/base64`；未写设备、未启停进程、未打开小程序。
10. `redact_scan.py`：对卡片与本目录文本做禁词/模式扫描。

## 2. 复现命令（Python 3.12+；cwd 任意；`<PKG>` 为已解包的 .amr 目录，`<AMR>` 为原包）

```powershell
$py='<python>'; $ev='evidence/L5-05'; $pkg='<PKG>'
& $py $ev\app_audit.py '<AMR>' $ev\app_audit.txt
& $py $ev\atom_table.py $pkg $ev\atom_tables.json
& $py $ev\depgraph.py $ev\atom_tables.json $ev\depgraph.json
& $py $ev\elf_dump.py $pkg\libs\arm64-orange\libjsapi_appstoreIndependent.so $pkg\libs\arm64-orange\libbusiness_appstore.so --json $ev\elf_report.json
& $py $ev\strings_scan.py $pkg\libs\arm64-orange\libjsapi_appstoreIndependent.so $pkg\libs\arm64-orange\libbusiness_appstore.so > $ev\so_strings_filtered.txt
& $py $ev\summary_tables.py $ev\atom_tables.json $pkg $ev\elf_report.json $ev\stats.json $ev\tables.txt
# 服务器端（capstone 可用时）：python3 xref_endpoints.py <AMR>
```

注：`elf_dump.py` 原样复用 L5-24 证据包脚本（仅输出后对 RPATH 做脱敏替换）；粘接路径按本包实际目录传入。

## 3. 关键结论（引 E 编号见 manifest.json）

- 包：ZIP 135 成员 = 37 `*.js.bin` + 95 png（89 `images/*.png` + 5 主题图标 `assets/images/app_icon/theme-*/app_icon.png` + 根 `app_icon.png`）+ 2 so + manifest.json；deflate/Unix(ZIP create_system=3)、无 zip64、无重名、无 `..`/绝对路径、CRC 全通过。
- manifest：8 键（appName/version/appid/icon/quickjs/meta/props/cert）；appName=应用商店、version=2.8.10、quickjs 20200705/bigNum=false、meta.otaVersion=4.8.6；props.supportUnInstall=false；addDesktop 18 键仅 exam/pear/hermes/hermes_plus 为 true；Icons 6 条。
- cert：133 条 `{size,md5}`，size 合计 2,533,844；逐条复算 133/133 一致；未入 cert 的成员只有 `manifest.json` 与 `app_icon.png`。
- 模块：37 个 `.js.bin`（36 根 + 1 `services/appStore.js.bin`），8,659 atom（宽 129，16 模块）；require 图 37 节点 / 127 边 / 8 根；入度 Top：moduleManager(17)、parentrcontrolManager(16)、DialogY03(10)。
- 页面：app.js.bin pages 数组 7 项（index/index.js、appManager.js、appUninstall.js、appDetailPage.js、apolloAppDetailPage.vue、apolloIndex.vue、apolloAppManage.js）；`index.js.bin` 是页面壳，按主题选 `apolloIndex` / `index-cdeb7d1c` / `y03Index-2a5534d0` 三实现。
- 生命周期：app 级 8 钩子（beforeVueInstantiate/onLoad/onUnload/onChangeLocale/onLaunch/onShow/onHide/onDestroy）；页面级 onLoad/onNewOptions/onShow/onHide/onUnload 见于 6 模块（含 index、appManager、appUninstall、appDetailPage、apolloAppManage、app）；pageShowing/pageHidden 各 8 模块；Vue render+staticRenderFns 26 模块；_scopeId 53 个 / 27 模块。
- native：`libjsapi_appstoreIndependent.so`（202,648 B）导出 1 个 JS 类 `JSAppStoreIndependentProxy`、37 个成员名（27 个 JQFunctionCallbackInfo 可调方法 + 10 个信号/GC/init 回调）；模块名 `appStoreIndependent`，导出 `custom_init_jsapis`；导入 14 个 `JS_*` API。
- native 业务：`libbusiness_appstore.so`（239,512 B）导出 39 个 `YDALAPI::YAppStoreModule` 方法（含 installApp/uninstallApp/downloadApp/setAppUpdate/onReportAppInstallFinished/hasAppsUpdatting 等）与 `YAppStoreControl` 的下载授权/申请 HTTP 方法；两个库 DT_NEEDED 均含 `libydhal_ota.so`。
- 端点：`dictpen-appstore.youdao.com`（prod 基址 + `/front/control_page_s`）、`dictpen-appstore.inner.youdao.com`（inner）、`hardware-app.youdao.com`（prod + `/front/install/add_install_s` + `/hardware/report/appInstall/callback`）、`hardware-app-test2.youdao.com`（http/test2）；另见 `hardware/control/newApply`、`hardware/control/getAppDownloadApplyRecord`、`pullSceneListRequest`；函数级 xref 见 `endpoints.json`。
- 桥调用点：`services/appStore.js.bin` 注册 `$falcon.Service` appStore，收敛 `getOpenFromUpdatePage/setOpenFromUpdatePage/getAppStatus/getSystemAppList/deleteUpdatingApp/addUpdatingApp/setAppUpdateIsReady/hasAppsUpdatting/setAppUpdate/getIsAppUpdate/reportAppList/onResetApp`、`packageToken`、`appStoreResetFinished`；`moduleManager-7ade7fb9.js.bin` 经 `$service_proxy` 连 `falcon://8001671616562847/parentcontrol-service`；页面层用 `getAppStoreManager()` 调 `getAppStatus/addUpdatingApp/setAppUpdate/getAppStorePushUpdateInfo/...`，监听 `EVT_DOWNLOAD_*`、`EVT_INSTALL_*`、`DL_*` 事件名（atom 级）。
- 跨应用导航：`falcon://Settings/wifi`、`falcon://UserCenter/index`、`falcon://AppStore/appUninstall`，以及 `falcon://<appid>/index` 拉起已安装应用（atom 级）；appid 常量 atom 88 个（moduleManager 1 + parentrcontrolManager 87）。
- 已安装对照（笔上只读）：`/userdisk/secondary/miniapp/data/mini_app/pkg/8001657592345846`；`b/` 139 文件（41 bin/95 png/2 so/1 json），manifest version 2.23.1、cert 143；libs 摊平改名 `libbusiness_appstore_1231442050.so`（323,320 B）与 `libjsapi_appstoreIndependent_1231442050.so`（298,728 B）；data/ 0 文件；另有 `/userdisk/jsapi_dump/8001657592345846__libjsapi_appstoreIndependent_1231442050.so`（298,728 B, md5 0002f5c8…）。

## 4. 脱敏与限制

- 全部文本已剔除构建机绝对路径形态与 `_Z` 符号噪声；`elf_report.json` 中 RPATH 替换为 `<build-path-redacted>`。
- 8,659 个 atom 中未发现硬编码凭据形态；`token` 类 atom 均为事件/观察者令牌名（packageToken、pmToken、operationChangedToken、onOperationChangedByAppIdToken 等）。
- 不含完整设备 SN、私钥、固件镜像或完整 .so/.amr 副本。
- 深度 II：未打开小程序、未取运行日志/抓包；页面生效、生命周期时序与桥调用参数为静态 atom 共现推断。
