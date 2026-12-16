# L5-38 历史记录 — 证据包（Tier 1，公开脱敏）

对象：预设小程序 `8080292157485624.amr`（manifest appName=历史记录，version 2.8.10，appid 8080292157485624，分类 HISTORY）。设备安装树为 `a/`（同为 2.8.10）。
快照：SNAP-2026-12-15。对应卡片：`docs/L5-38-历史记录.md`（rubric A，depth II）。

## 1. 原料与口径

- 原始 .amr / 解包树 / .so 属 Tier 0 固件内容，不进公开库；本目录只保留派生计数、哈希、脱敏字符串与脚本。
- .amr 来源（服务器只读）：`rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080292157485624.amr`，1,545,029 B，sha256 `f1e1d6e3f4dee1261997c28dab4fba5490b9336a384de6b26a0995402d1b45fe`（与 atlas inventory.json 一致）。
- ZIP 解包：83 个文件，合计 2,018,019 B。分组：root 14（12 js.bin + app_icon.png + manifest.json）、images 62、assets 4（主题 app_icon）、libs 2（aarch64 .so）、services 1（`services/history.js.bin`）。
- 设备安装树（只读导出）：`/userdisk/secondary/miniapp/data/mini_app/pkg/8080292157485624/a`，83 文件，2,222,803 B，version 2.8.10。
- 与 amr 对比：81 个同路径文件 sha256 全同（含 manifest.json、全部 js.bin/png）；仅两个 .so 被摊平改名为 `libs/libjsapi_history_404547366.so`（229,288 B）与 `libs/libbusiness_history_404547366.so`（229,248 B）。
- 设备另见 `/userdisk/jsapi_dump/8080292157485624__libjsapi_history_404547366.so`，md5 与安装盘 jsapi 一致。

## 2. 方法（脚本均用 argv/__dirname，不含本机绝对路径）

