# L5-06 语文同步学 · 证据包（Tier 1 / 公开脱敏）

- bucket: L5-06　layer: L5　rubric: A　snapshot: SNAP-2026-12-15
- appid: `8001660789649766`　appName: `语文同步学`　version: `2.8.10`
- 原始物（只读，未改，不复制进公开仓库）：rootfs_x 预设包
  `oem/secondary/etc/miniapp/resources/presetpkgs/8001660789649766.amr`
  （12,323,519 B，sha256 `b66e2875550f131384e545124f38ac7252026393985832e576d6b7780af37be7`，ZIP，590 成员）。
- 本目录全部产物为 **Tier 1 公开脱敏**：脚本 + 摘录 + 输出。不含 app 二进制本体。

## 1. 方法（静态，不执行字节码）

1. `analyze_app.py`：对解包目录（590 文件）做 —
   - manifest/cert 对账（size+md5 逐条）→ `app_audit.txt`
   - 88 个 `*.js.bin`（87 根 + 1 providers）的 QuickJS bytecode atom 表解析
     （version varint、atom_count varint、逐条 varint 头 = 字符数<<1 | is_wide）→ `atom_tables.json`
     （解析后经正则脱敏钩子：24+ hex 或 20+ 混合大小写字母数字的 atom 掩码为前 2 位+****；本包命中 0）
   - 依赖图：atom 中 `./<name>.js` 且命中同包 `<name>.js.bin` 记为边 → `depgraph.json`
   - pages：`app.js.bin` 的 pages 表（path + name atom）→ `pages.json`
   - 宽字符 atom（UTF-16LE）→ `ui_strings.json`
   - 图片/资源引用与盘上文件对账 → `img_audit.json`
   - 关键词→模块矩阵 → `kw_matrix.txt`；汇总 → `stats.json`
2. `analyze_elf.py`：对 `libs/arm64-orange/` 两个 .so 调 readelf/c++filt/strings —
   - ELF 头、section、DT_NEEDED、SONAME、RPATH/RUNPATH 存在性（值含构建机路径，不导出）、
     dynsym 全量（含 demangled）→ `elf_report.json`
   - JS 代理类方法表 + 模块初始化导出 → `jsapi_methods.json`
   - 域名/SQL/路径/文件名摘录（剔除含构建路径的串）→ `so_strings_filtered.txt`
3. `device_probe_phase1.sh`：设备只读探针（ssh 'sh -s' stdin，未写设备）→ `device_probe.txt`
4. `make_manifest.js`：对本目录文件算 sha256，E 编号 = `E-<sha256[:12]>` → `manifest.json`

## 2. 复现命令

```powershell
# 1) 服务器：解包 .amr 到工作目录（只读源；<rootfs_x> = 服务器 rootfs_x 解包根，<work> = 服务器工作目录）
ssh -i <key> -p 50964 ydpen@<server> "python3 -c \"import zipfile;zipfile.ZipFile('<rootfs_x>/oem/secondary/etc/miniapp/resources/presetpkgs/8001660789649766.amr').extractall('<work>/w5-l5-06')\""
# 2) 上传脚本并运行（经 stdin，不落服务器）
Get-Content -Raw analyze_app.py | ssh -i <key> -p 50964 ydpen@<server> "python3 - <work>/w5-l5-06 <work>/w5-l5-06-out"
Get-Content -Raw analyze_elf.py | ssh -i <key> -p 50964 ydpen@<server> "python3 - <work>/w5-l5-06/libs/arm64-orange <work>/w5-l5-06-out"
# 3) 取回输出；设备探针：本地脚本经 stdin 送入 ssh 'sh -s'
Get-Content -Raw device_probe_phase1.sh | ssh -i <key> -p 2222 root@<pen-ip> 'sh -s'
node make_manifest.js   # 生成 manifest.json（E 编号 = sha256[:12]）
```

## 3. 关键结论（引 E 编号见 manifest.json）

