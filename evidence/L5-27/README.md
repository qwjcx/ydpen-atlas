# L5-27 单词本 — 证据包（Tier 1，公开脱敏）

对象：预设小程序 `8080212246010681.amr`（manifest appName=单词本，version 2.8.10，appid 8080212246010681）。设备安装树为 `b/`（version 2.8.11）。
快照：SNAP-2026-12-15。对应卡片：`docs/L5-27-单词本.md`（rubric A，depth II）。

## 1. 原料与口径

- 原始 .amr / 解包树 / .so 属 Tier 0 固件内容，不进公开库；本目录只保留派生计数、哈希、脱敏字符串与脚本。
- .amr 来源（服务器只读）：`rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080212246010681.amr`，3,320,438 B，sha256 `e3387b1589c450ff86a3aaf89fc30c2c35b7f60378ee5cb427dd1b9d88dd0d42`。
- ZIP 解包：172 个文件，合计 5,004,049 B。分组：root 56（54 个 js.bin + manifest.json + app_icon.png）、images 103（100 png + 3 jpg）、assets 10（主题 app_icon）、libs 2（aarch64 .so）、services 1（`services/wordbook.js.bin`）。
- 设备安装树（只读探针）：`/userdisk/secondary/miniapp/data/mini_app/pkg/8080212246010681/b`，172 文件，5,399,841 B，version 2.8.11（L5-27#14/#15）。
- 与 amr 对比：168 个同路径文件 sha256 一致；仅 `app.js.bin`、`manifest.json` 不同（均同 size）。app.js 的 atom 表唯一差异是版本串 `2.8.10`→`2.8.11`。两库被摊平改名为 `libs/libjsapi_wordbook_2113184942.so`、`libs/libbusiness_wordbook_2113184942.so`（与 L4-06 processArchLibs 一致）。

## 2. 方法（脚本均用 argv/__dirname，不含本机绝对路径）

