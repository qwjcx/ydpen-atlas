# L5-34 设置 · 证据包（Tier 1 公开脱敏）

> 桶：L5-34 ｜ rubric A ｜ appid 8080272425914438 ｜ 预设版 2.8.10 ｜ 设备已安装 2.8.11（槽位 `a/`）｜ snapshot SNAP-2026-12-15。
> 所有路径为仓库相对路径或设备运行态路径；E 编号 = sha256[:12]，见 `manifest.json`。

## 1. 原料

- 预设 .amr：`rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080272425914438.amr`，7,309,909 B，sha256 `ab0e94fe8b8d682edad7b2a9d19e1496361f459c473cc96a147707c689d024a8`（与 `inventory.json`、`evidence/L4-06/amr_scan.json` 一致），ZIP 490 成员。
- 解包（仓库外 scratch）：490 文件 / 10,562,330 B = 162 `*.js.bin`（3,244,183 B；161 个在根、1 个 `services/settings.js.bin`）+ 2 `.so`（642,864 B）+ 324 张图片（6,603,987 B）+ `manifest.json`（60,560 B）+ `app_icon.png`（10,736 B）。原始 .amr 与解包树未复制进 `evidence/`。
- manifest：appName=设置、version=2.8.10、appid=8080272425914438、quickjs.version=20200705（bigNum=false）、meta.otaVersion=4.8.6、icon=app_icon.png；顶层 8 键。
- 设备只读探针（`device_probe.sh` / `device_probe2.sh` 经 stdin 交由 `sh -s`）：设备槽位 `/userdisk/secondary/miniapp/data/mini_app/pkg/8080272425914438/a/`（无 `b/`），manifest version=2.8.11，490 文件 / 162 js.bin / 2 .so / 324 图片路径；pkg 父目录 38 个 app 目录。探针时 `/usr/bin/miniapp` 运行中（pid 260；maps 958 行），maps 命中 appid 的 14 行去重为两条 .so 路径 → 两库均已装载。`data/database` 下见 `dicts.db` 12,288 B（未读取内容）。
- 已装树 490 文件 md5 与预设解包对账：486 个同路径同 md5；2 个同路径不同（`app.js.bin`、`manifest.json`）；2 个 .so 被改名（`libs/arm64-orange/lib*_settings.so` → `libs/lib*_settings_1699251389.so`）且字节数与 md5 均不同。

## 2. 脚本与复现

| 脚本 | 作用 | 复现 |
|---|---|---|
| `unpack_amr.py` | 预设 .amr 解到仓库外 scratch 并打印 sha256/大小/成员数（Tier 0 不入库） | `python3 unpack_amr.py <preset.amr> <scratch_dir>` |
| `analyze_app.py` | manifest/cert 对账、162 个 js.bin 的 atom 表、require 依赖图（含 `../` 相对引用）、79 页面、宽 UI 串、hooks、图片引用、关键词矩阵、API 候选、stats | `python3 analyze_app.py <unpacked_dir> evidence/L5-34` |
| `analyze_elf.py` | 两 .so 的 ELF/dynsym/DT_NEEDED/JSAPI 表、导入导出 TSV、rodata URL；可选已装 libjsapi 对照 | `python3 analyze_elf.py <unpacked>/libs/arm64-orange evidence/L5-34 [--installed-jsapi <dump.so>]` |
| `extract_api.py` | 以 app atom 与 L4-01 `core_members.tsv`、L4-02 `methods_elf_jsapi.json`、本包 `native_jsapi.json` 求交；appid 邻接表 | `python3 extract_api.py evidence/L5-34` |
| `compare_installed.py` | 已装 md5 清单 vs 预设解包树；列出差异与改名 .so | `python3 compare_installed.py <unpacked_dir> evidence/L5-34/device_probe.txt evidence/L5-34/device_probe2.txt evidence/L5-34` |
| `device_probe.sh` / `device_probe2.sh` | 笔上只读探针（pkg/槽位/manifest/md5/ps/maps/已装 md5 清单） | `ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < device_probe.sh` |
| `make_manifest.py` | 生成 `manifest.json`（E 编号 = sha256[:12]） | `python3 make_manifest.py` |

脱敏：atom/rodata 中的凭据样长串按模式掩码；共享组件相对源路径前缀归一为 `<src>/`；构建绝对路径、运行库 RUNPATH 内容与本机路径不入产物（RUNPATH 仅记数量）；无完整 SN、无密钥/私钥、无完整内网 IP；设备探针只读、未采集用户数据内容。

## 3. 关键结论（详见 docs/L5-34-设置.md）

