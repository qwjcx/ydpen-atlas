# L5-19 小P老师 · 证据包（Tier 1 公开脱敏）

> 桶：L5-19 ｜ rubric A ｜ appid 8001707294117702 ｜ 预设包 2.8.10 ｜ 设备已安装 2.8.11 ｜ snapshot SNAP-2026-12-15
> 所有路径为相对路径或设备运行时路径；E 编号 = sha256[:12]，见 `manifest.json`。

## 1. 原料

- 预设 .amr：`rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001707294117702.amr`（82,771,797 B，sha256 `e5a9686659f4f553b9454eeffc85bd729a5ba78645385d23b844bf4c8dc883fe`）。
- 设备已安装树（只读探针）：`/userdisk/secondary/miniapp/data/mini_app/pkg/8001707294117702/b/`（2.8.11，manifest md5 `9fcb2a9f9a1c2dd32d28b86d2889d6d0`）。
- 分析在临时工作目录解包（`$TEMP/w6-l519`），原始 .amr 与解包目录未复制进仓库。

## 2. 脚本与复现

| 脚本 | 作用 | 复现 |
|---|---|---|
| `analyze_app.py` | manifest/cert 对账、168 个 js.bin 的 QuickJS atom 表、依赖图、pages、宽 atom、资源审计、关键词矩阵 | `python3 analyze_app.py <解包目录> evidence/L5-19` |
| `srv_zip_inspect.py` | 在服务器只读读取 .amr 的 ZIP 结构与 manifest（无写操作） | `ssh <server> "python3 -" < srv_zip_inspect.py`（输出见 `srv_zip_inspect.out`） |
| `srv_elf_analyze.py` + `decode_elf_payload.py` | 服务器上把包内 2 个 .so 解到临时目录，readelf 2.42 + c++filt + strings；JSON 经 base64 传回后解码为 `elf_report.json` / `jsapi_methods.json` / `business_classes.json` / `so_strings_filtered.txt` | 先跑 srv 脚本取 base64 存 `srv_elf_payload.b64`，再 `python3 decode_elf_payload.py evidence/L5-19`（临时文件已删） |
| `srv_so_strings_probe.py` + `decode_str_payload.py` | .so 内 URL/路径/协议字段字符串（过滤构建路径）→ `so_strings_probe.json` | 同上 |
| `srv_so_ctx_probe.py` + `decode_ctx_payload.py` | 端点路径邻近字符串上下文（offsets ±900 B）→ `so_path_context.json` | 同上 |
| `elf_lite.py` | 纯 Python ELF64 解析（section/dynamic/dynsym，无需 readelf） | `python3 elf_lite.py <a.so> <out.json>` |
| `compare_manifests.py` | 设备 2.8.11 manifest vs 预设 2.8.10 manifest（cert 增删改） | 需先在临时目录放 `device_manifest.json` 与 `unpacked/manifest.json`（均来自只读采集） |
| `compare_inst_elf.py` / `installed_vs_preset.py` | 预设 .so vs 设备 .so（大小、符号集、NEEDED、SONAME、RPATH/RUNPATH） | `python3 installed_vs_preset.py` |
| `device_probe_phase1.sh` / `device_probe_phase2.sh` | 设备只读探针（ls/find/ps/maps/md5sum/sha256sum/base64 取回 3 个文件） | `ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < device_probe_phase1.sh` |
| `redact_evidence.py` | 证据脱敏（凭据 atom 掩码、构建路径字符串剔除、SN 文件名剔除、凭据模式替换） | `python3 redact_evidence.py evidence/L5-19` |
| `make_manifest.js` | 生成本 manifest（E 编号 = sha256[:12]；路径基于 `__dirname`） | `node make_manifest.js` |
| `asset_breakdown.py` | 资源分布重算（top/ext 计数与 assets 子目录） | `python3 asset_breakdown.py <解包目录> evidence/L5-19/asset_breakdown.txt` |

## 3. 关键结论（详见 docs/L5-19-小P老师.md）