- 包：ZIP 590 成员 = 88 `*.js.bin`（87 根 + 1 `providers/mediaPlayerListProvider.js.bin`）+ 472 `images/*.png` + 26 `assets/**/*.png`（10 个 theme app_icon + 16 个 y03/y05 preview/review 图）+ 2 `.so` + `app_icon.png` + `manifest.json`；解包后共 590 文件。
- manifest（75,320 B，sha256 `6b6295e8…`，md5 `35cc4baf…`）：8 顶层键；quickjs `{version:20200705, bigNum:false}`；meta.otaVersion `4.8.6`；props.supportUnInstall/supportCleanUp 均 true；addDesktop 8 平台（6 true / 2 false）；Icons 11 项；AppTitle `{theme-hermes-plus:'背诵', theme-y06:'语文同步学'}`。
- cert：588 条 `{size, md5}` = 88 bin + 498 png + 2 so；逐条对账 **588/588 一致**；`app_icon.png`（9,997 B）与 `manifest.json` 不在 cert。cert 含 2 条 .so（`libs/arm64-orange/libbusiness_chinesebook.so` 940,976 B / `libjsapi_chinesebook.so` 550,808 B），与预设包盘上 .so 一致（本包无 L5-24 那种 cert 失配）。
- JS 字节码：88 文件 → 20,335 atom（version 全 1）；宽字符 atom 393 条 / 去重 272 条，分布于 39 个模块；`*.js.bin` 合计 2,671,474 B。
- 依赖图：88 节点 / 467 条边（0 悬空）；根 25 个 = 23 个页面入口 + app + providers；入度 Top：BaseToolIcon-4212c195(28)、BackToolButton-fefd304a(25)、VerticalScroller-2736f438(23)、CloseToolButton-acad9e12(22)、textbookManager-38f9ddb7(21)、globalManager-3d6cf71e(19)、logManager-2eb961c4(19)、Constant-9a00ea60(17)；出度 Top：learnWords(29)、tabdictation(29)、followText(26)、indexY03(24)、practiceWords(22)。
- 页面：`app.js.bin` pages 表 23 项（index、y06index、page、addBook、detail、bookPrice、bookPay、myBookList、blockList、bookScan、soundPlayer、cleanUp、learnWords、tabdictation、practiceWords、selectTextBook、followText、recitationList、lookupJumpPage、apolloBookList、appolloArticleList、BookDownLoad、noBookTip）；对应 23 个入口 `*.js.bin` 均在包内。
- 主题分发：index / noBookTip 为"入口壳 + 主题实现"模式（index → apolloIndex / indexY06 / indexY03 / index-ac562855 默认；noBookTip → Y06 / Y03 / 默认）；app.js 主题表 22 个（theme-coco…theme-y05）。
- 生命周期：app 级 8 钩子（beforeVueInstantiate/onNewOptions/onShow/onHide/onLoad/onUnload/onLaunch/onDestroy）；页面入口普遍含 pageShowing/pageHidden/onLoad/onUnload/onShow/onHide/onNewOptions（各 22 入口）；created 10、mounted 30、beforeDestroy 33、watch 9、computed 51；render 63 模块、staticRenderFns 59、_scopeId 59、`__file` 59；174 个 `.vue` 源文件名、172 个 data-v-* 作用域哈希。
- native（预设包内 2 个 .so，aarch64 ELF64 DYN）：
  - `libjsapi_chinesebook.so` 550,808 B，dynsym 1418（导出 1242：FUNC 918 / OBJECT 315），UND 176，NEEDED 67；模块初始化导出 `chinesebook_module_init_jsapis`、`chinesebook_medialist_module_init_jsapis`、`custom_init_jsapis`，对象 `_chinesebook_proxys`。
  - JS 代理类 `JSChineseBookProxy`：80 个符号 = **44 个 JS 可调方法**（参数为 `JQFunctionCallbackInfo&`/`JQAsyncCallbackInfo&`；如 getBookList/getBookInfo/selectBookFinished/startDownload/updateBook/search/pay/getPayStatus/getLrcSentences/queryStroke 等）+ 35 个回调/内部方法（33 个 on* 回调 + initObserver + OnGCCollect）+ 1 个构造函数；模板类 `JSMediaListProxy<YChineseBookAudioListModuleImp>` 39 个方法名（其中 Async 签名 5 个：downloadSubtitleFile/getCurrentMediaCount/getFavoriteState/notifyMediaPlayAction/previous）。
  - `libbusiness_chinesebook.so` 940,976 B，dynsym 1894（导出 1602：FUNC 1313 / OBJECT 280），UND 292，NEEDED 66；无 JS 类；名称空间：YDALAPI 297 个（YChineseBookModule / YChineseBookDatabase / YChineseBookAudioListModuleImp / YChineseBookHttpModule 等）、YDALBASEAPI 28、YChineseBookCommon 21、cpr 16。
  - 字符串端点（4）：`https://ai-bookcenter-test.youdao.com/`、`http://ai-bookcenter.youdao.com/`、`https://hardware-listen-test.youdao.com/`、`https://hardware-listen.youdao.com/`（test/prod 成对；prod 的 ai-bookcenter 为 http 明文）。
  - SQLite DDL/DML：6 张表 `table_grade / table_book / table_block / table_record / table_score / table_state`；库文件 `database/chinese_book.db`（设备上 data/ChineseBook/database/chinese_book.db 53,248 B）；资源 `package.zip / output.json`；路径 `/userdisk/Music/`、`/tmp/chinsebook-stroke/`；笔画数据 `dictpen-common-strokes.dat`、`dictpen-not-common-strokes1/2.dat`。
  - RPATH 含构建机绝对路径（6+2 个串，已脱敏，不导出）。
