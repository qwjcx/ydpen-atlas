# L5-14 背诵 · 证据包（Tier 1 / 公开脱敏）

- bucket: L5-14　layer: L5　rubric: A　snapshot: SNAP-2026-12-15
- appid: `8001678699362882`　appName: `背诵`　version: `2.8.10`　内部名: `text-memory`（日志前缀 `youdao-text-memory`）
- 注意：本包 ≠ **背单词 Reciter**（L5-03，`8001654057944134`），亦 ≠ **语文同步学**（L5-06，`8001660789649766`，其 theme-hermes-plus 标题才叫「背诵」）。
- 原始物（只读，未改，不复制进公开仓库）：rootfs_x 预设包
  `oem/secondary/etc/miniapp/resources/presetpkgs/8001678699362882.amr`
  （13,514,822 B，sha256 `1f294c443ba9c4e02ad161f2195469525931b80884104286c086257e19f79755`，ZIP，313 成员）。
  交叉印证：`evidence/L4-06/amr_scan.json` 中同 appid 条目一致（313 成员 / cert 312 / 0 失配）。
- 本目录全部产物为 **Tier 1 公开脱敏**：脚本 + 摘录 + 输出；不含 app 二进制本体、不含任何凭据值。

## 1. 方法（静态，不执行字节码）

1. `amr_audit.py`：对 `.amr` 直接读 ZIP 元数据 + 逐条重算 cert 的 size/md5 → `amr_audit.txt`。
2. `analyze_app.py`：对解包目录（313 文件）做 —
   - manifest/cert 对账 → `app_audit.txt`
   - 12 个 `*.js.bin`（全在根目录，无 providers）的 QuickJS bytecode atom 表解析
     （version varint、atom_count varint、逐条 varint 头 = 长度<<1 | is_wide）→ `atom_tables.json`；
     凭据脱敏：24+ hex / 20+ 混合字母数字 atom 掩码为前 2 位+`****`；与 `appkey`/`appSecret` 标签相邻且像凭据的 atom 一律掩码 → `cred_scan.txt`（只记元数据）
   - 依赖图：atom 中 `./<name>.js` 且命中同包 `<name>.js.bin` 记为边 → `depgraph.json`
   - pages：`app.js.bin` 的 pages 表（path + name atom）→ `pages.json`
   - 宽字符 atom（UTF-16LE；本包全部为 CJK UI 串）→ `ui_strings.json`
   - 图片/资源引用与盘上文件对账 → `img_audit.json`
   - 关键词矩阵 → `kw_matrix.txt`；生命周期钩子矩阵 → `hooks_matrix.txt`
   - record-service / mediaPlayerService 客户端方法名序列 → `proxy_api.json`
   - 汇总 → `stats.json`
3. `device_probe.sh`：设备只读探针（ssh 'sh -s' 以 stdin 送入，未写设备）→ `device_probe.txt`（recorded）。
4. `make_manifest.js`：对本目录文件算 sha256，E 编号 = `E-<sha256[:12]>` → `manifest.json`。

## 2. 复现命令（占位符；不含本机绝对路径）

```powershell
# 1) 服务器：解包 .amr 到临时工作区（只读源；<rootfs_x> = 服务器 rootfs_x 根，<work> = 服务器工作目录）
ssh -i <key> -p 50964 ydpen@<server> "mkdir -p <work>/w6-l5-14 && python3 -c 'import zipfile;zipfile.ZipFile(\"<rootfs_x>/oem/secondary/etc/miniapp/resources/presetpkgs/8001678699362882.amr\").extractall(\"<work>/w6-l5-14\")'"
# 2) 本地/服务器：脚本经 stdin 或文件运行
python3 analyze_app.py <解包目录> <输出目录>
python3 amr_audit.py <rootfs_x>/oem/secondary/etc/miniapp/resources/presetpkgs/8001678699362882.amr <输出目录>
# 3) 设备只读探针：本地脚本经 stdin 送入 ssh 'sh -s'
Get-Content -Raw device_probe.sh | ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' > device_probe.txt
# 4) 生成 manifest
node make_manifest.js
```

## 3. 关键结论（引 E 编号见 manifest.json；别名 L5-14#n）

