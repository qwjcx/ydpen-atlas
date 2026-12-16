# L5-23 语文写作（8001733817189797）证据包

SNAP-2026-12-15 · rubric A · depth II · owner w7 · Tier 1 公开脱敏证据

## 1. 对象与原始物

- 预设 amr：`rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001733817189797.amr`（快照服务器只读路径；Tier 0 原件未入库）。
- 大小 **7,254,866 B**；sha256 `d4a27b1bce3bdae376cc8faaf3238fa21c3bf7b0934ae5a99e7869810809a7e2`；md5 `276322a9224902aa447e6bb0c6c4135c`；与 L4-06 `amr_table.tsv` 同一行一致。
- manifest：appName=语文写作，appid=8001733817189797，version=2.8.10，otaVersion=4.8.6，quickjs 20200705 / bigNum=false。
- 原始 amr 只在私有 `vault_evidence_raw/L5-23/raw/` 留副本；本目录**不含** .amr 解包成员、.so 二进制或图片原件，只保留脚本与派生输出。amr 可用 `fetch_amr.sh` 复取。

## 2. 复现命令（相对仓库根）

```sh
python3 evidence/L5-23/inspect_amr.py <amr路径> evidence/L5-23/zip_inspect.txt
python3 evidence/L5-23/analyze_app.py <amr路径> evidence/L5-23 <私有atoms输出>
python3 evidence/L5-23/elf_analyze.py <amr路径> evidence/L5-23 <私有raw输出目录>
sh evidence/L5-23/device_probe.sh  # 经 ssh stdin 在笔上只读执行（<pen-ip>），输出 device_probe.txt
sh evidence/L5-23/device_probe2.sh # 第二段只读探针，输出 device_probe2.txt
python3 evidence/L5-23/make_manifest.py
```

脚本只用标准库；路径来自 argv 或 `__dirname`，不含本机绝对路径。设备探针为只读 `ls/find/md5sum/sha256sum/ps/proc maps`，不读用户正文，不写设备。

## 3. 产物

| 文件 | 来源 | 说明 |
|---|---|---|
| `inspect_amr.py` / `zip_inspect.txt` | amr 内存读取 | ZIP 结构、manifest/props、cert 对账、.so 摘要 |
| `analyze_app.py` | amr 内 30 个 js.bin | QuickJS atom 表解析（凭据样式已掩码）+ depgraph/pages/hooks/资源/关键词矩阵 |
| `atom_tables.json` | analyze_app.py | 30 模块 7,792 atom（宽 171，去重 104）；凭据样式字面量置 `[REDACTED-CRED]` |
| `depgraph.json` | analyze_app.py | 30 节点 / 107 条 require 边 / 0 悬空 / 10 个入度 0 根 |
| `pages.json` / `stats.json` / `hook_matrix.json` / `ui_strings.json` / `img_audit.json` / `kw_matrix.txt` | analyze_app.py | 页面、汇总、钩子矩阵、宽 atom 文案、资源对账、关键词矩阵 |
| `elf_analyze.py` / `elf_summary.json` / `so_symbol_tables.json` | 两个 .so 内存解析 | ELF 头/段/SONAME/NEEDED/RPATH 计数（值不导出）、dynsym 导出全表、字符串筛选（构建路径不导出） |
| `so_strings_libbusiness_chinese_article.txt` / `so_strings_libjsapi_chinese_article.txt` | elf_analyze.py | URL、端点、桥提示、错误/字段关键词（已脱敏） |
| `device_probe.sh` / `device_probe.txt` | 笔只读探针 1 | 安装树计数/体积、manifest 摘要、安装态 .so 哈希、jsapi_dump、进程 maps |
| `device_probe2.sh` / `device_probe2.txt` | 笔只读探针 2 | manifest md5、数据目录仅计数、jsapi_dump md5、maps 计数 |
| `fetch_amr.sh` / `make_manifest.py` / `README.md` / `manifest.json` | 工具与索引 | 复取、证据索引、说明 |

## 4. 关键结论（详细见 docs/L5-23-语文写作.md）

### 4.1 包结构
- 222 个成员（无目录项、无 zip64、压缩法全 deflate、成员日期全 2026-04-22、注释空）；未压缩 8,377,348 B，压缩 7,216,622 B。
- 构成：根 `*.js.bin` 30（642,756 B）、`images/` 181 PNG（6,775,632 B）、`assets/` 7 主题图标 PNG（121,135 B）、`app_icon.png` 14,782 B、`manifest.json` 28,611 B、`libs/arm64-orange/` 2 个 .so（794,432 B）。
- cert 220 条（30 js.bin + 188 PNG + 2 .so），size 合计 8,333,955 B；逐条 size+md5 **220/220 一致**；不在 cert 的盘上文件仅 `app_icon.png`、`manifest.json`。
- manifest 顶层 8 键，无 permissions/signature/sign；cert 只是 size+md5 完整性清单。props：supportUnInstall=true、addDesktop 仅 y03_platform/y09_platform=true、Icons 8 个主题映射。