| 步骤 | 脚本 | 产物（别名） |
|---|---|---|
| QuickJS atom 表解析（13 个 js.bin） | atoms.js | atom_tables.json (#1)，中间 atoms_raw.json 不入库 |
| manifest/cert 对账、依赖图、页面、钩子、JSAPI 矩阵、跨应用、端点、ELF 摘要、统计 | analyze.js | app_audit.txt (#3)、depgraph.json (#4)、pages.json (#5)、hooks.txt (#6)、jsapi_matrix.txt (#7)、cross_app.txt (#8)、endpoints.json (#10)、so_summary.txt (#11)、stats.json (#2) |
| ELF64 解析（amr 2 + 安装 2 个 .so） | elf.js | 中间 elf_report.json 不入库；摘要进 so_summary.txt (#11) |
| .so 可打印串抽取 | strings.js | 中间 *.strings.txt 不入库 |
| 过滤/脱敏字符串、表 schema、设备探针文本 | finalize.js | so_strings_filtered.txt (#12)、so_tables.txt (#13)、device_probe.txt (#15) |
| amr vs 安装树文件/符号对比 | compare_installed.js | compare_installed.txt (#14) |
| 外部调用方扫描（读 ../<桶>/atom_tables.json） | scan_callers_json.js | cross_app_callers.json (#9) |
| 设备只读探针（ssh stdin） | device_probe.sh | device_probe.txt (#15，recorded) |
| 生成 manifest | make_manifest.js | manifest.json |

复现顺序（解包目录 `x/`、安装树 `dev/a/`、中间目录 `work/` 由复现者自备）：

```
node atoms.js x work/atoms_raw.json
node elf.js work/elf_report.json x/libs/arm64-orange/libjsapi_history.so x/libs/arm64-orange/libbusiness_history.so dev/a/libs/libjsapi_history_404547366.so dev/a/libs/libbusiness_history_404547366.so
node strings.js work/str x/libs/arm64-orange/libjsapi_history.so x/libs/arm64-orange/libbusiness_history.so dev/a/libs/libjsapi_history_404547366.so dev/a/libs/libbusiness_history_404547366.so
node analyze.js x dev/a work/atoms_raw.json work/elf_report.json work/str <outdir>
node compare_installed.js x dev/a work/elf_report.json <outdir>/compare_installed.txt
node scan_callers_json.js            # 在 evidence/L5-38/ 下运行（读 ../<桶>/atom_tables.json 与 ../../coverage.json）
node finalize.js work/str <device_probe_raw.txt> <outdir>
```

工具版本：本地 Node v26.15.0（纯标准库）；设备端 ssh + sh（只读）。

## 3. 关键结论（详见卡片）

1. 包结构：83 文件 / 2,018,019 B；13 个 *.js.bin（12 根 + services/history.js.bin，376,713 B），62 png，4 主题图标，2 个 .so，manifest 8 键；cert 81 条（13 bin + 66 png + 2 so）与解包树 81/81 size+md5 一致。
2. 原子表：13/13 解析成功；3,222 atom；宽字符 33 次 / 30 唯一，分布 5 模块。
3. 依赖图：13 节点 / 21 条 require 边 / 6 个根（app、index、list、page、DictPenIndex、services/history）；18 条未解析 = 17 个共享源码路径（已掩码）+ 1 个 `./`。
4. 页面 4：pages/index/index.js、pages/list/list.js、pages/page/page.vue、pages/index/DictPenIndex.js。index.js 按 themeName 分派 `DictPenIndex-190fe936`（非 Apollo 系主题）或 `ApolloIndex-6c18035c`（apollo/hermes/hermes-plus/y06）。
5. 渲染两条路径：非 Apollo 主题 → DictPenIndex-190fe936（「历史记录」列表 + 清空确认弹窗）；Apollo 系主题 → ApolloIndex（入口）→ navTo(list) → list.js.bin（ApolloList，历史列表 + 清空全部搜索记录弹窗）。
6. 原生层：libjsapi_history.so 注册模块 `history`（`JSHistoryProxy` 14 方法 = 7 请求 + 5 on* 回调 + 2 生命周期）；libbusiness_history.so 实现 `YHistoryDatabase`/`YHistoryModule`（SQLite `/userdisk/database/history.db` 的 table_history、分页、上传状态、登录检查）。
7. 本 app 对外服务：`falcon://8080292157485624/history`（services/history.js），onCommand 可见 action 仅 `addHistory`；onCreate 定时调用 startUploadHistory；依赖 UserCenter 服务（falcon://8080282263329158/userCenter，isLoginChanged 等信号）与 `/unloggedPage` 导航。
8. 外部调用方：扫描 32 个已有 atom_tables 的桶，`falcon://8080292157485624/history` 0 命中、`addHistory` 0 命中；27 个桶出现 appid 字面量仅为共享常量表（appid→History 名称映射），不代表调用。
9. 端点（libbusiness_history.so 字面量）：prod `https://hardware-app.youdao.com`，test `http://hardware-app-test2.youdao.com`，路径片段 `/hardware/report/searchWordlogs`（拼接为推断）；签名模板 `keyid=&mysticTime=&product=&sn=&userid=&key=`（7 字段占位），product=`dictpen`，keyid=`dictpen_keyid`；库内含 1 条内嵌凭据字面量（已脱敏剔除）。
10. 设备实测：安装树 a/ 2.8.10；history.db 147,456 B，1 表 table_history，schema 与 .so 字面量一致；jsapi_dump 同名库与安装盘一致；探针时 miniapp(pid 260) maps 无 history .so；日志无该 appid 命中。

## 4. 脱敏

- 已剔除 .so 构建机绝对路径（源码路径与 RUNPATH 类路径），共享 UI 源码仓路径 atom 替换为 `<build-src>`。
- libbusiness_history.so 内含 1 条凭据字面量（上传签名用），整行剔除、不入库、不留指纹；文档只写字段名与占位模板。
- 设备主机名掩码为 `<pen-host>`；未读取 history.db 的任何数据行（仅 schema/计数）。
- 长 hex/alnum token 掩码；本目录无 SN、无凭据值、无私钥、无内网 IP、无本机绝对路径。
- 原始 .amr、解包树、.so 二进制不入本目录（Tier 0 留在私有 vault）。

## 5. 限制与副作用

- 未打开本应用、未触发页面切换、未抓包：深度 II（静态 + 只读探针）；生命周期钩子/JSAPI 调用为 atom 存在性下界，非运行证据。
- JS 字节码未反编译：handler 内部逻辑、参数语义、native 调用方向均为 atom 共现【推断】。
- `loadMore` 为通用名（VerticalScroller 也含该词），不计为 history native 的强命中。
- 外部调用方扫描只覆盖已有 atom_tables.json 的桶（32 个证据桶 / 27 个含 appid 字面量），不代表全部 38 个 app。
- 设备端探针只读：ls/find/md5sum/base64（导出对比用）/sqlite3 -readonly/grep，未写笔上任何文件。
