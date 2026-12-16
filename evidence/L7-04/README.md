# L7-04 证据包说明（协议细节，rubric E）

- 快照：SNAP-2026-12-15（服务器 rootfs_x 解包树，只读 SSH）。
- 输入：27 个对象（元数据见 01_inputs.txt）——YDAL 平台库（libyddal_business_core/business/base/base_core/base_ipc、libyddal_common_soundrecord/soundplayer/resourcemanager、libyasr2）、jsapi 共享库（libjsapi_export_core、secondary libjsapi_export）、ota 系（ota_mgr、ota_download、update_engine、check_ota_version、check_ota_space、libydhal_ota、libdmgr.so.1）、ubus 垫片（libydubus_sender/center）、8 个预设 .amr 内的 libbusiness_*.so（hiecho、littlep、parentcontrol、universal_scan、photograph_reading、ai_camera、record、appstore），以及补充扫描的 SoundRecord/SoundPlayer/libyasr2。
- 方法：纯静态。
  1. 可打印 ASCII 串（>=4）扫描 + 协议关键词分组（scan_proto.py / scan_asr.py）；
  2. 指定文件偏移区间的全串上下文转储（ctx_dump.py / ctx_dump_apps.py；zip 成员在内存中读取，不落盘到目标树）；
  3. 动态符号筛选（pyelftools 0.33）；
  4. AArch64 反汇编摘要（capstone 5.0.7）：只输出函数内引用的字符串字面量、经 .plt/GOT 解析的调用名、关键常量（disasm_signs.py）。
  未联网、未抓包、未执行目标代码、未写入设备或快照树。
- 脱敏：凭据形态串一律置为 <REDACTED-CRED len=N>／<REDACTED>；key= 值置 <REDACTED>；构建路径置 <BUILD_PATH>；SN 不落盘；脚本不写本机或服务器绝对路径（ROOTFS_X 由环境变量给出）。未脱敏原始串扫描输出属 Tier 0，已移入私有 vault，不在 evidence/。
- 文件：
  - 01_inputs.txt：输入清单（字节、sha256、字符串数）。
  - 02_endpoints.txt：URL/WS 端点与 API 路径（按字符串原样）。
  - 03_http_common_sign.txt：YHttpCommonParams 公共参数池、UniversalScan GetCommonParams、签名/查询模板、httpBridge 入参池、应用级签名字面量、头部字段。
  - 04_sse.txt：SSE 客户端（YHttpSSE）与 littlep/hiecho 解析、事件名、字段名。
  - 05_websocket.txt：WebSocket 基座（websocketpp 0.8.2）、device_socket 心跳/消息字段、scanner WS 握手模板与字段。
  - 06_tts_asr.txt：流式 TTS（openapi/stream_tts、wrapper /ws/tts、/zhiyun/tts）与 6 套在线 ASR 通道（openapi stream_shortasropenapi / stream_asropenapi / stream_speech_trans / stream_lipo、chat /ws/chat、wrapper /ws/asr /ws/speech）+ asrapi HTTP。
  - 07_ota.txt：ADUPS libdmgr 端点、ota_mgr/ota_download 控制字与 update_engine misc 子命令/版本块。
  - 08_ubus_shm.txt：ydubus_sender 31 主题、ydubus_center 4 个 uevent 主题、发送模板、YShmSync/YShmAsync、0 字节键文件与信号量命名、MsgType_Tts、ota_mgr shm 路径。
  - 09_disasm_signs.txt：YZhiyunSign::truncate/signOpenApiParams/initialRequestObj 与 YPARENTCONTROLCOMMON::PayloadSignParams/getHardwarePushSignKey/getHardwarePushSignSecretkey 的字面量+调用摘要。
  - 10_symbols.txt：协议相关动态符号名。
  - 11_error_branches.txt：错误字段与错误分支串（协议相关子集）。
- 复现（在装有 pyelftools+capstone 的 Linux 上；ROOTFS_X 指向 rootfs_x 解包目录）：
  export ROOTFS_X=<rootfs_x 解包目录>
  python3 scan_proto.py > raw_scan.out
  python3 scan_asr.py > raw_scan_asr.out
  python3 ctx_dump.py > raw_ctx.out
  python3 ctx_dump_apps.py > raw_ctx_apps.out
  python3 disasm_signs.py > raw_disasm_signs.out
  python3 derive_evidence.py <RAW_DIR>   # 由上述 raw 派生 01..11（脱敏）
  python3 make_manifest.py               # 重算 sha256 → E-<sha256[:12]> 并写 manifest.json
- 口径：偏移为文件偏移（zip 成员为成员内偏移）；E 编号 = 本目录文件 sha256 前 12 位（样式 E-<12hex>），由 manifest.json 给出。签名算法仅作描述式记录，不提供可用密钥或可执行签名实现。
- 限制：无运行期抓包/服务端响应/真实 WS 帧；错误码数值映射未在库内找到枚举表；若干签名源串（fanyi salt/sign、asrapi/stream_live 系 sign）未反汇编到寄存器级数据流，卡片中标为推断/未知。