### 4.2 页面与模块图
- `app.js.bin` pages 表 7 项（index、ResultDetail、Y03ResultDetail、History、Y03History、ShowFullText、Y03ShowFullText），7 个入口模块均存在；app 另注册 2 个组件 HistoryDetail / Y03HistoryDetail（入度 0 根）。
- 30 个 js.bin 全部在包根；require 图 **30 节点 / 107 条边 / 0 悬空 / 10 个根**。页内实际 UI 模块为 `index.js.bin`（32 atom，按平台分派到 `index-b5450c99` / `indexY03-a2166219`）、`resultDetail`、`Y03ResultDetail`、`history`、`Y03history`、`showFullText`、`Y03showFullText`；`index-763c07dc` 为 `ScanResult.vue`（扫描结果 + 用户中心服务代理 + HttpBridge）。
- Y03 与非 Y03 两套页面并存：`isY03`/`y03_platform`/`y09_platform` 与 theme-y* 样式选择。
- 关键共享模块：`BasePage` 入度 8、`RequestNetwork` 入度 9、`VerticalScroller` 入度 17、`globalManager` 入度 9、`index-3244a59e`（fl-richtext）入度 8、`DialogY03` 入度 8。
- 功能面：扫描录入作文标题（≤20 字）与正文（100–1500 字）、学习阶段/难度选择（1–9 年级+高一/高二/高三共 12 项，含五四制六年级）、拍照/相册提交、在线 OCR、综合总评（优点/建议/总评）、逐句点评（原句/句子点评/佳句点评/改进句与高亮 HTML 渲染）、一键润色（SSE 流式）、批改历史列表/详情/批量删除/全选、原文与全文页。

### 4.3 生命周期钩子
- App 级：onLaunch/onDestroy/onShow/onHide/onLoad/onUnload/beforeVueInstantiate/onNewOptions/__AppClazz/__loadModuleDefault/__pages。
- 页面 `index.js.bin` 为 Page+分派壳：onLoad/onShow/onHide/onUnload/onNewOptions/created/pageShowing/pageHidden/loadRootPage/setRootComponent；`pageShowing` 出现在 app、index、index-b5450c99、indexY03；`pageHidden` 出现在 index、index-b5450c99、indexY03。
- Vue 侧：created 9 模块、mounted 14、beforeDestroy 12、watch 3（index-763c07dc、index-b5450c99、indexY03）、computed 23、methods 20、loadOptions 8；render 25 / staticRenderFns 22 / _scopeId 22 / __file 22（22 个 .vue 编译模块，涉及 57 个唯一 .vue 源文件，49 个 data-v- scopeId）。
- `$falcon` 出现在 24 个模块；`launchMode`+multi-instance 出现在 9 模块。未反编译，钩子内的确切控制流为推断。

### 4.4 原生库与 JSAPI（.so API 全表）
- `libbusiness_chinese_article.so`：608,168 B，sha256 `7d79af016d68aed5…`，md5 `36fe6413b62220ee1880e6e0da2de85b`；aarch64 ET_DYN，无 .symtab；dynsym 1,412（导出 1,192 / FUNC 939 / OBJ 244；导入 220）；NEEDED 66；SONAME 自身；RPATH 1 段（值不导出），无 RUNPATH。
- `libjsapi_chinese_article.so`：186,264 B，sha256 `f472f6a787d34436…`，md5 `750d59d6270ca5ee1b12fe8e46a0a10f`；dynsym 578（导出 448 / FUNC 353 / OBJ 86；导入 130）；NEEDED 67（含 libbusiness_chinese_article.so、libJQuickBase.so、libfalcon.so、libjsapi_proxy.so）；RPATH 1 段，无 RUNPATH。
- JS 模块名 `ChineseArticle`；纯导出函数 `chinese_article_module_init_jsapis`、`custom_init_jsapis`；代理类 `JSChineseArticleProxy` 共 34 个成员：**15 个同步 JQFunctionCallbackInfo**、**2 个异步 JQAsyncCallbackInfo**、17 个内部回调/GC/观察者（方法名全表见 `so_symbol_tables.json`）。
- 业务类（libbusiness）：`YDALAPI::YChineseArticleManager`(21)、`YChineseArticleModule`(20)、`Internal::YChineseArticleModulePrivate`(21)、`YChineseArticleManagerPrivate`(9)；imports 含 `ydstitch_enable_handwritten/disable_handwritten/reset_article/get_article/clear_multi_content` 与 `youdao_console_run`（libYoudaoStitch）。