- 容器（L5-14#1）：ZIP 313 成员 / 14,289,655 B 解压 / 13,459,656 B 压缩 / 无 zip64 / 无重复名 / 压缩法全 8（deflate）/ 成员日期 2026-04-22 / 无注释。构成 = 12 `*.js.bin`（863,367 B）+ 298 `images/*.png`（13,358,084 B）+ 2 `assets/**/*.png`（27,636 B）+ `manifest.json`（40,568 B）。**0 个 .so**、0 个 providers；无根 `app_icon.png`。
- manifest（L5-14#2）：7 顶层键（appName/version/appid/quickjs/meta/props/cert），无 icon/AppTitle/supportCleanUp。quickjs `{version:"20200705", bigNum:false}`；meta.otaVersion `4.8.6`；props.supportUnInstall `false`；addDesktop 10 平台仅 `y06_platform/y05_platform` = true（其余 8 个 false）；Icons 2 条（theme-y06 / theme-y05）。
- cert（L5-14#2）：312 条 `{size, md5}` = 12 bin + 300 png，合计 14,249,087 B；逐条 size+md5 对账 **312/312 一致**；盘上唯一不在 cert 的文件是 `manifest.json`。
- JS 字节码（L5-14#3/#12）：12 个 `*.js.bin` → **4,599 atom**（version 全 1）；UTF-16LE 宽 atom **82 条 / 去重 60 条**，分布于 8 个模块（index 43、ScoreResult 14、app 8、SilenceStopDialog 6、QuitConfirmDialogImport 5、QuitConfirmDialog-95cc15a1 3、nav 2、ApolloTips-4c83c2ce 1）。
- 依赖图（L5-14#4）：**12 节点 / 14 条边**（唯一对 14，0 悬空）；入度：Dialog-52c933a6(5)、globalManager-842ef7f6(3)、ApolloTips-4c83c2ce(2)、QuitConfirmDialog-95cc15a1(2)、VerticalScroller-2736f438(2)；出度：index(4)、ScoreResult(3)、QuitConfirmDialog(2)、SilenceStopDialog(2)、nav(1)、ApolloTips(1)。根 7 个 = 6 页面入口（index/nav/QuitConfirmDialog/SilenceStopDialog/ScoreResult/ApolloTips.js）+ app.js。
- 页面（L5-14#5）：`app.js.bin` pages 表 **6 页**，入口全部在包内 —
  `pages/index/index.js`→index.js.bin(2,470 atom/647,225 B)；`pages/nav/view.vue`→nav.js.bin(206/16,771)；`pages/page/QuitConfirmDialogImport.vue`→QuitConfirmDialog.js.bin(77/2,109)；`pages/page/SilenceStopDialog.vue`→SilenceStopDialog.js.bin(78/2,078)；`pages/page/ScoreResult.vue`→ScoreResult.js.bin(485/53,925)；`pages/page/apollo/ApolloTips.vue`→ApolloTips.js.bin(3/76，实际实现挂在 ApolloTips-4c83c2ce.js.bin 172/21,979)。
- 单包内嵌 Vue 实现：index.js.bin 含 27 个内嵌 `src/**/*.vue` 源路径（含 index.vue / apolloIndex.vue / indexY05.vue 三套首页实现与 apollo/y05 组件集）；ScoreResult.js.bin 内嵌 3 个（ScoreResult.vue/ScorePage.vue/ScoreDescriptionDialog.vue）；另有 32 条内部公共 UI 库相对路径（`../../../../yd-dictpen-haasui/ui/commons/*.vue`）。共 67 个 `.vue` 源路径、62 个 `data-v-*` 作用域哈希。
- 主题：app.js.bin 出现 22 个 `theme-*` 主题名（coco/almond/apollo/x3s/plum/melon/olive/exam/pear/pineapple/hermes/hermes-plus/popcorn/y02-1/y09/y09p/y08/y03/y11/y06/y05/y07）；index.js.bin 另含 `theme-y03-270`/`theme-y07-270` 两个尺寸变体；app.js 含 `isSingleJsBundle`、`__AppClazz`、`__loadModuleDefault` 与模块键 `text-memory`。
- 生命周期钩子（L5-14#9）：app 级 8 个（beforeVueInstantiate/onLoad/onUnload/onChangeLocale/onLaunch/onShow/onHide/onDestroy，app.js.bin）；页面级 index.js.bin 含 Page + onLoad/onNewOptions/onShow/onHide/onUnload；pageShowing/pageHidden 出现在 3 个模块（index/nav/ScoreResult）；Vue 钩子 created 3、mounted 6、beforeDestroy 6、watch 1、computed 5、methods 9、render 10、staticRenderFns 9、_scopeId 9、__file 9。
- 无随包原生模块（L5-14#2/#12：libs_so=0）：rubric A 的「native 桥」在本包表现为 **JSAPI + 两个 $service_proxy 服务通道**（L5-14#8/#10）：
  - `falcon://8001670668055425/record-service`（录制/评测/朗读）：index.js.bin 内客户端方法名序列 **75 名**（startRecord…getGlobalManager），其中 on* 30 名；含 poem recite 一组 `setPoemReciteAccent / setPoemReciteAppKeyAndSecret / startPoemRecite / stopPoemRecite / resetSelfWkpCount / startRemoteWkp / stopRemoteWkp` 与回调 `onPoemReciteResultChanged`。
  - `falcon://8001650599023931/mediaPlayerService`（播放器，L5-02 的 app）：客户端方法名序列 **55 名**（connect…off），含 notify* 11 名、on* 回调 16 名、get* 12 名、getProxy/off。
  - JSAPI：`$falcon.jsapi.storage`（getStorage/setStorage，键 `isFirstOpenTextMemory`）、`soundPlayer`（getSoundPlayerManager）、`logmanager`（getLogManager / logSpy）、`chinesebook` 仅作为 `logSpy` 的标签（动作 `Chinese_textbook_recite_hint_click` / `Chinese_textbook_recite_again_click`），不是原生模块。
  - 录音文件路径 atom：`/userdisk/record/text_memory_app.wav`；录屏/常亮：`startAlwaysScreenOn` / `stopAlwaysScreenOn`。