- native 桥（JS 侧）：包装模块 7 个 — textbookManager(`chinesebook`/`ChineseBook`/getTextbookManager)、soundPlayerManager(`soundPlayer`)、globalManager(`Global`)、logManager(`logmanager`)、buttonEventManager(`buttonEvent`)、wifiManager(`wifi`)、storage(`$falcon.jsapi.storage`)；22 个模块含 atom `chinesebook`，其中 21 个含 getTextbookManager（含 textbookManager 自身），index-ac562855 仅含 `chinesebook` atom、无 getTextbookManager；7 个模块含 soundPlayer/getSoundPlayerManager。
- 服务通道（$service_proxy + falcon://）：`falcon://8001671616562847/parentcontrol-service`（指数 14 个 $service_proxy 模块之一 indexMixin）、`falcon://8001670668055425/record-service`（followText）、`falcon://8001650599023931/mediaPlayerService`（mediaPlayerService）、`falcon://8080282263329158/userCenter`（userCenterManager）、`falcon://8080212246010681/wordbook`（BackButton 跳转）、`falcon://8001689142645268/index`（indexMixin 的 53 中高考入口）。
- Constant 常量表：87 个 16 位 appid，87 组「appid + 名称」；含本包 `8001660789649766 ChineseBook`，以及 ScanTransl/WordBook/TextBook/Settings/UserCenter/MediaPlayer 等。
- 资源：472 张 `images/*.png`；atom 静态引用 432 个（全部命中盘上，40 个未被静态引用）；11 个图片桩模块（`back-icon-…` 等）各引用 1–2 张图；10 个 theme app_icon 由 `app.js.bin` 的 Icons 表引用；16 个 y03/y05 preview/review 图未见完整字面量，indexY03 含 `/assets/images/y03/index/`、`/assets/images/y05/index/` 前缀 + `preview/review` 名称（推断动态拼接）。
- UI 文案：宽 atom 272 条去重，示例：'语文同步学/背诵/学课文/学单词/同步听写/换单元/换教材/资源列表/原文/讲解/选择要听写的单词/听写顺序/听写间隔/重复次数/播报模式/开始听写了/正确率/听写中/加入单词本/太棒了，全部答对了！/以下内容需要强化学习/再测一次/网络异常，请检查网络/内存不足，请先清理资源/教材数据下载失败，请重新下载' 等。
- 安全：JS atom 与 .so 串中未发现硬编码密钥/凭据值（扫描 24+ hex、20+ 混合字母数字、appKey/secret/token 关键词；仅见 tokenSet/pmToken 等符号名，无值）；未发现设备 SN、私钥。
- 设备（只读探针，recorded）：安装树 `/userdisk/secondary/miniapp/data/mini_app/pkg/8001660789649766/a` 590 文件，manifest md5 与预设一致；**设备上两个 .so 为 `libbusiness_chinesebook_80922518.so`（1,195,112 B）与 `libjsapi_chinesebook_80922518.so`（967,160 B），与预设包内 .so 名称/大小/哈希均不同**；`/userdisk/jsapi_dump/8001660789649766__libjsapi_chinesebook_80922518.so` 与安装的 jsapi 库 sha256 相同（aa6fb3ff61a9…）；miniapp pid 222 映射 libquickjs/libfalcon，无 chinesebook 映射（未打开应用）；无本应用运行日志。

## 4. 脱敏与限制

- 全部文本已剔除构建机绝对构建路径（RPATH 与 6 个 `.cpp` 源路径字符串，仅记数量）；本机绝对路径仅用于本地复现说明（`<key>`、`<server>`、`<pen-ip>` 占位）。
- 本包不含设备 SN、私钥、凭据值、固件镜像、app 二进制本体。
- 运行时证据仅到「设备安装树与预设一致（JS/清单层面）+ miniapp 进程在跑」；未打开本应用、无页面切换/生命周期/native 调用日志或抓包 → 卡片深度收在 **II**。
- 未知：设备侧 `_80922518` .so 与预设 .so 的关系（设备重打包/jsapi_dump 替换？）未裁定；JS 字节码未反编译，调用链方向/参数为 atom 共现推断；主题选择的确切布尔式未确认。
