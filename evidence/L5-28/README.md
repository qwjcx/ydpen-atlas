# evidence/L5-28 — 英语同步学（appid 8080212335092787）证据包

rubric A（应用/UI）· 快照 SNAP-2026-12-15 · Tier 1 公开脱敏 · 生成 2026-12-16

## 1. 原料与边界

- 主原料：服务器只读解包树里的**预设 amr 包** `rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080212335092787.amr`
  （14,229,799 B，sha256 `20227bd6586d0db819d08f66ffdd63db942d953abb23856becedbaff9587e488`；`inventory.json` 记录一致）。ZIP 808 成员 = 113 个 `.js.bin` + 692 张 `.png` + 2 个 `.so` + `manifest.json`。
- 解包树（Tier 0）不随证据包发布：`vault_evidence_raw/L5-28/raw/`（amr + pkg）。需要复现时用 `fetch_amr.sh` 取回并解包到私有目录（默认解析到仓库外的 `vault_evidence_raw/L5-28/raw/`，也可用 `PKG_RAW` 指定）。
- 只读设备探针：笔上已安装树 `/userdisk/secondary/miniapp/data/mini_app/pkg/8080212335092787/`（`a/` 808 文件 + `data/TextBook/database/textbook.db` 290,816 B）。探针只做 ls/find/stat/md5sum/sha256sum/du/ps/grep/maps，**未写设备、未开小程序、未抓包**。
- 安装态核对：`a/` 808 文件与 amr 808 成员逐路径对齐后 **806 个 md5 相同**；仅 2 个 `.so` 被安装期摊平改名（`libs/arm64-orange/libX.so` → `libs/libX_1467528192.so`，体积增大），manifest.json md5 两侧一致（`64dfd817…`）。
- 本证据目录内无原始二进制（Tier 0 原料在 `vault_evidence_raw/L5-28/raw/`）；脚本一律通过 `HERE = os.path.dirname(os.path.abspath(__file__))` 定位自身目录，环境变量 `PKG_RAW` 指向私有解包树。

## 2. 复现步骤

```
# 1) 取回预设 amr 并解包到私有目录（Tier 0，不入库）
SERVER=<server-host> SSH_PORT=<port> SSH_KEY=<ssh-key> sh fetch_amr.sh
#    随后设环境变量 PKG_RAW=<解包目录>/raw/pkg

python3 parse_atoms.py            # -> atom_tables.json (113 模块 24532 atom / 宽 617)
python3 scrub_atoms.py atom_tables.json   # 凭据形态 atom 掩码（本包 0 命中）
python3 build_depgraph.py         # -> depgraph.json (113 节点 / 696 边 / 27 根)
python3 elf_scan.py               # -> elf_report.json (两个 .so 的 ELF/符号全表)
python3 so_strings.py             # -> so_strings.txt, so_endpoints.json
python3 build_evidence.py         # -> app_audit.txt, img_audit.json, ui_strings.json, hook_matrix.json, kw_matrix.txt, pages.json, stats.json
python3 build_tables.py           # -> jsapi_methods.json, bridge_table.json, constant_appids.json, nav_targets.json
# 设备侧只读探针（recorded，重放需笔在线）：
#   ssh -i <key> -p <port> root@<pen-ip> 'sh -s' < probe_tree.sh > <私有目录>/device_probe_raw.txt
python3 installed_compare.py <私有目录>/device_probe_raw.txt   # -> installed_compare.txt, device_probe.txt
python3 make_manifest.py          # -> manifest.json
```

工具：Python 3 标准库（zipfile/json/re/struct/hashlib）。无第三方依赖、无反编译、未执行字节码。

## 3. 输出文件（关键 E 编号；完整 30 条见 manifest.json）