- 预设 2.8.10：ZIP 2,627 成员、0 重复；解包 2,627 文件 = 168 `*.js.bin` + 1,970 `images/` + 485 `assets/` + 2 `.so` + manifest.json + app_icon.png；cert 2,625 条（size+md5），**2,625/2,625 一致**；不在 cert 的仅 manifest.json 与 app_icon.png。
- JS：168 个 `*.js.bin`（全部位于根目录），QuickJS atom 表 34,610 atom（宽 1,194 条 / 去重 1,049，分布于 77 个模块）；require 图 168 节点 / **849** 条边、0 悬空、17 个根（16 页面入口 + app.js.bin）、73 个出度 0 模块。
- 页面：`app.js.bin` pages 表 **16** 项，16 个入口文件全部存在。
- 原生库：`libbusiness_littlep.so`（945,072 B，dynsym 2,171，导出 1,886 = FUNC 1,480 + OBJECT 397 + 其他 9，UND 285，NEEDED 66）与 `libjsapi_littlep.so`（116,632 B，dynsym 394，导出 274 = FUNC 204 + OBJECT 61 + 其他 9，UND 120，NEEDED 67）；均为 aarch64 ET_DYN、已 strip、RPATH 含构建路径（已脱敏）、无 RUNPATH。
- JS 可见原生类 **1 个**：`JSLittlePProxy`（模块名 `littleP`，`littleP_module_init`，`custom_init_jsapis`）：4 个 JS 可调方法（`requestData` 1,172 B、`uploadImageFile` 440 B、`createMessageId` 132 B、`baseUrl` 388 B）+ 11 个内部/回调/构造析构符号（`initObserver`、`OnRequestDataResult`、`OnScanStatusResult`、`onUploadSuccess`、`onUploadFailed`、`OnGCCollect` 等）。
- libbusiness 实现面：`YLITTLEP` 命名空间（`YLittlePManager` / `YLittlePManagerPrivate` / `YImageStitcher` / `YVideoTutorDownloadManager` / `httpSSE::v0::YHttpSSE` 等）154 个导出 FUNC；其余多为 std/nlohmann/rapidjson/cpr 模板实例。
- .so 字符串端点：基址 `https://dictpen-server.youdao.com`（prod）与 `https://dictpen-server-test.youdao.com`（test）；路径 7 条：`/teacherp/chat/ask/sse`、`/teacherp/correct/chat/ask/sse`、`/teacherp/game/chat/ask/sse`、`/teacherp/rolePlay/chat/ask/sse`、`/teacherp/video/tutor/chat/ask/sse`、`/teacherp/video/tutor/result`、`/zhiyun/tts`（另有 `/userdisk/uresource/localdict/dictpen-svg-strokesV2.dat`）。
- JS 侧协议：经 `getLittlePManager()` 取 `littleP` 代理，`requestData` 发起 SSE 任务、`onRequestDataResult` 回传；`messageScene` 取值含 `chatAsk`、`chatAskCorrect`、`quizAsk`、`quizTest`、`quizSummary`、`getDictResult`、`zhiyunTTS`、`videoChatAsk`、`dayiPracticePhoto/Scan/ScanStitch/RaiseHandAsk` 等（atom 证据，非运行时）。
- 设备已安装 2.8.11：manifest cert 2,627 条（+2），b/ 树 2,629 文件 = 2,627 cert + manifest.json + app_icon.png；与 2.8.10 相比 20 新增 / 18 移除 / 8 变更（含 app.js.bin、index.js.bin、4 个页面模块、2 个 .so），新增 `ThinkingProcessCard-*.js.bin`。
- 设备 `.so` 改名并放大：`libbusiness_littlep_974791622.so` 1,323,312 B（+378,240）、`libjsapi_littlep_974791622.so` 229,184 B（+112,552）；SONAME 带后缀、RPATH→RUNPATH、`.dynstr`/`.hash` 移至段表末尾；导出/导入符号名集合与预设一致（`JSLittlePProxy` 15 符号同名同 size），`jsapi_dump` 副本与已安装 libjsapi 同 sha256。
- 安全观察：`index-bedd6193.js.bin` 的 atom 与 `libbusiness_littlep.so` 字符串中均出现 `dictpen_keyid` / `secretKey` 字段与硬编码凭据值（**本证据包已掩码/剔除，不导出**）；`.so` 中另有 `ydstitch_enable_little_p` / `ydstitch_disable_little_p` 与 `youdao_console_run` 字符串。
- 设备只读探针（recorded）：`/usr/bin/miniapp` pid 222 的 maps 已映射本应用两个 .so；`data/` 下 camera 723 文件（78M，文件名含 SN → 已从证据剔除）、ocr_images 0、spliced_images 0、sharedpreferences 1（preferences.json 52 B）。

## 4. 脱敏处理

- JS atom 表：24+ 位 hex、20+ 位混合字母数字 atom 掩码；`dictpen_keyid`/`secretKey` 前导值 atom 置 `[REDACTED]`。
- `.so` 字符串：按构建路径标记过滤，不导出任何含构建机路径的行（实际路径不入库）；RPATH/RUNPATH 实际值在 `*_elf.json` 中替换为 `<build-path-redacted>`。
- 设备探针：含完整 SN 的相机文件名行已整行删除；文档中用 `MEB0…` 占位。
- 凭据值：以通用模式（含 `@` 与 `#` 的长 token）全量替换为 `[REDACTED]`。
- 无本机绝对路径、无 Windows 盘符路径（脚本用 `__dirname` / `$env:TEMP`）、无内网 IP。

## 5. 局限与未知

- 未反编译 QuickJS 字节码、未打开应用、未抓包：require 方向、桥调用语义、页面切换与生命周期时序均为 atom 共现/符号签名推断，**深度收在 II**。
- 端点路径与 `messageScene` 的对应关系未在字符串中直接给出（按命名与上下文推断）。
- 设备 .so 被放大/改名的生成机制（安装期 processArchLibs 重排 vs jsapi_dump 注入）未裁定。
- `baseUrl` 方法的返回规则、`openapi.youdao.com` 的实际调用方未确认。
- 2.8.11 设备侧 168 个 js.bin 未逐个解析（只比对了 manifest cert），其新增/变更模块的 atom 内容未展开。

