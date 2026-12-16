# L5-17 53中高考 — 证据包（Tier 1，公开脱敏）

对象：已安装小程序 **8001689142645268**（manifest appName=53中高考，version 2.8.0，otaVersion 4.8.0，内部名 entrance-exam-sprint）。
快照：SNAP-2026-12-15。对应卡片：`docs/L5-17-53中高考.md`（rubric A，depth II）。

## 1. 原料与口径

- **无 .amr 预设包**：rootfs_x 两处预设目录共 39 个 .amr（2 + 37），其中无 8001689142645268.amr；三个 local_packages*.json 也无此 appid（`snapshot_probe.txt`）。与 L4-06 "仅 dump 有"一致。
- **原料 = 笔上已安装树**（只读）：`/userdisk/secondary/miniapp/data/mini_app/pkg/8001689142645268/a/`，15 个顶层项；`du -sk` 1,316 KB。同级 `data/` 是运行期用户数据（97,936 KB），只取目录/文件计数/DB schema，不取内容。
- 只读导出：ssh 经 stdin 在笔上执行 `tar cf - -C <pkg>/a .`，本地解包后跑脚本。原始 tar 与 .so 属 Tier 0 固件内容，不入公开库；公开证据只保留派生统计/哈希/字符串/结构。
- 原料自身摘要（app_audit.py 复算）：
  - 59 个文件、1,160,502 B = 根 13（含 manifest.json、app_icon.png、11 个 .js.bin）+ images/ 44 png + libs/ 2 so。
  - manifest.json 7,525 B，sha256 `c7a69f83116f525026ccb761105408ea073d56ef0225954e1fd7397e2ab72929`，md5 `3b8cc4080564a46aa3d94a17b2f35804`（与笔上 md5 一致）。
  - 两个 .so 是安装期改名后的构建（SONAME/RUNPATH/NEEDED 带 `_1041982827` 后缀与本 app libs 目录）：
    - libjsapi_entrance_exam_sprint_1041982827.so 299,104 B sha256 `f1ddda04917a6e80806a975afe3c684b7c5052bf985c381c8e6bcc1f2e2148e2`
    - libbusiness_entrance_exam_sprint_1041982827.so 306,960 B sha256 `b5debfd99d4044cff21a7b7994e20a983bd84df845077cfb96c0817a00017ce4`

## 2. 方法（脚本均以参数接路径，不含本机绝对路径）

| 步骤 | 脚本 | 产物 |
|---|---|---|
| manifest/cert/文件对账 | app_audit.py | app_audit.txt |
| QuickJS atom 表解析（11 个 .js.bin） | atom_tables.py | atom_tables.json |
| 依赖图（./、../ → 同包 .js.bin） | depgraph.py | depgraph.json |
| ELF64 解析（2 个 .so，纯标准库） | elf_dump.py | elf_report.json |
| .so .rodata 字符串（端点/SQL/标志位，脱敏） | strings_extract.py | so_strings_evidence.txt |
| JSAPI 词法使用面（core/secondary 词表） | jsapi_usage.py | jsapi_usage.txt |
| 钩子/宽字符 UI 串/图片引用/原生桥矩阵 | matrix.py | matrix.txt |
| 汇总计数 | finalize.py | stats.json |
| 笔上只读探针（ssh stdin 脚本） | device_probe.sh | device_probe.txt（recorded） |
| 服务器快照侧只读探测 | —（命令见文件头） | snapshot_probe.txt（recorded） |

复现（在导出的 app 根目录 `x/` 上；输出目录自选）：

```
python app_audit.py <x> > app_audit.txt
python atom_tables.py <x> atom_tables.json
python depgraph.py atom_tables.json depgraph.json
python elf_dump.py <x>/libs/libjsapi_entrance_exam_sprint_1041982827.so <x>/libs/libbusiness_entrance_exam_sprint_1041982827.so --json elf_report.json
python strings_extract.py <x>/libs/libjsapi_entrance_exam_sprint_1041982827.so <x>/libs/libbusiness_entrance_exam_sprint_1041982827.so so_strings_evidence.txt
python jsapi_usage.py atom_tables.json <evidence>/L4-01/core_members.tsv <evidence>/L5-00/jsapi_usage.json <evidence>/L4-02/raw/libjsapi_export_methods_classified.json jsapi_usage.txt
python matrix.py atom_tables.json <x> matrix.txt
python finalize.py <x> atom_tables.json depgraph.json elf_report.json stats.json
python make_manifest.py .
```