### 4.5 桥接与端点
- JS 桥：`$falcon` + `getChineseArticleManager`（9 模块出现：index-b5450c99、indexY03、history、Y03history、historyDetail、Y03HistoryDetail、resultDetail、Y03ResultDetail、Button）；`ChineseArticle` 模块名/常量出现在 10 模块（含 RequestNetwork 的 appid↔名常量表）。页面回调名与 native 内部回调同名（`onRequestHistoryListFinished` 等），语义为 native 回调经桥派发（推断）。
- 其他管理器 atom：getButtonEventManager、getUserCenterManager（3 模块）、getLogManager（4）、getCameraManager（仅 indexY03）、getHttpBridgeManager（仅 index-763c07dc）。
- JS 侧端点：`POST /zhiyun/batch/ocr/trans`（atom 含 qList/resRegions/未能识别有效信息，请重试；在 index-b5450c99/indexY03 atoms）；`https://dictpen-server.youdao.com` + `GET` + `/keys` + HttpBridge（位于 index-763c07dc 的 test 段，凭据样式值已掩码）。`falcon://8080282263329158/userCenter` 为用户中心服务代理。
- native 侧 8 条路径（libbusiness 字符串，域名与路径的配对未确证）：
  - `/writeserver/writing/correct/submit/v2`（doSubmitArticle，参数含 product=dictpen、appVersion、client、imei、keyid=pen-correct、title、text、grade、writingKey 等）
  - `/writeserver/writing/correct/ocr`（doSubmitOcr，参数含 imageBase64、ocrType=photo、keyfrom、version、writeModel、writeType、stLevel、userId、needTypo、needSave、isNeedCache、isActionCacheMode、needSynonyms、ocrPicId）
  - `/writeserver/writing/correct/bindHistory`（sendDefaultHistoriesToService，originalUserId/uniqueKeys）
  - `/writing/chinese/comprehensive/evaluation/sse`（doRequestEvaluationSse，SSE event:message/end/error）
  - `/writing/chinese/detail/analysis`（doRequestDetailAnalysis）
  - `/writing/chinese/history/list`（doRequestHistoryList，page/pageSize）
  - `/writing/chinese/detail`（doRequestHistoryDetail）
  - `/writing/chinese/batch/delete`（doRequestHistoryDelete）
- libbusiness 内嵌 5 个 host：hardware-os-server(-test).youdao.com、write-server.youdao.com、writingai-dev.inner.youdao.com、writingai-test.inner.youdao.com。生产/测试切换条件与 host→path 配对未确证。
- native 字符串含 1 处 `dictpen_keyid` 字面量（已掩码，不引用）；index-763c07dc 也有 1 处凭据样式字面量（已掩码，不引用）。

### 4.6 设备只读探针（recorded，2026-12-16 10:06 CST）
- 安装目录 `/userdisk/secondary/miniapp/data/mini_app/pkg/8001733817189797/` 含 `b/` 与 `data/`；无 `a/`；未在 `/userdata/...` 找到副本。
- `b/` 222 文件 / 8,782,804 B（js.bin 30、png 189、so 2、json 1）；manifest md5 `3fe5c06c46d61dfd165e275dae3f5ece` 与预设一致；version=2.8.10、appName=语文写作。
- 安装态 .so 被改名并放大：`libs/libbusiness_chinese_article_548280238.so` 883,208 B（md5 `2b6c0f7fd2fe34bc36cf3dba60e7d24c`，+275,040 B）；`libs/libjsapi_chinese_article_548280238.so` 316,680 B（md5 `d8dfca6f4a98eb18d38ebcb6c214a970`，+130,416 B）。222 文件总量相对预设未压缩 +405,456 B，恰等于两库增量（其余 220 文件未逐文件复算 md5）。
- `/userdisk/jsapi_dump/8001733817189797__libjsapi_chinese_article_548280238.so` 316,680 B，md5 与安装态 jsapi 库一致。
- `data/` 下 2 个哈希名子目录，各 0 文件；未读取任何用户正文。
- `/usr/bin/miniapp`（pid 260）maps 929 行，含 libfalcon.so / libquickjs.so，`chinese_article` 0 行（探针时未打开该应用，无加载期旁证）。安装包列表 38 项含本 appid。

## 5. 限制与未定

- 未打开应用、未受控运行、未抓包、未反编译 QuickJS 字节码：页面切换时序、钩子触发顺序、桥调用实参、SSE 实际流量均无运行证据，depth 收在 II。
- 域名↔路径、生产/测试 host 选择条件、libbusiness 内嵌 keyid 的用途未定。
- JS 侧 `/zhiyun/batch/ocr/trans` 与 native `/writeserver/writing/correct/ocr` 的关系（何者为主路径）未在字节码中验证。
- 安装态两库体积增量（+405,456 B）的生成机制未反汇编（与 W6 各桶同型：后缀改名/重排/RUNPATH 改写）。
- 见 `docs/L5-23-语文写作.md` front-matter unknowns 与正文。

## 6. 脱敏

- 不导出 RPATH/RUNPATH 值；不导出含构建路径的字符串；.so 原文与 amr 成员不入库。
- JS atom：24+ hex、20+ 混合字母数字、以及含 `@` 的 8–32 位凭据样式字面量统一掩码/置 `[REDACTED-CRED]`。
- 设备探针：不采集/不输出用户正文、SN、密钥；不出现本机盘符路径；设备地址以 `<pen-ip>` 指代。
- 本目录文本经 `tools/redact_scan.py` 扫描 0 命中。