- 【确证】490 文件 / 10,562,330 B；cert 488 条（`{size,md5}`）合计 10,491,034 B，**488/488 全匹配**；cert 外仅 `app_icon.png` 与 `manifest.json`；cert 构成 bin 162 + so 2 + png 322 + gif 1 + jpg 1。
- 【确证】162 个 `.js.bin`（162 个 atom 表版本均为 1）：30,615 atom、宽字符 942（去重 689）、去重 atom 8,099；atom 最多的是 `app.js.bin`（93,005 B / 1,216 atom），字节最大的是 `update.js.bin`（178,174 B / 853 atom）与 `wifi.js.bin`（141,385 B / 719 atom）。
- 【确证】require 依赖图 162 节点 / **991 边** / 0 悬空 / 81 个入度 0 根；入度 Top：`background_y05` 79、`VerticalScroller` 77、`BaseToolIcon` 60、`BackToolButton-7697c0bf` 58、`CloseToolButton` 58、`BasePage` 51、`globalManager` 48、`SettingsManager` 41、`Constant` 39、`SettingPage` 39。与 L5-00 已装口径（991 边、81 根）一致。
- 【确证】`app.js.bin` 的路由表列出 **79 个页面路由**（分布在 30 个目录；含 20 个 Apollo 后缀变体；`pages/about/*` 28、`pages/dictionary/*` 9）。全包 79 个 `pages/*.js|vue` 原子与路由表完全一致。`app.js.bin` 含 `onShow/onHide/onLaunch/onDestroy` 与 `App`。
- 【确证】生命周期/渲染：`onLoad/onShow/onHide/onUnload` 各 26 模块；`pageShowing/pageHidden` 各 37 模块（含 `youdao-settings-<area>===pageShowing/pageHidden` 日志串）；`render` 120、`staticRenderFns` 117、`_scopeId/__file/data-v-` 117 模块；162 个 `data-v-*`、220 个唯一 `.vue` 标记、28 个 `theme-*` 串、22 个 Apollo 命名模块。
- 【确证】原生库 2 个（`libs/arm64-orange/`）：`libjsapi_settings.so` 415,640 B / dynsym 1076（864 defined、212 undef）/ 1 个 JS 类 `JSSettingsProxy` 44 方法；`libbusiness_settings.so` 227,224 B / dynsym 560（437 defined、123 undef）/ 0 个 JS 类（主类 `YDICTMANAGER` 51、`YDALBASEAPI` 17、`YDALAPI` 17）。jsapi 的 DT_NEEDED 含 `libbusiness_settings.so`，business 的 DT_NEEDED 含 `libcpr.so/libcurl/libssl/libcrypto` 等 66 项。已装 libjsapi 703,752 B 与预设 sha256 不同，但符号名集合与 44 方法 JSAPI **完全一致**（`elf_audit.json`）。
- 【确证】JSAPI：27 个类（16 core + 10 secondary + JSSettingsProxy）中 22 个有方法名原子命中，共 186 个方法名（160 个非通用短名）；其中 `JSSettingsProxy` 27/44、`JSOtaProxy` 12/25、`JSUploadAppLogProxy` 9/13、`JSystemInfoProxy` 17/29、`JSBlueToothProxy` 11/39、`JSWifiProxy` 12/21、`JSBrightnessProxy` 2/14（getBrightness/setBrightness）、`JSVolumenessProxy` 4/9、`JSTelProxy` 13/60、`JSUserCenterCommonProxy` 20/23。词法求交，非反编译。
- 【确证】ADB 开关调用点：`legalMixin-3ea8c288.js.bin` 同时含 `tryOpenAdbClicked`、`enabled`、`keepClickTimes`、`getAdbEnable`、`openAdbInterfaceCalled`、`setAdbEnable`、`setOtgMode`，以及日志串 `tryOpenAdbClicked --> isOK:` 与 4 条 toast 中文串；被 `legal.js` / `legalApollo.js`（路由 `pages/about/legal.vue`、`legalApollo.vue`，Apollo 标题「法律监管」）引用。L4-01 表证 `getAdbEnable/setAdbEnable` 属 `JSystemInfoProxy`，`setOtgMode` 属 `JSTelProxy`；两 `.so` 未实现这两个方法，调用在宿主 core。
- 【确证】原生库 rodata 端点 3 条：`https://ai-bookcenter.youdao.com/`（prod 推断）、`https://ai-bookcenter-edit-test.corp.youdao.com/`（test）、`https://hardware-listen.youdao.com/apollo/sync/time`；另 2 条 w3.org 为 SSML 命名空间，非端点。JS atom 无服务 URL，仅 2 条文档类链接（Vue 告警 `https://bit.ly/2ZqJzkp`、`userAgreementApollo.js.bin` 的友盟隐私政策链接）；`debugmodeMixin` 含 91 个测试 URL 环境开关（含 `USE_TEST_URL_SETTINGS`、`USE_AI_BOOKCENTER_TEST_URL` 等）。
- 【确证】跨应用：`$service_proxy` 出现在 15 模块；`$falcon` 112 模块；`falcon://` 路由 8 条（7 个目标 appid）：`8001650599023931/mediaPlayerService`、`8001657592345846/appStore`、`8001670662488112/learningCenter`、`8001671616562847/parentcontrol-service`、`8001691980061853/alarm-service`、`8001736586947101/index`、`8080282263329158/unloggedPage` 与 `/userCenter`。包内共 89 个 16 位 appid 字面量；8 个给出有依据的名称（6 个有清单/coverage 佐证，2 个仅路由后缀推断；其余 81 个不作名字断言，`cross_app_ids.json`）。
- 【确证】图片：324 张被路由/组件引用域图片（images/ 269 = png 267 + gif 1 + jpg 1；assets/images/ 55 png），6,603,987 B；直接完整路径引用 279、缺失 0；`/assets/images/td_images/` 前缀拼接候选 38；剩余 7 张 basename 未命中（`img_audit.json`）。

## 4. 已知边界

- 未反编译 JS 字节码、未运行该小程序 UI：页面切换时序、钩子触发顺序、桥调用实参与返回值、ADB 开关的点击阈值/状态机均未实测，深度止于 II。
- 已装 `libjsapi_settings.so` 仅做符号级对照；已装 `libbusiness_settings_1699251389.so` 无本地 dump，符号表未核对（仅知 321,712 B、md5 与预设不同）。
- `cross_app_ids.json` 的邻接名是启发式，未列入 validated 的 81 个 appid 名字未知。
- 图片 7 张 basename 未命中不等于运行期未使用（可能由主题/运行时拼接）。
- 已装 `data/database/dicts.db` 仅记录存在与大小，未读取用户数据。

---
生成：W8 · 2026-12-15
