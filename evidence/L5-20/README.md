# L5-20 HiEcho · 证据包（Tier 1 公开脱敏）

> 桶：L5-20 ｜ rubric A ｜ appid 8001712908385557 ｜ 预设包 2.8.10（与设备已安装一致）｜ snapshot SNAP-2026-12-15
> 所有路径为相对路径或设备运行时路径；E 编号 = sha256[:12]，见 `manifest.json`。

## 1. 原料

- 预设 .amr：`rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001712908385557.amr`（177,054,107 B，sha256 `a1c1df1f61c0…`；完整值见 srv_zip_inspect.out）。
- 解包目录 809 文件 / 179,027,372 B（在服务器临时工作目录解包，原始 .amr 与解包树未复制进仓库）。
- 设备已安装树（只读探针）：`/userdisk/secondary/miniapp/data/mini_app/pkg/8001712908385557/b/`（809 文件，57 js.bin，2.8.10；manifest.json md5 `7105ff4ad7af41ba96389efd886b22cf` 与预设一致）。

## 2. 脚本与复现

| 脚本 | 作用 | 复现 |
|---|---|---|
| `analyze_app.py` | manifest/cert 对账、57 个 js.bin 的 QuickJS atom 表、依赖图、pages、宽 atom、资源审计、关键词矩阵 | `python3 analyze_app.py <解包目录> evidence/L5-20` |
| `srv_zip_inspect.py` | 服务器只读读取 .amr 的 ZIP 结构/manifest/cert（不写盘） | 经 ssh stdin 交给 `python3 -`，输出见 `srv_zip_inspect.out` |
| `srv_unpack.py` | 服务器临时目录解包（仅工作目录，不入库） | 经 ssh stdin 交给 `python3 -` |
| `srv_elf_analyze.py` + `decode_elf_payload.js` | 把包内 2 个 .so 解到临时目录，readelf 2.42 + c++filt + strings；载荷经 base64 传回本地解码为 `elf_report.json` / `jsapi_methods.json` / `business_classes.json` / `so_strings_filtered.txt` | 见脚本头；临时目录已删除 |
| `srv_so_strings_probe.py` + `decode_str_payload.js` | .so URL/路径/协议关键词 → `so_strings_probe.json` | 同上 |
| `srv_so_ctx_probe.py` + `decode_str_payload.js` | 端点/URL 邻近 ±700B 字符串上下文 → `so_path_context.json` | 同上 |
| `srv_so_allstrings.py` + `decode_all.js` | 两个 .so 的可读字符串（去 mangled/build 行）→ `so_strings_all_*.txt` | 同上 |
| `post_stats.js` | 派生计数（页面入口占比、assets 引用、hiEcho 桥 atom 分布）→ `stats_extra.json` | `node post_stats.js`（__dirname） |
| `device_probe.sh` | 设备只读探针（ls/find/ps/maps/md5sum） | `ssh ... 'sh -s' < device_probe.sh`（输出 device_probe.txt） |
| `redact_evidence.js` | 证据脱敏（混合字母数字长串、@/# 令牌、构建路径行） | `node redact_evidence.js` |
| `make_manifest.js` | 生成 manifest（E 编号 = sha256[:12]；路径基于 __dirname） | `node make_manifest.js` |

## 3. 关键结论（详见 docs/L5-20-HiEcho.md）

