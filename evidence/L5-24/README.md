# L5-24 拍照朗读 · 证据包（Tier 1 / 公开脱敏）

- bucket: L5-24　layer: L5　rubric: A　snapshot: SNAP-2026-12-15
- appid: `8001735023580768`　appName: `拍照朗读`　version: `2.8.10`
- 原始物（只读，未改）：`evidence/pilot/8001735023580768/`（解包目录，168 文件 4,816,832 B）；
  对应 tar：`evidence/pilot/atlas_sample/A_L5-24_app_8001735023580768.tar`。
- 本目录内全部产物为 **Tier 1 公开脱敏**：脚本 + 摘录 + 输出。原始二进制不复制进公开仓库。

## 1. 方法（静态，不执行字节码）

1. `atom_table.py`：按 QuickJS 字节码 atom 表格式（version, atom_count, 逐条 varint 头 = 字符数<<1 | is_wide）解析 39 个 `*.js.bin`，得 6,965 个 atom（其中宽字符 atom 109 个，分布于 16 个模块）。
2. `scrub_atoms.py`：对 atom 表做凭据脱敏（前 2 位 + `****`），写回 `atom_tables.json`。
3. `depgraph.py`：以 atom 中 `./<name>.js` 且命中同包文件名的出现为边 → 39 节点 / **147 条边**（`depgraph.json`）。
4. `atoms_kw.py`：精确 atom 匹配生成关键词→模块矩阵（`kw_matrix.txt`）。
5. `elf_dump.py`：纯标准库 ELF64 解析（无 readelf/pyelftools）：ELF 头、section、DT_NEEDED、dynsym 全量（`elf_report.json`）。
6. `app_audit.py` / `so_cert_check.py`：manifest 与 cert 逐条对账（size+md5）。
7. `vue_scope_imgs.py` / `img_audit.py`：`.vue` 源文件名、`_scopeId`（data-v-*）、`images/*.png` 引用与盘上文件对账。
8. `stats.py`：汇总计数与哈希（`stats.json`）。
9. `device_probe.txt`：只读 SSH 探针记录（未改设备状态）。

## 2. 复现命令（Windows / Python 3.14；cwd 任意）

```powershell
$py='<PY>'; $b='evidence/pilot/8001735023580768/b'; $d='evidence/L5-24'
& $py $d\app_audit.py $b
& $py $d\atom_table.py $b $d\atom_tables.json    # 原始 atom 表（含凭据，勿外传）
& $py $d\scrub_atoms.py $d\atom_tables.json       # 脱敏
& $py $d\depgraph.py $d\atom_tables.json $d\depgraph.json
& $py $d\elf_dump.py $b\libs\libjsapi_photograph_reading_841018504.so $b\libs\libbusiness_photograph_reading_841018504.so --json $d\elf_report.json
& $py $d\stats.py $b $d\atom_tables.json $d\depgraph.json $d\elf_report.json $d\stats.json
```

注：`atom_table.py` 先产原始表、再经 `scrub_atoms.py` 脱敏；本目录只保留脱敏后的 `atom_tables.json`。

## 3. 关键结论（引 E 编号见 manifest.json）

- 包：168 文件 = 39 `*.js.bin` + 125 `images/*.png` + 2 `libs/*.so` + `app_icon.png` + `manifest.json`；`b/data/` 为空。
- manifest：8 键（appName/version/appid/icon/quickjs/meta/props/cert）；quickjs 20200705 / bigNum=false；otaVersion 4.8.6；props.addDesktop 14 平台全 false；cert 166 条（39 bin + 125 png + 2 so），结构 `{size,md5}`。
- cert 对账：164 条（js.bin+png）磁盘 size+md5 全部一致；2 条 `.so` 指向 `libs/arm64-orange/lib*_photograph_reading.so`（112,536 / 223,144 B）盘上不存在；盘上实际为 `libs/lib*_841018504.so`（227,432 / 346,600 B），不在 cert；`app_icon.png`、`manifest.json` 不在 cert。
- 依赖图：39 模块 / 147 边；根 6 个（app、index、detail、edit、history、network）；入度最高 globalManager-842ef7f6(17)、BaseToolIcon-f93bb5f4(12)、index-fc20da5d(10)、CloseToolButton-4cd45df4(10)。
- 页面：app.js.bin 的 pages 数组 5 项：index/index.vue、detail/detail.js、edit/edit.js、history/history.js、network/network.vue；detail/history 各有全局 / y03 / y06 三套实现，由 theme 选择（theme-y03/y05/y07 → y03；theme-y06 → y06）。
- 生命周期：app 级 8 钩子（beforeVueInstantiate/onNewOptions/onShow/onHide/onLoad/onUnload/onLaunch/onDestroy）；页面级 pageShowing/pageHidden；Vue 钩子 created/mounted/beforeDestroy。
- native：`libjsapi_photograph_reading_841018504.so` 导出 JS 类 2 个、方法 9 个：`JSYPhotographReadingProxy`(baseUrl, requestData, initObserver, OnRequestDataResult, OnGCCollect) 与 `JSTTSCreaterProxy`(requestTts, initObserver, onRequestTtsResult, OnGCCollect)；模块初始化导出 `photograph_reading_module_init_jsapis`、`photographReadingTtsCreater_module_init_jsapis`、`custom_init_jsapis`。
- `libbusiness_photograph_reading_841018504.so` 无 JS 类（0），实现 YDALAPI::YPHOTOGRAPHREADING::YPhotographReading 与 YTTSCreaterModule/YYouDaoStreamTTS；字符串含 wss://hardware-wrapper-server.youdao.com/ws/tts，以及 dictpen-server(-test).youdao.com 两个 base URL。
- 资源：125 个 images/*.png 全部被引用（21 个模块），无缺失、无未引用；引用最多 LoadingDataTips-fa1049bb(33)、LoadingIcon-a977922c(28)。
- JS→native 调用点：index-e10c9db1/index 调 `PhotographReading.getPhotographReadingManager`（baseUrl、requestData、onRequestDataResult）；detailMixin 调 `photographReadingTtsCreater`→`StreamTTS.getStreamTTSManager`/`getTtsCreater`（requestTts、onRequestTtsResult）。
- 跨应用导航：$falcon.navTo('falcon://ScanTransl/index'…)、navTo('falcon://Settings/wifi'…)、$service_proxy 连接 falcon://8080252464522508/lookup 与 falcon://8001691056137658/points；index 含 falcon:// + /index + PhotographReading + feature_photo_reading。Constant 模块含 87 个 16 位 appid 常量。
- 凭据：index-e10c9db1.js.bin 与 detailMixin-9250948c.js.bin 的 atom 表中发现硬编码 appId/keyId/secretKey/appKey/appSecret 类常量共 5 个 atom（已掩码）。本包不保留原值。

## 4. 脱敏与限制

- 全部文本已剔除构建机绝对构建路径（SPEC §10 禁词形态）与本机绝对路径；凭据值仅留前 2 位 + `****`。
- 本包不含完整设备 SN（本桶材料未出现 SN）、不含私钥、不含固件镜像。
- 运行时证据仅到「设备包文件与本地一致 + miniapp 进程在跑」；设备未打开本小程序，`/proc/214/maps` 无 photograph 库映射，无页面/生命周期运行日志 → 卡片深度收在 **II**。