- 资源（L5-14#7）：298 `images/*.png` + 2 `assets/**/*.png`；atom 静态引用 **262** 张 images（0 缺失），**36** 张未被字面引用；2 张 assets 均被 app.js Icons 表引用。无图片桩模块；引用最多的是 index.js.bin（245 张）、ScoreResult(8)、ApolloTips(5)、Dialog(4)。
- UI 文案（L5-14#6）：CJK 宽 atom 60 条去重，如「开始背诵 / 是否退出？/ 退出将丢失当前进度，再次进入需重新开始 / 确认退出 / 继续背诵 / 未检测到声音，已暂停录音 / 背诵功能需联网使用，请连接网络 / 忘记了？可以试着点一下提示 / 要先说出提示的文字哦～ / 总分: / 提示数: / 流利度 / 准确度 / 评分说明 / 3颗星星 / 背诵分数总分大于80分 / 2颗星星 / 背诵分数介于60到80之间 / 1颗星星 / 背诵分数小于60 / 再练一次 / 完成 / 更多例句 / 背诵 / 下拉菜单 / 主页」；app.js.bin 另含 8 条 CJK 串（「请选择作文的难度级别」「已开启一目十行模式」等），【推断】多来自随包公共库。
- 跨应用（L5-14#3 上下文推断）：index.js.bin 内出现 `8080272425914438`（按 C-041 配对 = Settings）与 `8001660789649766`（= 语文同步学 / ChineseBook，L5-06）两个字面量；日志串 `==gotoChineseBook==`、路由 `/y06index`、`$npage` 共现，而本包 pages 表无 y06index → 【推断】`gotoChineseBook` 经 `$npage` 跳到语文同步学的 y06index 入口。
- 凭据（L5-14#11，仅元数据）：index.js.bin atom 表存在与 `appkey`/`appSecret` 标签相邻的两条字面量 — 16 位十六进制（appkey 候选）与 32 位字母数字混合（appSecret 候选）；同模块存在客户端方法 `setPoemReciteAppKeyAndSecret`。值已掩码，未落库、未写入文档。
- 设备（L5-14#16，recorded）：`/userdisk/secondary/miniapp/data/mini_app/pkg/8001678699362882/a` 313 文件；与预设解包树逐文件 md5 排序清单的聚合哈希一致（md5 `96e426d6ff70adce9e55cc1d504ae204`、sha256 `c29ea9a46daf6caa7d5243736eef55cc6cafd078bc85e86020ad610450dd63bb`）→ 已安装树与预设包字节一致；`data/` 为空；包内 0 个 .so；`jsapi_dump` 无本 appid 条目；`/usr/bin/miniapp` pid 222 仅映射 `libquickjs.so`/`libfalcon.so`（未打开本应用）；`/userdisk/applog` 为空。

## 4. 脱敏与限制

- 已掩码：appkey/appSecret 相邻 atom（16-hex 与 32-alnum，仅记长度/类别/前 2 位）；`atom_tables.json` 中这两条已替换为 `57****`、`bc****`。
- 不含设备 SN/主机名、私钥、凭据值、固件镜像、app 二进制本体、本机绝对路径；服务器与笔地址均用占位符。
- 深度收在 **II**：未打开应用、无运行日志/抓包/页面切换记录；JS 字节码未反编译，调用链方向、参数与字段语义由 atom 共现【推断】。
- 未确认：`$npage` 跨应用跳转的确切参数形态；`gotoChineseBook` 的目标是否恒为 8001660789649766；`/wifi` 路由的 appid 是否动态；appkey/appSecret 是否仍有效；36 张未字面引用图片的动态拼接规则；`theme-*` 在 y05/y06 之外主题的实际渲染分支（本包仅 y05/y06 进 addDesktop）；`startAlwaysScreenOn` 等 JSAPI 的真实宿主实现（core 侧，属 L4）。