| 步骤 | 脚本 | 产物（别名） |
|---|---|---|
| QuickJS atom 表解析（55 个 js.bin） | atoms.js | atom_tables.json (#1)，中间 atoms_raw.json 不入库 |
| manifest/cert 对账、文件分组、版本对比、汇总 | analyze.js | app_audit.txt (#3)、depgraph.json (#4)、pages.json (#5)、hooks.txt (#6)、jsapi_matrix.txt (#7)、cross_app.txt (#8)、endpoints.json (#9)、so_summary.txt (#10)、stats.json (#2) |
| ELF64 解析（4 个 .so：amr 2 + 安装 2） | elf.js | so_summary.txt (#10)（dynsym/导出/JSAPI 全表） |
| .so 可打印串抽取 | strings.js | 中间 *.strings.txt 不入库；finalize.js 生成 so_strings_filtered.txt (#11) |
| SQL/表结构/对比/设备探针脱敏汇总 | finalize.js | so_strings_filtered.txt (#11)、so_tables.txt (#12)、compare_installed.txt (#13)、device_probe.txt (#14) |
| 外部调用方扫描（读 ../../<桶>/atom_tables.json） | scan_callers_json.js | cross_app_callers.json (#17) |
| 设备只读探针（ssh stdin） | device_probe.sh | device_probe.txt (#14，recorded) |
| 生成 manifest | make_manifest.js | manifest.json |

复现顺序（解包目录 `x/`、安装树 `dev/b/`、中间目录 `work/` 由复现者自备）：

```
node atoms.js x work/atoms_raw.json
node elf.js work/elf_report.json x/libs/arm64-orange/libjsapi_wordbook.so x/libs/arm64-orange/libbusiness_wordbook.so dev/b/libs/libjsapi_wordbook_2113184942.so dev/b/libs/libbusiness_wordbook_2113184942.so
node strings.js work/str x/libs/arm64-orange/libjsapi_wordbook.so x/libs/arm64-orange/libbusiness_wordbook.so dev/b/libs/libjsapi_wordbook_2113184942.so dev/b/libs/libbusiness_wordbook_2113184942.so
node analyze.js x dev/b work/atoms_raw.json work/elf_report.json work/str <outdir>
node finalize.js work <outdir>
node scan_callers_json.js            # 在 evidence/L5-27/ 下运行
```

工具版本：本地 Node v26.15.0（纯标准库）；设备端 ssh + sh、md5sum、sqlite3 3.39.2（-readonly）。

## 3. 关键结论（详见卡片）

1. 包结构：55 个 *.js.bin（54 根 + services/wordbook.js.bin；1,251,811 B）；原子表 55/55 解析成功：9,990 atom，宽字符 107 次 / 71 唯一，分布 18 模块。
2. manifest 8 键；cert 170 条（55 bin + 110 png + 3 jpg + 2 so），与解包树 170/170 size+md5 一致；不在 cert 的只有 app_icon.png 与 manifest.json。
3. 依赖图：55 节点 / 173 条 require 边 / 8 个根（app、index、simulator、page、aplloSetting、pdfPreview、share、services/wordbook）；30 条未解析串 = 29 个共享 UI 源码引用（yd-dictpen-haasui）+ 1 个 "./"。
4. 页面 6：pages/simulator/simulator.js、pages/index/index.js、pages/page/page.vue、pages/apolloSetting/apolloSetting.vue、pages/pdfPreview/index.vue、pages/pdfPreview/share.vue。index.js 按 themeName 动态挂 root 组件（y03Index / apolloIndex / y06Index / index-478ec414）。
5. 原生层：libjsapi_wordbook.so 注册模块 `Wordbook`（`JSWordBookProxy`，46 方法 = 28 请求 + 16 on* 回调 + OnGCCollect/initObserver）；libbusiness_wordbook.so 实现 SQLite 存储（table_wordbook / table_syncInfo / table_scanInfo×身份 tag）与同步/迁移/PDF/导出/朗读。
6. 本 app 对外提供的服务：`falcon://8080212246010681/wordbook`（services/wordbook.js）。收到命令 `containsItem / addToWordBook / deleteFromWordBook / loadItems`，回调客户端事件 `addWordFinish / deleteWordFinish / checkWordFinish / loadItemsFinished / loadIncItemsFinished`（负载字段 word/src/dst/bSuc/nErrCode/bHas）。
7. 外部调用方（已存在 atom_tables 的桶）：5 个 app — L5-02 播放器、L5-03 背单词、L5-06 语文同步学、L5-22 新课标学习、L5-28 英语同步学，均带 `$service_proxy` + `sendCommand`，命令与事件集合一致。
8. 端点（.so 串）：prod 基址 `https://dict.youdao.com/wordbook/` + `dictpen/sync`、`dictpen/report`、`dictpen/report/batch`；PDF 完整串 `https://dict.youdao.com/wordbook/dictpen/client/pdf`；test 基址 `http://wordbook-test.inner.youdao.com/` 及 `http://wordbook-test.youdao.com/dictpen/client/pdf`。JS atom 中无业务 URL。
9. 设备实测：`/userdisk/database/wordbook.db` 188,416 B，6 张表（3 类 × 2 个 tag：InvalidId + <user-tag>）；`/userdisk/jsapi_dump/8080212246010681__libjsapi_wordbook_2113184942.so` 与安装盘 libjsapi md5 一致。app 的 `data/` 目录为空。
10. 2.8.11 相比 2.8.10：business 导出符号 +13（WordBookListCursor / WordBookListPaging / loadListItems 游标分页），jsapi 导出符号集合完全一致；安装盘 .dynstr/.hash 被移到文件尾（推断为安装期改 SONAME/NEEDED 的 patchelf 式重写）。

## 4. 脱敏

- 已剔除 .so 构建机路径（构建产出路径与本机路径一律不收录）、共享 UI 源码仓路径 atom（替换为 `<build-src>`），mangled 名不收录。
- 设备主机名掩码为 `<pen-host>`；wordbook.db 用户派生表名后缀掩码为 `<user-tag>`；未读取任何用户词条内容或行数。
- 长 hex/长 alnum token atom 掩码为 `<hex-redacted>`/`<token-redacted>`；本包无凭据值、无私钥、无完整 SN、无内网 IP、无本机绝对路径。
- 主机名出现在 device_probe.txt 的日志行中，已统一替换。

## 5. 限制与副作用

- 未打开本应用、未触发页面切换、未抓包：深度 II（静态）；生命周期钩子/JSAPI 调用为 atom 存在性下界，非运行证据。
- 设备探针时 `/usr/bin/miniapp`(pid 260) 的 maps 中无 wordbook .so（应用未加载）；日志里仅见 APP_UPD 对 appid 的版本检查（oldversion 2.8.11，rbCode 407 no updates）。
- JS 字节码未反编译：handler 内部逻辑、参数语义、action↔native 映射方向均为 atom 共现【推断】。
- 外部调用方扫描只覆盖已有 atom_tables.json 的桶，不代表全部 38 个 app。
