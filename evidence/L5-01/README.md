# L5-01 网易云音乐 — 证据包说明（Tier 1，公开脱敏）

appid `8001649731775833` · appName 网易云音乐 · version 2.8.10 · rubric A · snapshot SNAP-2026-12-15。

## 1. 原料与口径

- 对象是**已安装树**（笔上 `/userdisk/secondary/miniapp/data/mini_app/pkg/8001649731775833/a/`），不是预设 `.amr`：该 appid 不在 rootfs_x 的 39 个 preset `.amr` 中（L4-06 §7.1 已列『仅 dump 有』）。
- 解包树由 `fetch_a.sh` 经只读 ssh（stdin 脚本）取得：设备端 `tar -cf - a | base64`，本地解码解 tar 到 `raw/a/`。395 文件 / 9,715,755 B。
- 口径：字节数 = 逐文件 size 求和；md5/sha256 复算自本地解包文件，并与设备 `md5sum` 抽核对一致。
- 所有路径以 `evidence/L5-01/` 为基准；不记录本机绝对路径、不记录设备 IP/SN/主机名、不抄录用户内容文件名（data/ 只记计数与结构）。

## 2. 复现步骤

1. `raw/a/` 还原：本地 `ssh <pen> sh -s < fetch_a.sh > a.tar.b64`（脚本内经 stdin 执行 `tar -cf - -C <pkg>/ a | base64`），base64 解码为 `a.tar`，`tar -xf a.tar` 得 `raw/a/`。
2. `python parse_atoms.py` → `atom_tables.json`（119 个 js.bin，QuickJS 字节码 atom 表：LEB 计数 + 每条 header/长度/UTF-16LE 或 UTF-8；version 字段恒为 1）。
3. `python build_depgraph.py` → `depgraph.json`（把 `^\.{1,2}/.*\.js$` atom 以 `+ '.bin'` 解析到同包文件；119 节点 / 755 边 / 24 根 / 0 悬空）。
4. `python build_evidence.py` → `app_audit.txt`、`elf_report.json`、`so_endpoints.json`、`kw_matrix.txt`、`stats.json`（ELF 解析器为自带 `elf_scan.py`，不依赖 pyelftools）。
5. `python img_audit.py` → `img_audit.json`（png 引用对账）。
6. `python make_manifest.py` → `manifest.json`（E-<sha256[:12]> → 文件 → 字节 → 描述）。
7. 设备探针：`probe_tree.sh`、`probe_live.sh`（只读）产出 `device_probe.txt`；`runtime_logs.txt` 为设备既有日志摘录（脱敏）。

脚本全部用 `os.path.dirname(os.path.abspath(__file__))` 定位自身目录；不硬编码本机路径。

## 3. 文件清单

| 文件 | 说明 |
|---|---|
| `atom_tables.json` | 119 模块 atom 表（27,773 atom；宽字符 429，分布 52 模块） |
| `depgraph.json` | require 图（节点/边/入度/出度/根/逐模块边表） |
| `elf_report.json` | 两个 .so 的 ELF 全量：头/section/DT_NEEDED/dynsym 全表/JS 类方法 |
| `app_audit.txt` | manifest/cert/盘上文件 对账（size+md5） |
| `so_endpoints.json` | .so 可读字符串里提取的 URL / /music/yun API 路径 / websocket 串 / 协议键（已去构建路径） |
| `kw_matrix.txt` | 关键词 → JS 模块矩阵 |
| `ui_strings.json` | 429 条宽字符 UI 文案（中文），按模块 |
| `img_audit.json` | 242 个被引用图片 vs 273 个盘上 png |
| `stats.json` | 本桶计数汇总（见 §4） |
| `device_probe.txt` | 只读设备探针（安装树/data/进程/日志命中计数） |
| `runtime_logs.txt` | 设备既有日志脱敏摘录（2026-12-14 cloudmusic 播放链） |
| `README.md` | 本文件 |

## 4. 主要计数（复算自 stats.json）

- a/ 395 文件 / 9,715,755 B：js.bin 119（4,035,293 B）、png 273、so 2、manifest.json 1。
- atoms 27,773（全体并集去重 6,290）；宽字符 429 / 52 模块；字节码头 version=1（全部 119）。
- 依赖图 119 节点 / 755 边 / 24 根（入度 0）/ 0 未解析；入度 Top：globalManager 30、Constant 29、CommonUtils 28、MusicManager 28、VerticalScroller 28。
- cert 393 条（bin 119 + png 272 + so 2，声明 size 合计 8,796,944）；盘上逐条重算一致 391，2 条 .so 路径/大小不一致（安装期为摊平改名），manifest.json + 4 张资产图标 + 2 个摊平 .so 不在 cert。
- libjsapi_cloudmusic_601418936.so：1,430,976 B，sha256 79cd0d70e823…，dynsym 2,177（定义 1,936 / 未定义 241），DT_NEEDED 67；JS*Proxy 4 类 200 个成员符号（75+73+46+6）。
- libbusiness_cloudmusic_601418936.so：1,556,304 B，sha256 4f2377a6cc8b…，dynsym 2,154（定义 1,956 / 未定义 198），DT_NEEDED 66；无 JS*Proxy 类。
- 网络：base URL 2 个（prod/test 各一），`/music/yun/*` API 路径 42 条；HTTP 由 native（cpr/libcurl）发出，JS 层无 URL atom。

## 5. 保密与边界

- 不含凭据：JS atom 与 .so 可读字符串均未命中 secret/appkey/token 类常量；不含完整 SN、私钥、设备 IP。
- .so 内构建路径、源码路径已从 so_endpoints.json 中剔除；本包不收录原始固件/app 二进制（raw/ 在核对后移除，只留派生证据与哈希）。
- 仅静态解剖 + 设备只读探针（Tier 0 原件不外发）；未反编译字节码、未抓包、未受控启动 app。