- 预设 2.8.10：ZIP 809 成员、0 重复、全 deflate、成员日期全 2026-04-22；解包 809 文件 = 57 `.js.bin`（1,391,600 B）+ `images/` 743（724 PNG + 19 GIF，176,705,854 B）+ `assets/` 5（2 PNG 图标 + 3 MP3）+ 2 `.so`（413,552 B）+ manifest.json（103,830 B）+ app_icon.png（26,587 B）。
- manifest：appName=`Hi Echo`、version=`2.8.10`、appid=`8001712908385557`、quickjs=`{20200705,bigNum:false}`、meta=`{otaVersion:4.8.6}`；props 仅 supportUnInstall/addDesktop/Icons；addDesktop 15 键中仅 melon_platform、olive_platform 为 true；cert 807 条（size+md5），**807/807 一致**；不在 cert 的只有 manifest.json 与 app_icon.png。
- JS：57 个根级 `*.js.bin`，QuickJS atom 13,678 个（宽 atom 220 条 / 去重 121，分布 17 个模块）；require 图 57 节点 / **242** 边、0 悬空、19 个根（14 页面入口 + app.js.bin + 4 个独立组件模块 CommonExpression / Vocabulary / ApolloCommonExpression / ApolloVocabulary）、19 个出度 0 模块。
- 页面：`app.js.bin` pages 表 **14** 项（8 个基础 + 6 个 Apollo 变体），入口文件全部存在；另有 2 个共享组件路径（Vocabulary、CommonExpression）与 Apollo 变体（app.js atom 内）。
- 原生库（预设包 `libs/arm64-orange/`）：`libbusiness_hiecho.so` 309,160 B（dynsym 826 / 导出 666 = FUNC 510 + OBJECT 147 + SECTION 2 + NOTYPE 7 / UND 160 / NEEDED 66）、`libjsapi_hiecho.so` 104,392 B（dynsym 366 / 导出 224 = FUNC 175 + OBJECT 40 + SECTION 2 + NOTYPE 7 / UND 142 / NEEDED 67）；均 aarch64 ET_DYN、无 .symtab、RPATH 含构建路径（已脱敏）。
- JS 可见原生类：模块名 `hiEcho`（`hiEcho_module_init`、`registerCModuleLoader`、`custom_init_jsapis`）。`JSHiEchoProxy`：2 个 JS 可调方法 `requestData`（1,172 B）、`createMessageId`（132 B）+ 6 个其他 FUNC（initObserver 744、OnRequestDataResult 208、OnGCCollect 140、3 个析构）；`JSHttpProxy`（WEAK 共享）：`baseUrl`（296 B）、`httpBridge`（4,192 B + lambda 528）。plain 导出另有全局对象符号 secretKey/appId/url/keyId/testUrl/module（详见 docs §5）。
- libbusiness 实现面：`YHIECHO` 28 个符号（YHiEchoManager / YHiEchoManagerPrivate 的 requestData（3,084/1,904/56 B 多实例）、writeTTSAudio、clearTTSFiles、extract_sse_data、sseData/sseTmpData、writeTTSFileThread/clearTTSFilesThread 等）；`YDALBASEAPI` 16 个（httpSSE::v0::YHttpSSE::asyncSSE/clearCompletedTasks/reset、observer emit 实例等）。
- 端点多源：libbusiness 字符串 `https://dictpen-server.youdao.com` / `https://dictpen-server-test.youdao.com`，路径 `/teacherp/chat/ask/sse`、`/zhiyun/tts`，SSE 协议字段 text/event-stream、[DONE]、dictpen_show_text、dictpen_receive_done、tts_sentence、sse_failure_msg；libjsapi 字符串 `https://echo.youdao.com` / `https://echo-test.youdao.com`，HTTP 参数 method/timeout/POST/useCookies/osAppVersion/yduuid/keyfrom/abtest/userVoice 等。JS atom 侧 19 条 API 形态相对路径（/chat/topic/create|start|end|evaluate|voice/upload|report/get|report/get/more|report/list|suggest|recommend|teach/recommend，/user/setting/get|save，/role/list，/ielts/topic/list、/ielts/report/summary，/child/homepage，/child/user/setting/get|save；另 5 条非 API 形态：/index、/systemSelectionApollo、/unloggedPage、/wifi、/100）。
- 设备已安装（recorded）：b/ 809 文件、57 js.bin、manifest 与 app.js.bin 的 md5 与预设完全一致（同 2.8.10）；但 `libs/` 被改名放大为 `libbusiness_hiecho_1476917132.so` 443,352 B、`libjsapi_hiecho_1476917132.so` 222,880 B（预设 309,160 / 104,392）；data/ 为空；/usr/bin/miniapp pid 260，maps 中无 hiecho 段（当前未装载）。
- 安全观察：libjsapi 可读字符串含一个 32 字符混合字母数字硬编码凭据串（邻近 appid、`dictpen-virtual-human`、keyId/secretKey 符号），libbusiness 字符串含 @/# 形态的 key 值串与 `dictpen_keyid` 字段名；**本证据包已置 [REDACTED]，不导出**。

## 4. 脱敏处理

- JS atom：24+ 位 hex、20+ 位混合字母数字 atom 掩码。
- .so 字符串：含构建路径（data1/workspace/Orange_Package）的整行不导出；长随机凭据串与 @/# 令牌置 [REDACTED]；rpath 值不入库。
- 设备探针只记计数/大小/hash，不导出文件名列表，无 SN。
- 无本机绝对路径、无盘符路径（脚本用 __dirname / $env:TEMP）、无内网 IP。

## 5. 局限与未知

- 未反编译 QuickJS 字节码、未打开应用、未抓包：require 方向、桥调用语义、页面切换与生命周期时序均为 atom 共现/符号签名推断，**深度收在 II**。
- JS 侧 atom 仅见 `getHiEchoManager`（3 模块）、`createMessageId`（2 模块）、`baseUrl`/`httpBridge`（1 模块）；`requestData` 作为 atom 不在 TalkView/ApolloTalkView，native `JSHiEchoProxy::requestData` 的 JS 调用点未直接命中（未知）。
- `/teacherp/chat/ask/sse` 与 JS 侧 `/chat/topic/*` 的调用先后、SSE 消息字段与页面状态的映射未反编译确认。
- Apollo 变体与基础页面并存（两套 TalkView/ReportDetailPage/IELTSDetail），运行时按何条件选择未确认（manifest addDesktop 中 apollo_platform=false）。
- 设备已安装 .so 改名/放大的生成机制与 C-044–C-050 同型，未裁定。
