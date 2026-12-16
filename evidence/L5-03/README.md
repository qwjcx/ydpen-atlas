# L5-03 背单词 — 证据包（Tier 1，公开脱敏）

对象：预设小程序 `8001654057944134.amr`（manifest appName=背单词，version 2.8.10，appid 8001654057944134）。
快照：SNAP-2026-12-15。对应卡片：`docs/L5-03-背单词.md`（rubric A，depth II）。

## 1. 原料与口径

- 原始 .amr 属 Tier 0 固件内容，不入公开库；公开证据只保留派生计数/哈希/字符串/结构。
- .amr 来源：rootfs_x `oem/secondary/etc/miniapp/resources/presetpkgs/8001654057944134.amr`（该目录共 37 个 .amr）。
  - size=3,414,207 B；sha256=`56d4b235f7ae173c87f71eda5ed014a22b3180a3a9df6838910771e0416c0366`。
  - ZIP：282 成员，解压合计 5,129,820 B；成员 = 90 个 .js.bin（89 根 + services/reciter.js.bin）+ 189 个 png（images/ 138、assets/ 50、app_icon.png 1）+ 2 个 .so + manifest.json。
- 笔上已安装树（只读探针）：`/userdisk/secondary/miniapp/data/mini_app/pkg/8001654057944134/a/`（95 个顶层项 = 89 根 js.bin + services + libs + images + assets + manifest.json + app_icon.png）。
  - manifest.json md5=`e43fd88e5c9958162166b2926486cbf2`，与本包解出的 manifest 同 md5、同 sha256（`abeff804…`）。
  - app.js.bin / services/reciter.js.bin 的 md5 与解包一致（`61c64a15…` / `1d39dc88…`）。
  - 安装树 libs 被摊平改名为 `libs/libbusiness_reciter_1024734147.so` / `libs/libjsapi_reciter_1024734147.so`（602,136 / 306,112 B）。与包内同名库对比：`.text/.rodata/.data.rel.ro/.eh_frame/.hash` 字节一致，dynsym 元组一致，SONAME/NEEDED 改为带后缀名，RUNPATH 改指安装目录（详见 `device_libs_compare.txt`）。这与 L4-06 的"安装期摊平改名（processArchLibs）"一致。

## 2. 方法（脚本均以参数接路径，不含本机绝对路径）

| 步骤 | 脚本 | 产物 |
|---|---|---|
| manifest/cert/文件对账 | app_audit.py | app_audit.txt |
| QuickJS atom 表解析（90 个 .js.bin） | atom_tables.py | 中间 raw -> atom_tables.json |
| 依赖图（.`./x.js`/`../x.js` 解析为包内文件） | depgraph.py | depgraph.json |
| ELF64 解析（纯标准库，无 readelf） | elf_dump.py | 中间 -> elf_report.json（4 个 .so：amr 2 + 设备 2） |
| 设备/包内 .so 对比 | compare_installed_libs.py | device_libs_compare.txt |
| .so 字符串抽取（可打印 ASCII>=6） | so_strings_extract.py | 中间 strings -> so_strings_evidence.txt |
| JS API / 钩子 / native 方法 / 事件矩阵 | kw_matrix.py / hooks_matrix.py / kw_native_methods.py / kw_events.py / stats_atoms.py | 对应 *matrix.txt / vue_stats.txt |
| 资源、常量表、DB schema 计数 | finalize_data.py | img_audit.json / constants.json / stats.json / ui_strings.json |
| 笔上只读探针（ssh stdin 脚本） | device_probe.sh | device_probe.txt（recorded） |

复现（在解包目录 `x/` 与原始 .amr 上；输出目录自选）：