工具版本：本地 Python 3.12.14（纯标准库）；设备端 BusyBox sh / tar / md5sum / sqlite3。cwd 为仓库根或临时目录，与脚本参数无关。

## 3. 关键结论（详见卡片）

1. manifest 8 键；cert 57 条（.bin 11 + .png 44 + .so 2，size 合计 900,442 B）。已安装树 55/57 可对账且 55/55 一致（11 bin + 44 png）；2 条 .so 是原始路径 `libs/arm64-orange/lib*.so`（223,144 / 133,024 B），安装树已摊平改名为 `libs/lib*_1041982827.so`（306,960 / 299,104 B）→ 不是包损坏，与 L4-06 的安装期改名一致。
2. 11 个 .js.bin（171,826 B）、2,436 atom（宽字符 27）；依赖图 11 节点 / 19 条 require 边 / 6 个根（app + 5 页面）；12 条指向共享 UI 源文件（yd-dictpen-haasui）的未解析串 + 1 条 app.js `./` 残片。
3. 5 个页面：pages/home/index、pages/img/img、pages/detail/detail、pages/content/content、pages/clean/index；home 页 index.js.bin 内含 5 个自研子组件（SelectGrade/SelectTextbook/UpdateModel/BookContent/RequestNetwork），detail.js.bin 内含 Que*/Menu/SoundPlayButton 7 个组件，wifiManager 内含 4 个组件。另有共享模块 CloseToolButton/VerticalScroller/index-3244a59e(fl-richtext)/entranceExamSprintModule/wifiManager。
4. 原生桥：libjsapi 注册模块 `entranceExamSprint`、类 `JSEntranceExamSprintProxy`，共 22 个成员 = 16 异步方法 + 3 同步方法（bookConfig、readBookContent、notifyCleanUpFinish）+ 2 信号形态（onDownloadProgress 发送器；JS 侧信号名 downloadProgress / cleanUpFinish）+ initObserver + OnGCCollect。
5. libbusiness：SQLite 5 表（table_db_info/table_book/table_book_download/table_last_used_book/table_study_record），库路径串 `/database/entrance-exam-sprint.db`（设备实测 data/database/entrance-exam-sprint.db 73,728 B，表名/结构与 .so 一致）；3 个 API 路径（/front/dictpen/53app/{53bookConfig,bookSubject,newBookList}）+ prod/test 两个 ai-bookcenter 主机 + 1 个 CDN zip + 5 个 USE_* 开关；签名经 YHttpCommonParams::signParams 与 getAiBookCenterSignKey/Secretkey（值未取得）。
6. 跨应用：index.js.bin 有 `falcon://8080282263329158/userCenter`（个人中心服务）、`8080272425914438` + `/wifi`（设置），以及 `/unloggedPage`。

## 4. 脱敏

- .so 中疑似凭据/口令形态字面量：2 处（11 字符小写字母+数字、14 字符含符号）；只登记长度/字符集，不抄值。
- 构建机绝对路径已从所有输出剔除（strings_extract.py 按路径片段过滤）。
- 无完整设备 SN/用户标识/密钥/本机绝对路径；设备路径仅 /userdisk 等公开结构路径。
- 未读取用户数据内容；仅统计文件名类型数、目录结构与 DB schema。

## 5. 限制（深度 II）

- 未反编译 QuickJS 字节码；require 方向、调用点归属、参数语义均由 atom 共现【推断】。
- 未启动/操作小程序、未抓日志/抓包：生命周期钩子触发时序、native 调用次数、端点请求/响应、下载与解包流程均为静态推断。
- 安装期 .so 改名/重写规则（后缀 `_1041982827`、体积增大）沿用 L4-06 的方向，精确规则未证。
- 签名算法、加解密 zip 流程（encrypt_zipkey_type/encrypt_public_key 等字段）未反汇编，只有符号与字面量。