| 文件 | E 编号 | 说明 |
|---|---|---|
| app_audit.txt | E-a026f458daaf | manifest/cert/清单对账（808 文件、cert 806/806、未认证 2） |
| stats.json | E-4f54c9bd512e | 汇总计数与 sha256 |
| atom_tables.json | E-fae9b72b6d09 | 113 个 js.bin 的 QuickJS atom 表（24,532 atom，宽 617） |
| depgraph.json | E-855b8329091e | require 图 113 节点 / 696 边 / 27 根 / 0 悬空 |
| pages.json | E-ece275d55032 | app.js.bin pages 表 25 条路由 |
| elf_report.json | E-7102812e3701 | 两个 .so 的 ELF64 解析：头/section/NEEDED/dynsym 全表/JSTextbookProxy 68 成员/导入导出（RPATH 剔除） |
| jsapi_methods.json | E-c1758cab3349 | JSTextbookProxy 68 方法 → JS atom 命中模块；模块初始化导出 |
| bridge_table.json | E-11bb8e5c193f | textbookManager 包装模块 atom；getTextbookManager/textbook/$service_proxy 模块清单 |
| so_endpoints.json | E-7ff1057ddc7e | 域名/URL/API 路径/SQL 表名/JS 路径字面量 |
| so_strings.txt | E-9380ca9edcc0 | 两个 .so 的关键词过滤可读串（构建路径行已剔除） |
| ui_strings.json | E-f4023d8cabea | 50 个模块 617 条宽字符 atom |
| hook_matrix.json | E-a2a51f77016b | 生命周期/框架 atom → 模块矩阵 |
| kw_matrix.txt | E-f881a9dc8f16 | 关键词→模块矩阵 |
| img_audit.json | E-c07c086fd932 | 667 张 images/*.png + 24 张 assets + 图标对账 |
| constant_appids.json | E-16ca038decae | Constant 表 87 组 appid+名称 对 |
| nav_targets.json | E-e5c55997c963 | falcon:// 与 navTo/launchMode 的模块上下文 |
| installed_compare.txt | E-5562ba2e5973 | 已安装 a/ vs amr：806 相同 / 2 个 .so 改名替换 |
| device_probe.txt | E-8fa2480dd4ee | recorded：设备只读探针 + a/ 全量 md5 列表 |
| README.md | 见 manifest | 本文件 |
| fetch_amr.sh / parse_atoms.py / scrub_atoms.py / build_depgraph.py / elf_scan.py / so_strings.py / build_evidence.py / build_tables.py / installed_compare.py / probe_tree.sh / make_manifest.py | 见 manifest | 复现/探针脚本 |

## 4. 关键数字

- amr 14,229,799 B；ZIP 808 成员；解包 808 文件 18,201,092 B（bin 113/3,142,330 B，png 692/13,558,561 B，so 2/1,397,568 B，json 1/102,633 B）。
- 目录：根 114（112 js.bin + manifest.json + app_icon.png）、assets 24、images 667、libs 2、providers 1。
- manifest：appName `英语同步学`、version `2.8.10`、appid `8080212335092787`、icon `app_icon.png`、quickjs `20200705`/bigNum=false、meta.otaVersion `4.8.6`、supportUnInstall=true、supportCleanUp=true、addDesktop 8 键（5 true：coco/almond/x3s/y06/y05；3 false：apollo/hermes/hermes_plus）、Icons 9 键（8 个不同文件）；顶层 8 键，无 permissions/sign/signature。
- cert：dict 806 条 {size, md5}，**806/806 一致**；未覆盖 2 文件（app_icon.png、manifest.json）；cert size 合计 18,086,932。
- JS：113 模块 / 24,532 atom（宽 617，分布 50 模块）/ require 边 696 / 根 27（= 25 页面入口 + app + providers/mediaPlayerListProvider）/ 悬空 0。
- 图片：`images/*.png` 667 张（13,242,665 B），静态引用 666 张（0 缺失、1 未引用 `images/471e9e07194dcb13f685f3a3f7453712.png`）；`assets/**/*.png` 24 张（304,369 B：9→8 张应用图标 + y03/y05 各 8 张 preview/review）；根目录 `app_icon.png` 11,527 B。
- 原生库（包内）：`libjsapi_textbook.so` 518,040 B，dynsym 1352 / 导出 1176（FUNC 870）/ 导入 175 / NEEDED 67 / JS 类 1 个（JSTextbookProxy 68 成员：27 个 on* 回调 + 41 个其余，含 OnGCCollect、initObserver）；`libbusiness_textbook.so` 879,528 B，dynsym 1789 / 导出 1506（FUNC 1249）/ 导入 282 / NEEDED 66 / JS 类 0。两者 `.symtab` 空（已 strip），SONAME 为自身文件名。
- 端点：`libbusiness` 含 prod `https://aitextbook.youdao.com/` 与 test `https://textbook-server-test.youdao.com/`；12 条 `front/...` API 路径（7 条 info、3 条 order 含 wxNative/aliNative/price0Pay/checkStatus、1 条 refresh/check）；SQLite 6 表（table_grade/table_book/table_block/table_state/table_last_listen/table_score）。
- 设备安装态：`a/` 808 文件 18,948,724 B；两个 .so 为 `libbusiness_textbook_1467528192.so`（1,114,680 B）与 `libjsapi_textbook_1467528192.so`（891,256 B）；miniapp pid 260，`/proc/<pid>/maps` 中 textbook 命中 0 行（应用未打开）；`data/TextBook/database/textbook.db` 290,816 B。

## 5. 脱敏

- 凭据形态 atom 扫描 0 命中（`scrub_atoms.py`）；`.so` 字符串里未出现 keyid 值或 32+ hex 凭据串。
- `.so` 的 DT_RPATH（厂商构建路径）整段不写入证据，仅记 `rpath_segments=14`；含构建路径的字符串行在 `so_strings.py` 中剔除。
- 设备 IP 不写入；本机绝对路径不写入（脚本用 `__file__`/`$0` 与 `PKG_RAW` 环境变量）。
- `data/` 只记文件大小与表名/字符串，不收录用户数据内容；`.db` 原始文件不在证据目录。

## 6. 限制

- 未反编译 QuickJS 字节码：调用链/参数语义为 atom 共现【推断】（依赖图/钩子/路由/桥调用点为静态确证；运行时顺序未验证）。
- 未受控打开小程序、未抓包、未取运行日志：`device_probe.txt` 只证明安装态文件一致与 miniapp 进程在跑（textbook maps 命中 0）。
- 签名算法、请求字段 schema、错误码分支未还原（无反汇编）。