```
python app_audit.py <x>
python atom_tables.py <x> <atom_raw.json>
python depgraph.py <atom_raw.json> depgraph.json
python elf_dump.py <libjsapi.so> <libbusiness.so> --json <elf_amr.json>
python elf_dump.py <installed_jsapi.so> <installed_business.so> --json <elf_installed.json>
python so_strings_extract.py <workdir> <libjsapi.so> <libbusiness.so> <installed_jsapi.so> <installed_business.so>
python finalize_data.py <x> <amr> <atom_raw.json> depgraph.json <elf_amr.json> <elf_installed.json> \
    <workdir>/libjsapi_reciter.so.strings.txt <workdir>/libbusiness_reciter.so.strings.txt <outdir>
python compare_installed_libs.py <amr_jsapi.so> <installed_jsapi.so> <amr_business.so> <installed_business.so>
```

工具版本：本地 Python 3.12.14（纯标准库）；设备端 ssh + `sh`、`sqlite3`、`md5sum`、`ps`。cwd 为仓库根/临时工作目录，与脚本参数无关。

## 3. 关键结论（详见卡片）

1. manifest 8 键、cert 280 条；.amr 包内 cert 280/280 全部 size+md5 复算一致；仅 manifest.json 与 app_icon.png 不在 cert。
2. 90 个 js.bin（14,007 atom / 281 宽字符 atom）；依赖图 90 节点 / 383 条 require 边 / 18 个根（16 页面入口 + app + services/reciter）；33 条指向共享 UI 源文件（yd-dictpen-haasui）的外部串不计为边。
3. 页面 16 个；多数页面有 apollo 与非 apollo 两套实现，由入口壳按 `isApolloFrame` 选；app.js 列出 16 个 theme。
4. 原生层：libjsapi_reciter.so 注册模块 `MemWords`（JSMemWordsProxy，71 个方法 = 36 JS→native 请求 + 33 on* 回调 + initObserver + OnGCCollect）；libbusiness_reciter.so 实现 SuperMemo 复习算法与 SQLite 词库（4 张表）。
5. 服务端端点 6 个（词书列表/年级列表、词书同步、日志上传、监控）；SQLite 库 `/userdisk/database/memwords.db`（.so 串）与 `/userdisk/database/wordbook.db`；设备实测 app 数据目录另有 32,768 B `memwords.db`（4 张表）。
6. 跨应用：`falcon://8080252464522508/index`（ScanTransl）、`/lookup`、`falcon://8080282263329158/userCenter`（UserCenter）、`falcon://8080212246010681/wordbook`（WordBook）——这 4 个服务名后缀与 Constant 表 `(appid, name)` 配对自洽。

## 4. 脱敏

- 凭据类长字母数字串只登记形态/长度（`so_strings_evidence.txt` §E），不抄值。
- URL 中固定 `sn=` 占位字面量替换为 `<sn-literal>`。
- 已剔除 .so RPATH 中的构建机绝对路径与 .cpp 源路径（elf_report.json 去 rpath/runpath；字符串证据过滤含构建路径的行）。
- 无设备完整 SN、无用户标识（探针 sqlite 表名只保留结构与 `<uid>` 形态说明，不抄录）。
- 未读取任何用户词条内容；数据库只取 `.tables`（表名）与 schema 串（来自 .so）。

## 5. 限制与副作用

- 未打开小程序、未启动服务、未抓包、未反编译 QuickJS 字节码：调用链方向/字段语义为 atom 共现【推断】。
- 深度 II（静态）；III 需运行期日志/时序/抓包。
- 设备侧只读取证时，一条 `sqlite3 <不存在的路径> '.tables'` 探针在 `/userdisk/secondary/.../8001654057944134/data/` 产生了 0 字节 `memwords.db`；已立即 `rm` 清理（0 字节、非应用数据），未改动其他任何设备文件；该目录事后为空。
- 设备上 32,768 B 的 `memwords.db` 位于 `/userdisk/miniapp/data/mini_app/pkg/8001654057944134/data/`（应用包数据目录），而 .so 串写 `/userdisk/database/memwords.db`（设备上不存在）；.so 另有 `ota update db path changed` 串，推断为 OTA 改路径，确切规则【未知】。
