# L5-30 跟读 · 证据包（Tier 1 公开脱敏）

> 桶：L5-30 ｜ rubric A ｜ appid 8080212693101341 ｜ 预设版 2.8.10 ｜ 设备已安装 2.8.10（槽位 `a/`）｜ snapshot SNAP-2026-12-15。
> 所有路径为仓库相对路径或设备运行态路径；E 编号 = sha256[:12]，见 `manifest.json`。

## 1. 原料

- 预设 .amr：`rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080212693101341.amr`，4,588,351 B，sha256 `4152f9b0200bbe39eeef83ab64041157f966551d23a2cace496cfc66a6cbe96f`（与 `inventory.json` 一致）。
- 解包：394 文件 = 20 `*.js.bin` + 373 `images/*` + `manifest.json`；解包于仓库外临时目录，原始 .amr 与解包树**未复制进 evidence/**。
- 设备只读探针：`/userdisk/secondary/miniapp/data/mini_app/pkg/8080212693101341/a/`（注意本机安装槽为 `a/` 而非 `b/`；`data/` 为空），394 文件、373 图片、0 个 `.so`；`manifest.json` md5 `c90c95deac773cf2c0ac164af1470999`、`app.js.bin` md5 `d61dd4d5333172f7a8d87523ecfad604`、`index-028280ad.js.bin` md5 `b7fecaf76c4dd090bc872de7ffeed980`、`index_h.js.bin` md5 `86a48c6b0362f6a0dfa019dffc8282ae`、`vIndex-467baea1.js.bin` md5 `1d618bea3ab439b2a2c0b7c2bd532c94`，均与预设解包一致（`device_probe2.txt`）。
- 设备 pkg 父目录共 38 个 app 目录（含本 app），与 `numbers.json` 的 `apps_total=38` 一致；`/usr/bin/miniapp` 运行中（pid 260，maps 929 行），maps 中命中本 appid 的行数 = 0 → 探针时该 app 未装载（`device_probe.txt`）。

## 2. 脚本与复现

| 脚本 | 作用 | 复现 |
|---|---|---|
| `unpack_amr.py` | 把预设 .amr 解到仓库外 scratch 目录并打印 sha256/大小/成员数（Tier 0 不入库） | `python3 unpack_amr.py <preset.amr> <scratch_dir>` |
| `analyze_app.py` | manifest/cert 对账、20 个 js.bin 的 QuickJS atom 表、require 依赖图、pages、宽字符 UI 串、资源审计、关键词矩阵、hooks、URL/路径候选、stats | `python3 analyze_app.py <unpacked_dir> evidence/L5-30` |
| `extract_api.py` | 按模块抽取 `$service_proxy`/get*Manager/CAPT/storage/navTo/log 令牌，生成 `jsapi_usage.json`；从 systemInfoManager 抽取 88 个 16 位 appid 常量与相邻 name 候选，生成 `cross_app_ids.json` | `python3 extract_api.py evidence/L5-30` |
| `device_probe.sh` / `device_probe2.sh` | 笔上只读探针（pkg 目录、槽位、文件计数、md5、ps/maps），经 stdin 交给 `sh -s` | `ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < device_probe.sh` |
| `make_manifest.py` | 生成 `manifest.json`（E 编号 = sha256[:12]，路径相对 `__dirname`） | `python3 make_manifest.py` |

脱敏说明：atom 表内的混合/十六进制长串按模式掩码；共享组件构建路径前缀已归一为 `<src>/`；不含本机绝对路径、完整 SN、密钥或完整内网 IP。

## 3. 关键结论（详见 docs/L5-30-跟读.md）

- 【确证】394 文件 / 5,512,196 B：20 个 `*.js.bin`（1,121,493 B）+ 373 张图片（4,340,076 B）+ `manifest.json`（50,627 B）。cert 393 条（20 bin + 367 png + 5 jpg + 1 gif），size+md5 **393/393 一致**；唯一不在 cert 的文件是 `manifest.json`；**0 个 .so、无 libs/**。
- 【确证】8 个页面路由（`app.js.bin`）：`pages/index/index.js`、`pages/index/hIndex.vue`、`pages/index/simulator.vue`、`pages/page/QuitConfirmDialog.vue`、`pages/page/y03/QuitConfirmDialog.vue`、`pages/page/SentenceFinishedDialog.vue`、`pages/page/y03/SentenceFinishedDialog.vue`、`pages/apollo/FollowFinishedDialog.vue`；8/8 入口模块存在。
- 【确证】依赖图：20 节点 / 49 条 require 边 / 0 悬空；9 个入度 0（8 个页面入口 + `app.js.bin`）；入度最高 `CloseToolButton` 11、`Button` 8、`Dialog`/`globalManager`/`soundPlayerManager` 各 6。
- 【确证】QuickJS atom 共 8,814（20 文件，atom 表版本均为 1）；宽字符 atom 129 条、去重 77 条；编译期 `render/staticRenderFns/_scopeId/__file` 出现在 17 个模块，96 个 `data-v-*` scope id，103 个唯一 `.vue` 源标记（共享 ui 36、src/components 38、src/pages 22、pages 7）。
- 【确证】JS 包内 **无** `http(s)://` URL、无 `fetch/XMLHttpRequest/WebSocket/EventSource`；仅出现设备路径 7 条（如 `/oem/YoudaoDictPen/output/localsound/*.mp3`、`/userdisk/record/`）。网络与录音/评测能力经系统 jsapi 代理（`$service_proxy` 的 pm/brightness/buttonEvent/logmanager/systemInfo/soundPlayer/recordManager/lookup/mediaplayer_service_proxy 与 `get*Manager`）在包外发生。
- 【确证】主页面模块（`index-028280ad.js.bin`，365,457 B）与主题变体 `vIndex-467baea1.js.bin`、横屏变体 `index_h.js.bin` 均含 CAPT 14 个令牌（`startCapt/stopCapt/requestCaptWord/requestCaptSentence/requestCaptEvaluate/getCaptServiceState/setThresholdScore/setAccent/onRecordFileSaved/onCaptResultChanged/onAsrFollowResultChanged/followResultChanged/serviceStateChanged/updatePronCorrectionResult`）；`vIndex`/`ScoreAndLabel` 内含中文日志 `注意：词典笔无 updatePronCorrectionResult 接口提供`。
- 【确证】`systemInfoManager-0a202f7a.js.bin`（217,448 B，入度 4）实为共享服务/组件聚合块：含 9 类 manager getter、`mediaplayer_service_proxy`、学习中心/词典 lookup/记录/CAPT 回调名，以及 88 个 16 位 appid 常量（`cross_app_ids.json`；ID 后随 name 原子的配对为启发式，10 个已用 manifest 清单/coverage 校验）。

## 4. 已知边界

- 未反编译 JS 字节码，也未运行该小程序；所有结论为静态（atom 共现/文件对账），运行期行为标【推断】或【未知】。
- `cross_app_ids.json` 的 name 为 atom 顺序邻接启发式，不保证每个 ID 的语义名正确；卡片只引用经 manifest/coverage 校验的条目。

---
生成：W7 · 2026-12-15
