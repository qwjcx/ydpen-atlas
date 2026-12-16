---
id: X-02
layer: X
title: OTA更新安装
rubric: F
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: OTA 更新安装全链：设置/JS OTA 到 yd_ota_mgr.control、ota_mgr 状态机、ADUPS 检查/下载、ota_download 安装、update_engine/misc、U-Boot A/B 槽位与回退（静态 SNAP-2026-12-15 + 2026-12-16 只读运行窗口）
owner: w9
reviewer: ""
evidence: evidence/X-02/manifest.json
unknowns:
  - "未实测 OTA 成功路径：无可用更新包，4 次 checkVersion 均无新版本；下载/分段校验/安装/重启切槽/回退均为静态重建"
  - "yd_ota_mgr.control 各动作的请求 JSON 字段集（除 action/status/process_id 外）未逐项抓包，只有响应结构与部分实测消息"
  - "ota_mgr 动作表 start_inst（id 8）在派发表中直接返回，真实安装触发点（下载完成回调或 ota_download 内）未运行确认"
  - "dmgr_check_version 非 0 错误码到 status 的映射分支未实跑；status 数值仅确认 -2/-1/-4/0/2/3 的来源"
  - "ADUPS 请求 sign 字段的算法（create_signature_data）与 token 生成规则未反汇编到寄存器级；服务端是否强制验签未知"
  - "OTA 包/补丁签名验证：update_engine 仅导入 MD5_*，无 RSA/ECDSA/SHA/EVP 验证导入，并含 md5 : not support sign image.；libdmgr 的 OpenSSL 是否用于包签名未知"
  - "下载阶段 URL/传输策略未实测：checkVersion 实测为明文 HTTP:80；下载是否 HTTPS、libcurl 是否校验证书未知"
  - "AVB/FIT sha256,rsa2048 签名在 U-Boot 是否强制校验、secure boot 状态未知（承 L1-03）"
  - "ota_shm_data 0x1c/0x2c/0x50..0x68 记录的四个字符串指针语义未逐字段验证（由 0x556c 写入布局反推）"
  - "ota_download 内部完整安装次序（update_engine/hpatchz/rkupdate/os_check_install_md5.sh）与失败回滚未运行观测"
  - "降级保护未证实：版本比较为字符串与硬编码常量分支；misc 无防回滚计数证据"
  - "/tmp/ota_boot 的写入者未定位（仅见 switchPartition 二进制引用 /tmp/ota_boot 字面量）"
  - "ota.log 原文含 productSecret（已在公开证据脱敏为 <REDACTED-CRED len=32>，原始件仅存私有 vault）；轮换与日志权限整改未实施"
updated_at: 2026-12-16
---

# X-02 OTA更新安装

> 快照：SNAP-2026-12-15（rootfs_x 只读解包树）。运行窗口：2026-12-16 14:25 CST 一次只读 SSH 探针（设备 uptime 22603.27 s）与既有 /userdata/applog/ota.log 的脱敏摘录。
> 文内 E 编号均可由 [manifest](../evidence/X-02/manifest.json) 解析；跨桶引用 L1-03/L7-04/L2-07/L2-04 的 E 编号见 `8。
> 置信标注：**【确证】** = 快照字节/哈希/反汇编或记录条件下的只读运行输出直接支持；**【推断】** = 由确证事实推导但未直接观测；**【未知】** = 本桶未确认。深度按 SPEC `2 收口为 **II**：未获得更新包，未实跑下载/安装/切槽/回退/故障注入。

## 0. 结论速览

1. **OTA 是「常驻 ota_mgr + 一次性 ota_download + update_engine + U-Boot A/B」的四段链。** 正常系统由 S50launcher/guardian_run 拉起 runOtaMgr→ota_mgr（root，活体 PID 1157）；ota_mgr 通过 ubus 主题 `yd_ota_mgr.control` 收控制 JSON，下载完成后把 /tmp/install_ota/ota_download 以 ab_update 或 recovery 参数拉起，再由 ota_download 调 /tmp/install_ota/update_engine 写 misc/分区并重启，U-Boot 侧走 boot_fit→boot_android→tries 递减→reboot_recovery（承 [L1-03](./L1-03-A-B与recovery.md)）。【确证】（E-ab270359878f、E-530503eb1f94、E-e37d50ce8648、E-196f4d58675c）
2. **控制动作表恰为 15 项（id 0–13、15；id 14 缺失），不是 20 个动作。** 表在 ota_mgr .data VA 0x1b0c0（16 槽含零终止），动作名为 init/uninit/chk_ver/can_chk/start_dl/can_dl/pause_dl/get_dl_prog/start_inst/get_inst_prog/get_ver_info/get_pkg_status/set_dl_status/get_dl_status/down_resp_can_dl；0x6d28 为 ubus 分发器，0x57c4 为响应构造器（cJSON→ydubus_sender_send_event 事件 id 61），0x6b20 为状态通知（事件 id 62，action id=5 时带 process_id）。【确证】（E-a179ea30baf5、E-530503eb1f94）
3. **响应 JSON 统一为 {action, status}，按动作 id 追加字段。** chk_ver/get_ver_info（id 2/10）在 status∈{1,2,3} 时带 md5/file_size/version_name/release_note（release_note 经 b64_encode），否则为空串（version_name 仍保留）；get_dl_prog/get_inst_prog（id 7/9）带 prog（%.02f）；其余仅 action/status。实测响应：`{"action":"chk_ver","status":"0","md5":"","file_size":"","version_name":"4.8.7","release_note":""}`。【确证】（E-a179ea30baf5、E-a610b1a9c44b）
4. **版本读取有 /tmp 覆盖分支与硬编码常量。** ota_mgr 0x52e0 先读 getenv("SLOT")，按平台位掩码可返回硬编码 99.99.90/99.99.94；若 access(/tmp/UpdateInfo)==0，则按 SLOT(_a/_b) 用 shell 从该文件取 version_a/version_b；否则执行 cat /Version| grep Version | awk '{print $2}'；并比较 2.0.3，SLOT 非 _a/_b 返回 -1。ota_download 内 0x755c 复制了同一逻辑，并在安装收尾 remove(/tmp/UpdateInfo)。【确证】（E-e37d50ce8648、E-756ff7bdcb64）
5. **ADUPS v2 实测走明文 HTTP:80 到 iotapi.abupdate.com。** 启动日志记录 1 次 POST /register/<productId> 与 4 次 POST /product/<productId>/<token>/ota/checkVersion（HTTP/1.1，libcurl verbose；服务器 200 OK；前 3 次完成回调并输出「has no new version」，第 4 次只记录到 HTTP 200）；响应头虽带 Strict-Transport-Security，但请求本身是 http。libdmgr 还含 fota4.adups.cn（v1）与 testing.adups.cn（v2）共 18 条 FOTA URL、2 条统计 URL 与 1 个 iotapi 主机字面量、2 个 URL 模板（%s://%s/%s/%s 与 %s://%s/%s/%s/%s/%s/%s）。【确证】（E-6473363bbcfc、E-a610b1a9c44b）
6. **包/镜像完整性是 MD5 级，未发现签名验证。** update_engine 84 个导入中唯一密码学导入是 MD5_Init/MD5_Update/MD5_Final，字面量 `md5 : not support sign image.`（VA 0x138d8）在函数 0xb918（Md5Check update.img）0xbab4 被引用；ota_mgr/ota_download/libydhal_ota 无任何密码学导入，校验靠 shell md5sum、os_check_install_md5.sh、hpatchz/rkupdate 及 img 头检查。AVB FIT 有 sha256,rsa2048 签名节点（承 L1-03），但 U-Boot 是否强制校验【未知】。【确证】（E-9bb55ec437cf、E-756ff7bdcb64、E-ab270359878f）
7. **共享状态 ota_shm_data（8,192 B）已解出 5 个标量偏移与版本记录区。** +0x09 ota_pkg_status、+0x0a 阶段字节、+0x0b ota_dl_status、+0x0c float 下载进度、+0x10 float 安装进度；0x556c 另写 +0x00 时间戳、+0x04 文件大小、+0x1c 16 字节版本串、+0x2c 32 字节 md5 串及 0x50..0x68 四个指向 0x70 起的字符串指针。活体 ota_shm_data 前 32 字节全 0（无新版本态），与 L2-07 快照一致（8,192 B）。【确证】（E-83a111a5e377、E-196f4d58675c）
8. **活体 ota_mgr 以 root 直接持有日志/锁/共享文件。** uid 0、1 线程、VmRSS 9,376 kB；fd0=/dev/null，fd1/2=/userdata/applog/ota.log，fd3=/tmp/ota_filelock，fd4=/userdata/cfg/ota_shm_data（maps 显示 rw-s 共享映射），fd5=eventpoll，fd6/7=pipe，fd8=socket；environ 仅 SLOT=_a 与 PATH（无 CHK_URL）。【确证】（E-196f4d58675c）
9. **凭据面：ota_mgr 内嵌 60 条 SKU/产品记录（60 个 32-hex productSecret、59 个 10 位 productId、32 个 SKU 码）。** 活体设备使用 SKU YDPX7-1 对应记录（productId 1715159243，oem 串 youdao-OVERHEAD_Y01_SKU_CHN_PRO）；每次检查把 productSecret 以明文打进 /userdata/applog/ota.log（0644 root:root，实测 4 次），本卡公开证据已全部替换为 <REDACTED-CRED len=32>，原文仅存私有 vault。【确证】（E-b06be3ecb56e、E-a610b1a9c44b、E-196f4d58675c）
10. **/tmp 为 1777 且承载多个被 root 读取的 OTA 标记文件。** /tmp/UpdateInfo（0644，root，51 B，内容 [ota_info]/version_a=4.8.7/version_b=4.8.7/status=0）、/tmp/ota_boot（0 B，switchPartition 引用）、/tmp/ota_filelock（0644）、/tmp/foo.lock（0000）；ota_mgr 用 access()+shell cat 读取 /tmp/UpdateInfo，无属主/权限校验；ota_mgr 还把 /tmp 与 /tmp/client.crt 字面量写入 dmgr 配置结构（SDK 如何使用【未知】）。【确证】（E-196f4d58675c、E-530503eb1f94）
11. **ota_shm_data 的 +9 字节（L2-07 的 ota_flag）在本桶被精确命名为 ota_pkg_status。** 读函数 0x3744 打印 `ota_pkg_status :%d`，写函数 0x3784；+0x0b 由 0x37ec 打印 `ota_dl_status:%d`。set_dl_status 动作把 incoming 的 action 值与 recovery/avb_update 比较，分别向 +0x0b 写 2/1，否则回 status -1（启动日志实测一次 -1）。【确证】（E-83a111a5e377、E-530503eb1f94、E-a610b1a9c44b）
12. **深度只到 II 的原因**：设备没有可安装的更新包，不能在不写设备的前提下实跑下载/安装/重启；本桶所有运行证据仅为只读探针与既有启动日志，故达不到 III。【确证】（E-196f4d58675c、E-a610b1a9c44b）

## 1. 口径、输入与深度

| 输入 | 字节/特征 | 用途 | 证据 |
|---|---|---|---|
| ota_mgr | 47,336 B；sha256 f66d73eb37ba…；dynsym 111（und 98、exp 10）；55 个 eh_frame 函数 | 控制动作/状态机/shm/ADUPS 初始化 | E-ab270359878f、E-a179ea30baf5、E-530503eb1f94 |
| ota_download | 109,144 B；sha256 085f7a0cf9b8…；und 130、exp 11；无密码学导入 | 安装/补丁/版本写入/收尾 | E-756ff7bdcb64、E-ab270359878f |
| update_engine | 102,024 B；sha256 f74a0a30c138…；und 84；密码学导入仅 MD5 3 个 | misc/版本块/分区写入/MD5 校验 | E-9bb55ec437cf |
| libydhal_ota.so | 10,000 B；sha256 e930168ec70f…；und 16、exp 19（ota_* 系列 HAL 与 yd_ota_handler_*） | 设置/UI 侧 HAL→ubus 动作发送 | E-ab270359878f |
| libdmgr.so.1 | 2,880,784 B；sha256 14fc4d50f744…；und 171、exp 35；静态 OpenSSL 1.0.2l 字符串 | ADUPS FOTA 客户端（注册/检查/下载/上报） | E-ab270359878f、E-6473363bbcfc |
| 只读运行窗口 | 2026-12-16 14:25:15 CST，uptime 22603.27 s，root | ps/fd/maps/environ/文件/ota_shm/misc display | E-196f4d58675c |
| 既有日志 | /userdata/applog/ota.log 7,113 B、170 行、0644 root:root（mtime 08:09） | 启动期控制序列、ADUPS HTTP、无新版本响应 | E-a610b1a9c44b |

- 方法：capstone 5.0.7 AArch64 反汇编 + 自写 stdlib ELF 解析（sections/dynsym/needed/eh_frame_hdr）；xref 由 ADRP+ADD/ADR/LDR 解析，调用名由 .rela.plt→PLT 映射；字符串扫描按 NUL/可打印过滤；SKU 表段（0x7692–0x8976）整体不输出值。【确证】（E-14c7cd640f40、E-530503eb1f94）
- 静态脚本 01..09 可重放；10/11 为 recorded，由 sanitize_live_x02.py 从私有 vault 原始件派生。脱敏规则：IPv4→<IP>（私网 /16 段→<pen-ip>）、32+ hex→<REDACTED-CRED len=N>、/product/<id>/<token>→<TOKEN-REDACTED>、≥15 位数字→<SN-REDACTED>、非空 SN= 值→<SN-REDACTED>；公开证据不含原始二进制/原始日志/本机绝对路径。【确证】（E-e765e9717798、E-5051b74f147a）
- 未做：未联网抓包、未触发下载、未写入设备、未重启/切槽/故障注入；运行窗口全部只读命令（见 `11）。【确证】（E-574b8f9a8dd9）

## 2. 参与者、依赖与权限（rubric F）

### 2.1 端到端参与者与调用链

| 层 | 组件/路径 | 连接 | 证据 |
|---|---|---|---|
| 应用 UI | 设置→pages/update/update.js（L5-34 记录 getOtaManager、JSOtaProxy 12/25 命中） | 调 JSOtaProxy | 承 [L5-34](./L5-34-设置.md)；[L4-02](./L4-02-JSAPI_secondary.md) |
| JS 桥 | JSOtaProxy/YDALAPI::YOtaModule::*（L4-02 记录 19 导入符号） | C++ HAL | 承 L4-02 |
| HAL | /usr/lib/libydhal_ota.so（10,000 B） | 导出 ota_init/ota_checkVersion/ota_startDownload/ota_startInstall/ota_getPackageStatus/ota_setDownloadStatus/ota_getVersionInfo/ota_cancelChecking/ota_cancelDownloading 等 19 符号；经 libydubus_sender 发主题 | E-ab270359878f；[L3-03](./L3-03-libyddal平台层.md) |
| ubus 控制 | 主题 `yd_ota_mgr.control` | ota_mgr 在 0x2a80 注册、0x6d28 处理；另有 `yd_ota_dl.control`（L4-07/L7-04 记录） | E-a179ea30baf5、E-530503eb1f94；L7-04#8（E-7f10318d5e11） |
| 常驻管理 | /usr/bin/ota_mgr（47,336 B，0755，root） | 15 动作状态机；起 ota_download；写 ota_shm_data/ota.log | E-530503eb1f94、E-196f4d58675c |
| ADUPS 客户端 | /usr/lib/libdmgr.so.1（2,880,784 B） | dmgr_alloc/register_deviceinfo/register_serverinfo/register_notifier/check_version/segment_info_get/segment_async_download_version/async_cancel_downloading/free | E-530503eb1f94、E-6473363bbcfc |
| 安装执行 | /usr/bin/ota_download（109,144 B，0755） | 由 ota_mgr 0x3188 以 `/tmp/install_ota/ota_download ab_update <SLOT>` 或 `recovery <SLOT>` 启动；日志重定向 /userdata/applog/ota_download_<ts>.log | E-e37d50ce8648、E-756ff7bdcb64 |
| 安装工具 | /tmp/install_ota/{hpatchz,rkupdate,os_check_install_md5.sh,update_engine} | ota_download 通过 shell/exec 调用（hpatchz 差量、rkupdate、md5 脚本、update_engine 写 misc） | E-756ff7bdcb64 |
| 镜像头解析 | libyd_img.so 的 get_ota_ydimg_head/get_ota_ydimg_hdr/check_ota_ydimg_head、get_ota_rkimg_head/get_ota_rkimg_hdr/check_ota_rkimg_head、trans_version_type2str | ota_mgr 0x2c80（ydimg）/0x2ed8（rkimg）解析本地包版本/类型（%d.%d.%d%s + install） | E-530503eb1f94 |
| 底层写入 | /usr/bin/update_engine（102,024 B，0755） | --misc=init/other/other_clear/update/display/clear/now/check/wipe_userdata、--update_version=…、--partition=0x3FFC00、--reboot 等；仅 MD5 校验 | E-9bb55ec437cf；[L1-03](./L1-03-A-B与recovery.md) E-b805c80635ae、E-dabe94674a18 |
| 引导/回退 | U-Boot + misc（AvbABData@0x800、bootloader@0x4000、update info@0x100000） | boot_fit→boot_android→boot_ab_decrease_tries→reboot_recovery | 承 L1-03（E-b805c80635ae、E-9f4a867d5119） |

- 控制链一句话：设置 UI → JSOtaProxy → libydhal_ota.so → ubus `yd_ota_mgr.control` → ota_mgr（15 动作）→ libdmgr（ADUPS HTTP）→ ota_mgr worker → ota_download → update_engine → misc → reboot → U-Boot A/B。【确证】组件/字面量；运行串行关系【推断】（E-a179ea30baf5、E-6473363bbcfc、E-756ff7bdcb64）

### 2.2 依赖（DT_NEEDED 与运行映射）

| 对象 | DT_NEEDED（01 文件原文） | 运行 maps（活体） |
|---|---|---|
| ota_mgr | libydubus_center.so, libydubus_sender.so, libcjson.so.1, libydhal_ota.so, libdmgr.so.1, libydhal_comm.so, libyd_img.so, libubox.so, libydhal_base.so, libydhal_devices.so, libcurl.so.4, libssl.so.1.1, libcrypto.so.1.1, libz.so.1, libzlog.so.1.2, libc.so.6 | /usr/bin/ota_mgr；libcrypto.so.1.1、libcurl.so.4.7.0、libdmgr.so.1、libydhal_ota.so、libcjson.so.1.7.15、libydubus_sender.so、libydubus_center.so（映射段见 10）【确证】 |
| ota_download | 同上 + libfile_lock.so（无 libubox/libzlog/libydubus_center 之外的差异，完整列表见 01/07） | 未在本次窗口独立运行 |
| update_engine | libssl.so.1.1, libcrypto.so.1.1, libydhal_base.so, libcjson.so.1, libstdc++.so.6, libm.so.6, libgcc_s.so.1, libc.so.6 | 未在本次窗口运行（仅 CLI --misc=display 退出） |
| libydhal_ota.so | libcjson.so.1, libydubus_sender.so, libc.so.6 | 已被 ota_mgr 加载 |
| libdmgr.so.1 | libdl.so.2, librt.so.1, libstdc++.so.6, libm.so.6, libgcc_s.so.1, libpthread.so.0, libc.so.6 | 已加载；内含静态 OpenSSL 1.0.2l 字符串（自举 TLS/摘要） |

- **注意 NEEDED 与导入的差别**：ota_mgr/ota_download 虽链接 libssl/libcrypto（受 libcurl/依赖链影响），但 dynsym 导入表里没有任何 MD5/SHA/RSA/EVP 验证函数；libydhal_ota 导入仅 cJSON/ydubus_sender/printf 等 16 项；runtime maps 里 ota_mgr 带 libcrypto 只证明已映射，不证明调用了验签。【确证】（E-ab270359878f、E-196f4d58675c）
- ota_mgr 导入集合共 98 项（完整列表见 02/03 的 calls 统计与 01 的 und=98）：含 cJSON 9 项、dmgr_* 13 项、ydubus_center/sender、curl 无直接导入（经 libdmgr）；没有 crypto 函数。【确证】（E-530503eb1f94、E-ab270359878f）

### 2.3 身份、权限与运行文件

| 项 | 实测（2026-12-16 14:25 CST） | 证据 |
|---|---|---|
| ota_mgr 进程 | PID 1157，Uid/Gid 0/0/0/0，Threads 1，VmRSS 9,376 kB；cmdline `/usr/bin/ota_mgr` | E-196f4d58675c |
| 监管链 | 1122 guardian_run /usr/bin/runOtaMgr → 1133 /bin/sh runOtaMgr → 1157 /usr/bin/ota_mgr（三者 root） | E-196f4d58675c |
| environ（过滤） | `SLOT=_a`、`PATH=/bin:/sbin:/usr/bin:/usr/sbin`；无 CHK_URL | E-196f4d58675c |
| 打开文件 | fd0 /dev/null；fd1/2 /userdata/applog/ota.log；fd3 /tmp/ota_filelock；fd4 /userdata/cfg/ota_shm_data；fd5 eventpoll；fd6/7 pipe；fd8 socket | E-196f4d58675c |
| 共享映射 | maps 行 `rw-s 00000000 … /userdata/cfg/ota_shm_data` | E-196f4d58675c |
| 共享文件 | /userdata/cfg/ota_shm_data 8192 B，0644 root:root；前 32 字节全 0 | E-196f4d58675c（与 L2-07 8,192 B 一致，E-b28e65d12424） |
| 状态标记 | /tmp/UpdateInfo 51 B 0644 root；/tmp/ota_boot 0 B 0644；/tmp/ota_filelock 0 B 0644；/tmp/foo.lock 0 B 0000 root | E-196f4d58675c |
| 缺失项 | /userdata/cfg/ota_finish、/userdisk/update_ota.img、/tmp/install.img、/tmp/install_ota、/tmp/client.crt、/dev/shm/ota_mgr0 均不存在（无进行中/已装更新） | E-196f4d58675c |
| 目录权限 | /tmp 1777；/userdata、/userdata/cfg、/userdata/applog、/userdisk 均 0755 root:root | E-196f4d58675c |
| 日志 | /userdata/applog/ota.log 7,113 B、170 行、0644 root:root，mtime 08:09；日志内含 productSecret（已脱敏）与主动上报 URL token（已脱敏） | E-a610b1a9c44b |
| 二进制/库权限 | ota_mgr/ota_download/update_engine 0755；libydhal_ota.so 0755；libydubus_*.so 0755；libdmgr.so.1 0644 | E-196f4d58675c |

## 3. 控制接口 `yd_ota_mgr.control`

### 3.1 动作表（.data VA 0x1b0c0，15 动作 + 零终止）

| id | 动作名 | 分发跳板（跳转表 0x8f60） | 处理分支（静态反汇编） | 置信 |
|---:|---|---|---|---|
| 0 | init | 0x6df4 → bl 0x5aec | 调 0x52e0 取当前版本后 0x57c4 响应 | 确证 |
| 1 | uninit | 0x6dfc → bl 0x5b60 | 调 0x54f0 删除 /dev/shm/ota_mgr0（shmctl IPC_RMID）后响应 | 确证 |
| 2 | chk_ver | 0x6e04 → bl 0x5f04 | 读 +9 ota_pkg_status；若 ≥1 回 status 3；否则 0x5ba4 起线程 0x5c64 | 确证 |
| 3 | can_chk | 0x6e0c → bl 0x5f64 | dmgr_async_cancel_checking → 响应 | 确证 |
| 4 | start_dl | 0x6e14 → bl 0x69f4 | 未就绪回 -1；否则置 pkg_status=1、安装进度 0、起 worker 线程 0x603c | 确证 |
| 5 | can_dl | 0x6e40 → bl 0x6c4c | 取消/等待：0x3744 查状态、0x6b20 发事件(5,process_id)、dmgr_async_cancel_downloading、sleep(1) 循环 | 确证 |
| 6 | pause_dl | 0x6e40 → bl 0x6c4c | 与 can_dl 同分支（共享处理） | 确证 |
| 7 | get_dl_prog | 0x6e1c → bl 0x3860 + bl 0x57c4 | 读 +0x0c float，响应 action/status/prog | 确证 |
| 8 | start_inst | 0x6dd8 → ret | 直接返回（无调用；真实安装触发点未运行确认） | 确证（行为）/未知（语义） |
| 9 | get_inst_prog | 0x6e48 → bl 0x5a8c | 0x5a8c 内取安装进度并经 0x57c4 响应（prog） | 确证（路径）/推断（字段来源） |
| 10 | get_ver_info | 0x6e04 → bl 0x5f04 | 与 chk_ver 共用 0x5f04 | 确证 |
| 11 | get_pkg_status | 0x6e50 → bl 0x3744 + 0x57c4 | 读 +9 并响应 | 确证 |
| 12 | set_dl_status | 0x6e74 → 0x5fac | 要求 incoming 有 `status` 字段；读 `action` 值：recovery→+0x0b=2；avb_update→+0x0b=1；否则 status -1 | 确证 |
| 13 | get_dl_status | 0x6ec0 → bl 0x37ec + 0x57c4 | 读 +0x0b 并响应 | 确证 |
| 15 | down_resp_can_dl | 0x6ee4 | 仅检查 `status` 字段、取 `action` 值并 printf `recevie msg download:%s`，无状态写入 | 确证 |
| 14 | （表内缺失） | — | 无条目；动作查找最多扫 16 槽，未知动作落到默认日志分支 | 确证 |

- 查找与派发：0x6d28 先 strncmp 主题（长度 0x12）→ cJSON_Parse → 遍历 16 槽（每次 16 B，槽内 +0 为 id、+8 为名字指针），遇到匹配跳 0x6f20：读 id → cmp #0xf → 查 rodata 跳转表 0x8f60（signed byte ×4 + base 0x6f78）。【确证】（E-a179ea30baf5）
- 非动作字面量：`check_download_file_md5`、`unpack_install_img`、`target_segment_file`、`get_rkimg_info`、`get_ydimg_info`、`segment_download_install_img`、`get_file_size` 均为函数/日志标签（如 0x35ac/0x603c/0x2c80/0x2ed8 的字符串引用），不在动作表内。【确证】（E-530503eb1f94、E-a179ea30baf5）
- `can_chk` 的语义：0x5f64 调 dmgr_async_cancel_checking，名字虽为 can_chk，行为是取消检查（与 can_dl 命名的取消语义一致；【推断】）。【确证】调用/【推断】语义（E-530503eb1f94）

### 3.2 响应 JSON、字段分支与事件 id

- **构造器 0x57c4(w0=action_id, w1=status, x2=file_size, x3=md5串, x4=version_name, x5=release_note, s0=progress)**：cJSON_CreateObject → 按 id 在动作表找名字，填 `action` 与 `status`（十进制字符串）→ 按 id 查 rodata 分支表 0x8be4（int16×4+base 0x5a6c）追加字段 → cJSON_PrintUnformatted → printf → ydubus_sender_send_event(0x3d, json) → 释放。【确证】（E-a179ea30baf5）
- **字段分支表**：id 2/10 → 若 status∈{1,2,3}：真实 md5（从 x3 拷 32 字节）、file_size（`%llu`）、version_name、release_note（b64_encode(x5)）；否则空 md5/空 file_size/空 release_note + 保留 version_name。id 7/9 → 追加 `prog`（`%.02f`）。其余 id（3/4/5/6/8）仅 action/status。id 10 与 id 2 共用同一分支。id 0/1/11/12/13/15 的字段分派超出 2..10 索引范围（直接发送）。【确证】（E-a179ea30baf5）
- **事件 id**：0x57c4 发 0x3d（61）；0x6b20 发 0x3e（62），并在槽索引 5（动作 id 5 = can_dl）时追加 `process_id` 字段（十进制）。目标主题的 id→主题映射在 libydubus_sender 内，本桶未反汇编映射表（【未知】精确主题名，L4-07 记录有 yd_ota_mgr.status / yd_ota_dl.control 主题）。【确证】指令/【未知】主题对应（E-a179ea30baf5）
- **实测样本（启动期）**：发出 `set_dl_status` 后收到 `{"action":"set_dl_status","status":"-1"}`；发出 `init` 后收到 `{"action":"init","status":"0"}`；`chk_ver` 完成后收到 `{"action":"chk_ver","status":"0","md5":"","file_size":"","version_name":"4.8.7","release_note":""}`。【确证】（E-a610b1a9c44b）

### 3.3 请求侧已知与未知

- 已知字段：incoming JSON 需含 `action`（用于动作名匹配与 set_dl_status 的 recovery/avb_update 子选择）、`status`（set_dl_status/down_resp_can_dl 的存在性检查）、`process_id`（0x5a8c/0x6b20/0x6c4c 与响应里出现；ota_download 也有 `process_id is not match, ignore action` 的过滤逻辑）。【确证】（E-a179ea30baf5、E-756ff7bdcb64）
- L7-04#7 记录的字段：msg_action_str/process_id/file_size/version_name/release_note/msg_str/target_segment_file/segment_num/segment_info/md5/saved_bytes/total_bytes/end_pos/progress；这些可在 ota_mgr/ota_download 字面量中复见，但每个动作请求的必填集未逐项验证（【未知】）。【确证】字段名（E-d0832d318655）
- ota_download 侧另有 `yd_ota_dl.control`/`yd_ota_mgr.status` 监听逻辑（L7-04#7/#8）；本桶未对其 109 KB 二进制做完整动作派发反汇编（【未知】完整动作表）。【确证】字面量（E-7f10318d5e11、E-756ff7bdcb64）

## 4. 状态机、共享状态与时序

### 4.1 ota_shm_data 布局（8,192 B；访问器反汇编确证）

| 偏移 | 宽度 | 名称/含义 | 写者→读者（函数） | 置信 |
|---:|---|---|---|---|
| +0x00 | u32 | 最近检查/更新时间戳 | 0x556c 写（0x3e90 gettimeofday 后）；未见解读者 | 确证（写）/未知（语义） |
| +0x04 | u32 | file_size（版本记录） | 0x556c（取 src+8 低 32 位） | 确证 |
| +0x08 | u64 | 常量 0x1000000（16 MiB 容量） | 0x556c | 确证 |
| +0x09 | u8 | **ota_pkg_status** | 0x3784 写 / 0x3744 读（printf `ota_pkg_status :%d`） | 确证 |
| +0x0a | u8 | 下载/安装阶段标志字节 | 0x38fc 写 / 0x38c4 读（复制到全局 0x1b204） | 确证（偏移）/未知（取值语义） |
| +0x0b | u8 | **ota_dl_status** | 0x37b8 写 / 0x37ec 读（printf `ota_dl_status:%d`）；set_dl_status 写 1/2 | 确证 |
| +0x0c | float | 下载进度（0..100 或 0..1，按回调计算式见 0x39cc） | 0x382c 写 / 0x3860 读 | 确证 |
| +0x10 | float | 安装进度 | 0x3890 写 | 确证 |
| +0x1c | 16 B | 版本串 version_name（NUL 截断） | 0x556c 从版本记录拷贝 | 确证 |
| +0x2c | 32 B | md5 串（32 hex） | 0x556c 拷贝 | 确证 |
| +0x50/+0x58/+0x60/+0x68 | 4×ptr | 指向共享区内 0x70 起的四个字符串（由 src+0x10/+0x28/+0x20/+0x60 拷入） | 0x556c | 确证（偏移）/未知（各字符串语义） |

- 快照与活体：ota_shm_data 8192 B、全零前 32 字节（无更新态）；快照 L2-07 记录同为全 0，8,192 B 与 numbers.json 的 l2_07_ota_shm_bytes=8192 一致；L2-07 所述「偏移 9 的 1 字节 ota_flag」在此确证为 ota_pkg_status（0=空闲，非 0 时电源脚本阻止休眠/关机，L0-09 记录同址）。【确证】（E-83a111a5e377、E-196f4d58675c、L2-07 E-b28e65d12424；[L0-09](./L0-09-电源与电池.md)）
- 0x556c 会在检查到新版本时把版本记录写入共享文件；写入前无原子版本号/双缓冲证据，读取方按同一 mmap 直接取指针（【推断】一致性风险）。【确证】布局/【推断】风险（E-83a111a5e377）

### 4.2 结果/状态码表（响应 status 十进制字符串）

| 场景 | status | 证据 |
|---|---:|---|
| get_cur_version 失败（0x52e0 返回 -1） | -1 | 0x5c64 分支；确证 |
| 检查线程已在进行（0x5ba4 sem_trywait 失败） | -2 | 0x5c48；确证 |
| 已处于 recovery/拿不到 /tmp/UpdateInfo（0x52e0 返回 1） | -4 | 0x5cc0 分支 puts `is system_recovery`；确证 |
| 检查完成但无新版本（回调完成标志=0） | 0 | 0x5db4 puts `has no new version` → 0x5d90（w19=0）；实测日志一致；确证 |
| 发现新版本并成功取到 segments/写 shm | 2 | 0x5ee0 分支（w1=2，带 md5/file_size/version_name/release_note）；确证（静态），未实跑 |
| chk_ver 请求到达但 pkg_status ≥ 1 | 3 | 0x5f04 分支（w0=2,w1=3）；确证 |
| start_dl 未就绪（全局 0x1b2a8==0） | -1（action=start_dl） | 0x6a20–0x6a28；确证 |
| 下载失败（md5/分段校验等） | -1 或 -3（action=start_dl） | 0x69b8–0x69cc、0x642c；确证 |
| set_dl_status 非 recovery/avb_update | -1（action=set_dl_status） | 0x5fac/0x6020；实测一致；确证 |

- 另有一支 puts `update success`（get_cur_version 返回 2）在 0x5d1c 发 status 0；本次未观测到 0x52e0 返回 2 的路径（【未知】可达性）。【确证】分支存在（E-e37d50ce8648）
- dmgr_check_version 非 0 时的错误码映射（0x5d84–0x5d8c 的 ccmn/csinv 组合）未实跑，数值语义【未知】。【确证】分支存在（E-e37d50ce8648）

### 4.3 检查版本路径（ota_mgr 线程 0x5c64）

1. 动作 `chk_ver`(id 2) 到 0x6d28 → 0x5f04：读 +9 ota_pkg_status；若 ≥1 直接响应 action=2 status=3；否则 0x5ba4 先用命名信号量 sem_trywait 去重（失败则响应 status=-2），成功则 pthread_create(0x5c64) 并 detach。【确证】（E-e37d50ce8648、E-a179ea30baf5）
2. 0x5c64 调 0x52e0 取当前版本：-1→`get_cur_version error`+响应 -1；1→`is system_recovery`+响应 -4；其他→调 0x3ee0 初始化 ADUPS（dmgr_alloc/register_deviceinfo/register_serverinfo/register_notifier）→ dmgr_check_version(全局 0x1b050 句柄)。【确证】（E-e37d50ce8648、E-530503eb1f94）
3. dmgr_check_version 返回非 0 → printf `check error:%d`、sem_post、0x3704（清理 dmgr 上下文）并响应负值/映射值；返回 0 → 读回调完成标志 [0x1b318+0x90]。为 0 → `has no new version` → sem_post → 响应 action=2 status=0（version_name 用当前版本串 0x1b249）。为 1 → dmgr_segment_info_get → 校验 arr_len≤0x28（40）与每个 segment_num≤0x28 → 0x556c 写版本记录到 ota_shm_data → sem_post → 响应 action=2 status=2（x2=file_size, x3=md5, x4=version_name, x5=release_note）。【确证】（E-e37d50ce8648）
4. 回调 0x33c4（dmgr_register_notifier 注册）按通知码分支：1=prepare（仅 puts），2=abored（printf `error no:%d` + puts abored），3=finished（puts finished、printf `new version %s`、拷贝 version/file_size/md5/… 到 0x1b318 起的结构、strdup 字符串、置完成标志、sleep(1)）。【确证】（E-e37d50ce8648）
5. 实测（2026-12-16 启动日志）：chk_ver → ota_pkg_status :0 → policy.server_transfer_opt is 0x24 → DMGR 初始化打印（OEM/PRODUCTID/PRODUCTSECRET）→ libcurl 对 iotapi.abupdate.com:80 发 /register /checkVersion → 200 → [callback: checkversion_prepare] → [callback: checkversion_finished] → `has no new version` → 响应 status 0、【确证】（E-a610b1a9c44b）

### 4.4 下载路径（通知 4–8 与 worker 0x603c）

| 通知码 | 目标 | 行为 | 置信 |
|---:|---|---|---|
| 4 | 0x3a30 | puts `[callback: download_prepare]` | 确证 |
| 5 | 0x3a5c | puts `[callback: download_abored]`；若全局 [0x1b25c]==3 则 sem_post，否则进入取消/校验分支 | 确证 |
| 6 | 0x3b94 | 计算 saved/total 与进度（两次浮点比例，写入 0x382c→ota_shm_data+0x0c），打印两种 segment 日志（含 segment_num/end_pos/saved_bytes/total_bytes/progress/preprogress） | 确证 |
| 7 | 0x3cf0 | puts `[callback: download_finished]`；置完成标志=1 | 确证 |
| 8 | 0x3d08 | puts `[callback: download_partial_finished]`；置标志=2，若全局状态=1 则置 2 | 确证 |

- start_dl(0x69f4)：若 [0x1b2a8]==0 回 -1；否则对状态 5/6 做 sem_wait → sem_trywait：成功则清 0x1b438、写 ota_pkg_status=1（0x3784(1)）、安装进度 0（0x3890）、保存 process_id 到 0x1b054、sem_init 后 pthread_create(0x603c, &0x1b054) 并 detach；sem_trywait 失败则写下载进度 0 后继续等。【确证】（E-e37d50ce8648）
- worker 0x603c：读 +0x0a/−进度入口（0x38c4/0x3860）；若已下载标志为真跳过下载直接 0x6254；否则初始化 dmgr(0x3ee0)、取文件大小(0x3930)、0x3124 判平台、分段落盘（`%s_%d` 临时文件）、对每段 dmgr_segment_async_download_version + sem_wait、target_segment_file 校验（失败→`target segment file failed.`）、mv %s %s 合并、md5sum %s | awk '{print $1}' 与期望比较（不等→`md5 not equal:%s %s`、rm、重试）、全部通过后 pkg_status=9（0x69ac）、unpack_install_img(0x35ac) → 置 pkg_status=3（0x3784(3)）→ 调 launcher(0x3188) → pkg_status=0（0x3784(0)）→ sem_destroy/sem_post。【确证】静态（E-e37d50ce8648）；运行【推断】
- 错误分支（字面量确证）：check error:%d、download verfied failed download count %d.、segment package length error,current_segment_count:%u, cur_segment_save_file_size:%llu,start_pos:%llu,end_pos:%llu.、set download exit status to 3.、md5 not equal:%s %s、target segment file failed.、malloc data failed.、echo 1 > /proc/sys/vm/drop_caches。重试计数与退避未实跑（【未知】）。【确证】字符串（E-e37d50ce8648）

### 4.5 安装、切换与回退路径

1. **unpack_install_img（0x35ac）**：打开 /userdisk/update_ota.img（`rb+`；0x7676 字面量后缀 0x7679）与 /tmp/install.img（`wb+`），从全局 0x1b280（偏移）/0x1b284（剩余长度）起按 0x80000 字节块 fread→fwrite，每块 usleep(10000)（10 ms），直到复制完。失败打印 `unpack_install_img` 相关错误。注：全局 0x1b280/0x1b284 的赋值点未逐条确认（【未知】）。【确证】（E-e37d50ce8648、E-530503eb1f94）
2. **launcher（0x3188）**：以 `mkdir %s%c`、`mount %s %s%c` 准备 /tmp/install_ota 与 /tmp/install.img；读 getenv("SLOT") 与时间戳（%Y%m%d%H%M%S）；若 SLOT==`_r` 或 SLOT 为空 → 命令 `/tmp/install_ota/ota_download recovery <SLOT> > /userdata/applog/ota_download_<ts>.log 2>&1 &`；否则 → `/tmp/install_ota/ota_download ab_update <SLOT> > … &`；经 youdao_console_run 执行。【确证】（E-e37d50ce8648）
3. **ota_download（109,144 B）**：含 `segment_download_install_img` 同名下载-安装函数（0x92a0，2456 B），其收尾为 remove(/tmp/UpdateInfo)（0x9904）→ sync → shell `touch /userdata/cfg/ota_finish` → `umount /tmp/install_ota 2>&1` → sem_destroy → sleep → exit；其版本读取 0x755c 复制 ota_mgr 0x52e0 逻辑。字面量确认它调用：`/tmp/install_ota/update_engine --%s="version_a=%s version_b=%s status=%d"`、`--misc=init`、`--misc=other`、`--misc=other_clear`、`update_engine --misc=display | grep …priority`、`/tmp/install_ota/hpatchz -f -C-new /dev/block/by-name/%s_a %s /dev/block/by-name/%s_b %llu %llu`（及反向 b→a）、`/tmp/install_ota/rkupdate`、`/tmp/install_ota/os_check_install_md5.sh /tmp/src_disk %s %s %d %d`、`get_img_info /userdisk/update_ota.img … up_version/pre_version`、`mv .../ota_update.json.bk .../ota_update.json`、`check_update_md5sum failed`、`install ota pkt failed`、`update uboot failed`、`update ota pkg %s successful`。完整调用次序/失败回滚未运行观测（【未知】）。【确证】字面量与部分反汇编（E-756ff7bdcb64）；顺序【推断】
4. **update_engine（102,024 B，V1.1.0）**：CLI 字面量：--misc=init/now/check/clear/other/update/display/wipe_userdata/other_clear、--update_version=string、--partition=0x3FFC00（提示 OTA 不支持 loader/parameter；分区名 uboot/trust/boot/recovery/rootfs/oem + uboot_a/b、boot_a/b、system_a/b、misc、userdata）、--version_url/--image_url/--savepath/--check/--reboot/--update_package=。misc 三块（0x800 AvbABData 32 B、0x4000 0x440 B bootloader 块、0x100000 0x200 B update info）与快照实测见 L1-03（E-b805c80635ae）；活体 update_engine --misc=display 输出与快照一致（version_a=version_b=4.8.7、status=0、slot A priority 15/tries 3/successful_boot 0、slot B 14/3/0、crc32 3e8de51a=1ae58d3e 字节序翻转）。【确证】（E-9bb55ec437cf、E-196f4d58675c、E-b805c80635ae）
5. **A/B 与回退**（承 L1-03）：U-Boot bootcmd：boot_fit 失败→boot_android→失败则 boot_ab_decrease_tries（当前槽 successful_boot==0 且 tries_remaining≠0 时减 1 写回 misc，任一失败返回 -1）→失败 reboot_recovery，成功 reset；recovery 入口支持 env reboot_mode、寄存器命令、misc 0x4000 的 boot-recovery/recovery 字样（mode 1/2）。用户态兜底：runDictPen 15 s 内崩溃计数 >5 且 SLOT!="_r" → update_engine --misc=clear; reboot；switchPartition.sh 按 tries_remaining 清理 miniapp 缓存；recovery ramdisk 有 force_go_back_system_a（dd 清零 misc → --misc=init → reboot）。以上均未实跑（仅静态）。【确证】静态（E-b805c80635ae、E-9f4a867d5119、E-30d968b54b96、E-a8ec68bd35aa?）；运行【未知】
   （本桶未新增 U-Boot 证据，直接引用 [L1-03](./L1-03-A-B与recovery.md) 与 L7-04 的既有 E 编号；避免未核实的 E 编号，此处仅列已核验的 E-b805c80635ae、E-9f4a867d5119、E-30d968b54b96。）

### 4.6 状态/时序图（静态重建 + 实测标注）

```text
[设置UI/JS] --action JSON--> (ubus yd_ota_mgr.control) --> [ota_mgr 0x6d28 派发]
   |-- init(0)      -> 取当前版本 -> 响应 status=0            [实测: init -> {"status":"0"}]
   |-- set_dl_status(12): 读 incoming.action                 [实测: 启动先发 set_dl_status -> status -1]
   |-- chk_ver(2)   -> pkg_status>=1 ? status=3 : 线程0x5c64
   |       0x5c64 -> 0x52e0 当前版本(/tmp/UpdateInfo | /Version | 99.99.90/94)
   |               -> 0x3ee0 ADUPS 注册 -> dmgr_check_version(HTTP) -> 回调0x33c4(1/2/3)
   |               -> 无新版本: status=0 ; 新版本: dmgr_segment_info_get -> 0x556c 写 ota_shm_data -> status=2
   |-- start_dl(4)  -> 0x69f4 -> 建线程 0x603c -> 分段下载 dmgr_segment_async_download_version
   |        回调0x39cc(4 prepare/5 abored/6 progress/7 finished/8 partial)
   |        0x603c: md5sum 校验 -> unpack_install_img(0x35ac -> /tmp/install.img)
   |               -> 0x3188: mount /tmp/install.img /tmp/install_ota
   |               -> exec /tmp/install_ota/ota_download {ab_update|recovery} <SLOT>
   |-- get_dl_prog(7)/get_inst_prog(9) -> 读 +0x0c / 安装进度 -> 响应 prog
   |-- can_dl(5)/pause_dl(6) -> 0x6c4c: 事件(5,process_id) -> dmgr_async_cancel_downloading -> sleep(1) 循环
   |-- can_chk(3) -> dmgr_async_cancel_checking
   +-- uninit(1) -> 删除 SysV shm /dev/shm/ota_mgr0
[ota_download] -> update_engine --update_version / --misc=init|other|other_clear
               -> hpatchz/rkupdate/os_check_install_md5.sh -> 分区写入 -> 重启
               -> remove /tmp/UpdateInfo; touch /userdata/cfg/ota_finish; umount /tmp/install_ota
[U-Boot] boot_fit -> boot_android -> (失败) tries-1 -> reboot_recovery ; [runDictPen] crash>5 -> update_engine --misc=clear; reboot
```

### 4.7 实测时序（ota.log 摘录，2026-12-16；E-a610b1a9c44b）

- 日志原始 7,113 B / 170 行；设备时钟下 mtime 08:09（HTTP Date 00:08:45–00:09:39 GMT，即 08:08:45–08:09:39 CST）。
- 顺序：`SN=`（空值）→ get_sku 两行 → `msg_action_str:set_dl_status` → 响应 `{"action":"set_dl_status","status":"-1"}` → `msg_action_str:init` → 响应 `{"action":"init","status":"0"}` → `msg_action_str:chk_ver` → `ota_pkg_status :0` → `policy.server_transfer_opt is 0x24` → ADUPS 初始化（打印 OEM/PRODUCTID/PRODUCTSECRET；本卡已把 secret 替换为 <REDACTED-CRED len=32>）→ libcurl: `Connected to iotapi.abupdate.com (<IP>) port 80` → `POST /register/1715159243 HTTP/1.1`（Content-Length 290）→ 200 OK → `POST /product/1715159243/<TOKEN-REDACTED>/ota/checkVersion HTTP/1.1`（Content-Length 168）→ 200 OK → [callback: checkversion_prepare] → [callback: checkversion_finished] → `has no new version` → 响应 `{"action":"chk_ver","status":"0","md5":"","file_size":"","version_name":"4.8.7","release_note":""}`。
- 随后同一份日志中又有 `msg_action_str:chk_ver` 3 次与对应 HTTP checkVersion（Date 00:09:36、00:09:39、00:09:39 GMT；共 4 次 POST checkVersion、1 次 register）；前 3 次均完成回调与 status=0 响应，第 4 次日志止于 200 OK 的 `Connection #0 … left intact`（无后续回调/响应行）。【确证】（E-a610b1a9c44b）
- 日志穿插 kobject/ADUPS json_db_file:121 错误行（`jdb_load_file: Failed`），与 OTA 状态机无直接关系，仅说明 SDK 每次创建/清理 dm/cloned_dm 对象；其具体影响【未知】。【确证】日志行（E-a610b1a9c44b）

## 5. 验签与完整性（是否签名？AVB？）

| 组件 | 导入的密码学函数（dynsym und） | 关键字符串/行为 | 结论 |
|---|---|---|---|
| update_engine | MD5_Init、MD5_Update、MD5_Final（共 3；无 SHA/RSA/ECDSA/EVP/verify） | `md5 : not support sign image.`（0x138d8，由 0xb918 函数 0xbab4 引用）；`MD5Check is ok/error of %s`（0x13668/0x13698，由 0xabc0/0xaed8/0xb110/0xb238 引用）；`Md5Check update.img fwSize:%ld`（0x13928）；nanddump+md5sum 分支（MTD） | **仅 MD5；签名镜像不支持（显式打印）** 【确证】 |
| ota_mgr | 无密码学导入（98 项 IMPORTS 全表见 01/03） | shell `md5sum %s | awk '{print $1}'` 比较；`%s %d md5 not equal:%s %s`；libyd_img 头检查 get/check_ota_{yd,rk}img_head；NEEDED 有 libssl/libcrypto 但无验证调用 | **无签名验证；MD5+头检查** 【确证】 |
| ota_download | 无密码学导入（130 项 und 全表见 07） | md5sum、os_check_install_md5.sh、check_update_md5sum、hpatchz 补丁、rkupdate、update_engine --update_version/--misc=* | **无签名验证；MD5/补丁工具链** 【确证】 |
| libydhal_ota.so | 无密码学导入（16 项） | 仅转发 ota_* 到 ubus | 不涉及校验 【确证】 |
| libdmgr.so.1 | 动态导入无 crypto（171 项，靠静态内嵌 OpenSSL 1.0.2l 字符串；OpenSSL 1.0.2l 标识、RSA_verify/PKCS7_verify/CMS_* 等字符串来自静态库，不证明被 OTA 路径调用） | `verify_file`、`verify_file_md5`、`create_signature_data`、`md5sum`、`segmentMd5`、`sign`、`token`；策略/下发字段 version/file_size/flags/delta_id/md5sum/delta_url/release_note/meta_data/event_id/upgraded/upgraded_desc | ADUPS 协议有 sign/md5 字段；**包体校验仅见 MD5 命名；sign 算法与是否强制验签【未知】** 【确证】名称/【未知】算法 |
| U-Boot / AVB | FIT 内含 sha256,rsa2048 签名节点（boot_a/b 与 recovery FIT；承 L1-03） | boot_fit/boot_android/tries 递减/reboot_recovery；AVB lib 字符串 | FIT 签名存在【确证】；**是否强制校验/secure boot 状态【未知】**（承 L1-03） |

- **关键结论**：从用户态安装链（ota_mgr→ota_download→update_engine）看，唯一被实际导入的密码学算法是 MD5；update_engine 明确打印 `md5 : not support sign image.`，即带签名的镜像不被校验（只按 MD5 比对）。因此 OTA 包的真实性/完整性信任锚完全落在「ADUPS 下发通道 + 下发的 MD5 值 + TLS（若下载走 TLS 且校验）」。【确证】导入/字面量；【推断】信任链结论（E-9bb55ec437cf、E-756ff7bdcb64）
- **实测通道**：checkVersion 与 register 实际使用**明文 HTTP:80** 到 iotapi.abupdate.com（libcurl verbose 日志逐行可见）；HTTP 响应头虽然返回 `Strict-Transport-Security: max-age=31536000; includeSubDomains; preload`，但 HSTS 只在 HTTPS 响应上生效，明文响应头不提供保护。【确证】（E-a610b1a9c44b）
- **下载 URL 与 TLS 策略【未知】**：本次无新版本，未触发下载；libdmgr 同时含 http/https 端点与 `%s://%s/%s/%s` 模板，实际选 http 还是 https 由策略/返回决定；libcurl 是否启用 VERIFYPEER/VERIFYHOST 未反汇编确认。【未知】（E-6473363bbcfc）
- **降级/版本比较**：0x52e0 用 getenv(SLOT)、/tmp/UpdateInfo、/Version 的字符串；硬编码 99.99.90/99.99.94（某些平台 SLOT 未设时）与 2.0.3 比较；没有在 misc/AvbABData 中看到防回滚计数（只有 priority/tries/successful_boot/version_a/version_b/status）。无证据表明存在防降级机制。【确证】字面量/布局；【推断】无防降级（E-e37d50ce8648、E-b805c80635ae）

## 6. 风险与边界（防御性分析；未做利用）

| # | 风险 | 证据强度 | 说明与处置建议（不改代码） |
|---:|---|---|---|
| R1 | ADUPS checkVersion 走明文 HTTP:80，响应中的 md5sum/delta_url 可被中间人改写；而包校验只有 MD5 | 【确证】实测明文 +【确证】MD5-only；【推断】下载 URL 若亦为 http 或未校验证书则端到端可替换 | 强制 HTTPS+证书校验（含主机名校验）、对响应做独立签名验证；把 ADUPS 端点/策略固定为 https；监控明文回退 |
| R2 | 无包签名验证：update_engine 显式 `md5 : not support sign image.`；ota_mgr/ota_download 无密码学导入 | 【确证】 | 在 OTA 包/差分包上实现离线签名校验（ED25519/RSA-PSS 等）并把公钥钉在只读分区/OTP；或在 update_engine 写入前用 AVB 校验；MD5 只作传输校验不能作信任锚 |
| R3 | 版本比较弱（字符串 + 硬编码 99.99.90/99.99.94/2.0.3），/tmp/UpdateInfo 可覆盖当前版本读数；无防回滚证据 | 【确证】读取逻辑/字面量；【未知】服务端强制与 AVB 校验 | 版本号用单调计数器 + 安全存储（misc/rollback index）；移除生产固件中的 99.99.x/2.0.3 常量分支；对 /tmp/UpdateInfo 做属主/权限/内容校验或迁移到 root-only 目录 |
| R4 | /tmp 1777 且 root 读取 /tmp/UpdateInfo（access()+shell cat 无属主校验）；/tmp/client.crt 作为 ADUPS 配置路径之一（语义未知）；/tmp/ota_boot 标记由 switchPartition 引用 | 【确证】权限与字面量；【未知】/tmp/client.crt 实际加载逻辑与预创建风险是否可达 | 把 OTA 运行期状态迁到 /userdata/cfg 或 root-only 0700 目录（不要在 1777 目录做信任判断）；打开文件用 O_NOFOLLOW+属主/模式校验；删除 /tmp/client.crt 调试/测试路径或改为只读分区证书 |
| R5 | 凭据暴露：ota_mgr 内嵌 60 条 SKU 的 productSecret（32 hex），每次检查把 productSecret 明文写入 /userdata/applog/ota.log（0644，所有本地用户可读）；本桶日志中 4 次 | 【确证】 | 不要把 productSecret 打到日志（日志脱敏/降级为指纹）；ota.log 权限收紧为 0600；按 SKU 轮换 productSecret 并评估已暴露 SKU 的影响；改由服务端签发短期 token 而非静态 productSecret |
| R6 | ota_mgr/ota_download/update_engine 全为 root，无沙箱；ota_mgr 用 youdao_console_run 执行 sprintf 生成的 shell 命令（含 SLOT/timestamp/固定路径） | 【确证】root/console_run；【未知】可控输入边界 | 保持 shell 参数转义；把安装脚本/路径固定在 root-only 目录；用 execve 参数数组替代 shell 拼接；对 /tmp/install_ota 目录做属主校验（当前 mount /tmp/install.img 到 /tmp/install_ota） |
| R7 | 测试后门/调试钩子：CHK_URL 环境变量可覆盖 ADUPS server（dmgr_register_serverinfo("CHK_URL",…)）；99.99.90/99.99.94、2.0.3 常量；/tmp/UpdateInfo 无认证 | 【确证】代码路径；【未知】生产环境是否编译掉 | 生产构建去掉 CHK_URL/99.99.x/2.0.3 分支；若必须保留，仅在工厂模式（debug.cfg/license 标志）下启用并审计 |
| R8 | 回退/降级与 AVB 强制校验未知：FIT 有 sha256,rsa2048 但 U-Boot 是否强制、secure boot 状态无运行证据 | 【未知】（承 L1-03） | 通过串口/只读 U-Boot 环境与启动日志验证 AVB 强制；将 OTA 防回滚与 AVB rollback index 绑定 |
| R9 | 共享状态一致性：0x556c 直接按指针把字符串写进同一 mmap 的 8 KB 区，无版本号/锁保护读取（0x3744 等用 fcntl 锁包裹但只保护单字节/浮点读写） | 【确证】布局；【推断】并发风险 | 用双缓冲或带 CRC/长度头的记录格式，读取侧在锁内拷贝；避免在共享内存里保存进程内指针（0x50..0x68） |

## 7. 运行实测摘要（recorded，sanitized）

- 探针：2026-12-16 14:25:15 CST；uptime 22603.27 s；root；ps 显示 guardian_run/runOtaMgr/ota_mgr 三进程 root。ota_mgr PID 1157、Threads 1、VmRSS 9,376 kB；fd/maps/environ 见 `2.3 与 E-196f4d58675c。
- 文件：/userdata/cfg/ota_shm_data 8192 B，前 32 字节全 0；/tmp/UpdateInfo 51 B，内容 `[ota_info]` / `version_a=4.8.7` / `version_b=4.8.7` / `status=0`；/tmp/ota_boot 0 B；/tmp/ota_filelock 0 B；/tmp/foo.lock 0 B（模式 0000）；/userdata/cfg/ota_finish、/userdisk/update_ota.img、/tmp/install.img、/tmp/install_ota、/tmp/client.crt、/dev/shm/ota_mgr0 均不存在。【确证】（E-196f4d58675c）
- update_engine --misc=display（活体只读）：magic 空、version_major=1、version_minor=0、slot[0] priority=15/successful_boot=0/tries_remaining=3、slot[1] priority=14/0/3、last_boot=0、crc32 calculate=local=3e8de51a、sizeof(struct AvbABData)=32；bootloader 块 command/recovery/status 空、needupdate=0、systemFlag=false；update.info=version_a=4.8.7 version_b=4.8.7 status=0。与快照 misc 三块（L1-03，E-b805c80635ae）一致。【确证】（E-196f4d58675c）
- 启动日志：`SN=` 为空；1 次 register + 4 次 checkVersion（见 `4.7）；均 200 OK；3 次完成响应 status 0（无新版本）；未见下载/安装日志。ota.log 0644 root:root、7113 B/170 行；脱敏后 11 文件 8211 B。原日志含 productSecret（4 次）与 URL 中 token（4 次），公开证据均已替换。【确证】（E-a610b1a9c44b、E-e765e9717798）
- 时钟说明：探针本地时间 14:25:15、uptime 22603.27 s（隐含启动约 08:08 CST）；日志 HTTP Date 00:08:45–00:09:39 GMT = 08:08:45–08:09:39 CST，与文件 mtime 08:08/08:09 吻合。推得启动时刻只作旁证，不作精确断言。【确证】各时间字段原文（E-196f4d58675c、E-a610b1a9c44b）

## 8. 证据索引（本桶：evidence/X-02/）

| E-id | 文件 | 关键内容 | 类型 |
|---|---|---|---|
| E-ab270359878f | 01_inputs_binaries.txt | 5 对象字节/sha256/DT_NEEDED/段/dynsym 统计/导出 | replay |
| E-a179ea30baf5 | 02_ota_mgr_control_protocol.txt | 15 动作表、分发跳板、响应 schema/分支表、事件 id 61/62 校验 | replay |
| E-530503eb1f94 | 03_ota_mgr_functions.txt | ota_mgr 函数→调用/字符串映射（SKU 表段跳过） | replay |
| E-e37d50ce8648 | 04_ota_mgr_state_machine.txt | 版本读取/检查线程/回调通知/下载 worker/launcher/unpack | replay |
| E-83a111a5e377 | 05_ota_mgr_shm_and_files.txt | ota_shm_data 访问器偏移/布局、mmap/锁/日志 | replay |
| E-9bb55ec437cf | 06_update_engine_verify.txt | 84 导入、仅 MD5 3 项、not support sign image 字面量与函数、/tmp/UpdateInfo 写入者、CLI | replay |
| E-756ff7bdcb64 | 07_ota_download_flow.txt | 130 导入（无 crypto）、update_engine/hpatchz/rkupdate/md5sum 命令、收尾 | replay |
| E-6473363bbcfc | 08_adups_protocol.txt | 20 条 URL（18 FOTA+2 统计）、iotapi.abupdate.com、模板、协议字段、verify 名称、实测明文 HTTP | replay |
| E-b06be3ecb56e | 09_sku_table_counts.txt | SKU 表计数 60/60/59/32（值不公开） | replay |
| E-196f4d58675c | 10_live_probe_runtime.txt | 只读探针：pid/uid/fd/maps/env、文件、ota_shm、UpdateInfo、misc display | recorded |
| E-a610b1a9c44b | 11_live_ota_log_sanitized.txt | 脱敏 ota.log：控制序列、ADUPS HTTP:80、4 次 checkVersion、无新版本响应 | recorded |
| E-5051b74f147a | README.md | 方法、脱敏、复现、限制 | recorded |
| E-14c7cd640f40 | scripts/x02_analysis.py | 01..09 生成器（stdlib ELF+capstone） | replay |
| E-e765e9717798 | scripts/sanitize_live_x02.py | 原始日志/探针→10/11 脱敏脚本 | replay |
| E-574b8f9a8dd9 | scripts/probe_live_x02.sh | 只读设备探针（ssh stdin sh -s） | recorded |
| E-8b8b66a7f78e | scripts/make_manifest.py | manifest 生成器（sha256→E-id） | replay |

- 跨桶引用（已核验存在于对应 manifest）：L1-03 E-b805c80635ae（misc 布局）、E-dabe94674a18（update_engine/ota 串）、E-9f4a867d5119（recovery FIT）、E-30d968b54b96（rootfs 脚本）、E-f6c3f2e1e6af（活体）；L7-04 E-d0832d318655（07_ota）、E-7f10318d5e11（ubus/shm）；L2-07 E-7061d60edc08/E-b28e65d12424（ota_shm_data 快照/活体）；L2-04 E-394a18162f72（ps）；L1-01 E-0f3b5c4ff473（init 脚本）。

## 9. 未知（与 front-matter 对应）

- 未实测成功下载/安装/重启/切槽/回退；无更新包、无故障注入；start_inst(id 8) 在动作表直接返回，真实安装触发点未确认。
- yd_ota_mgr.control 各动作请求 JSON 的完整字段集未抓包；响应 schema 已由 0x57c4 反汇编确认。
- dmgr_check_version 错误码映射、libdmgr sign/create_signature_data 算法、服务端验签强制性、下载阶段 TLS 策略均未确认。
- OTA 包签名：update_engine 仅 MD5 且打印 `md5 : not support sign image.`；libdmgr 内 OpenSSL 是否用于包验证【未知】；AVB 强制校验状态【未知】。
- /tmp/client.crt 在 ADUPS SDK 中的真实用途、/tmp/ota_boot 的写入者、ota_shm_data 0x50..0x68 四指针语义、0x1b280/0x1b284 赋值点、ota_download 失败回滚次序均【未知】。
- 无防降级（rollback index）证据；版本比较可被 /tmp/UpdateInfo 影响（已实测文件存在与内容）。

## 10. Proposal（不修改 numbers.json / coverage.json / glossary.md / conflicts.md / SPEC.md）

- **Proposal: numbers.json 新增结构/计数键**（source: evidence/X-02/ 对应文件；snapshot: SNAP-2026-12-15；method: 反汇编/计数/实测）：
  - x_02_ota_mgr_actions = 15；x_02_ota_mgr_action_slots = 16；x_02_ota_mgr_functions = 55；x_02_ota_mgr_dynsym = 111；x_02_ota_mgr_imports = 98；x_02_ota_mgr_exports = 10
  - x_02_ota_download_imports = 130；x_02_update_engine_imports = 84；x_02_update_engine_crypto_imports = 3
  - x_02_adups_fota_urls = 18；x_02_adups_statistics_urls = 2；x_02_adups_host_literals = 1
  - x_02_ota_sku_records = 60；x_02_ota_sku_secret_strings = 60；x_02_ota_sku_productids = 59；x_02_ota_sku_codes = 32
  - x_02_ota_shm_pkg_status_offset = 9；x_02_ota_shm_stage_offset = 10；x_02_ota_shm_dl_status_offset = 11；x_02_ota_shm_dl_progress_offset = 12；x_02_ota_shm_install_progress_offset = 16；x_02_ota_shm_version_offset = 28；x_02_ota_shm_md5_offset = 44
  - x_02_ubus_reply_event_id = 61；x_02_ubus_status_event_id = 62
  - x_02_live_updateinfo_bytes = 51；x_02_live_ota_log_bytes = 7113；x_02_live_ota_log_lines = 170；x_02_live_ota_log_secret_prints = 4；x_02_live_checkversion_requests = 4；x_02_live_register_requests = 1
- **Proposal: numbers.json 既有键说明**：l7_04_ota_adups_urls=18 对应 libdmgr 的 18 条 FOTA/keepAlive URL 字面量；实际同库另有 2 条统计 URL（statisticsData.do，http/https）与 1 条 v2 主机字面量 iotapi.abupdate.com、2 条 %s://… 模板，建议分别以 x_02_adups_statistics_urls / x_02_adups_host_literals 补充（不推翻旧值）。l2_07_ota_shm_bytes=8192、l4_07_ydubus_sender_topics=31、l1_03_* 均与本桶实测一致。
- **Proposal: conflicts.md / L7-04 勘误（open）**：L7-04#7 中 ota_mgr 0x9046 的 `<REDACTED-CRED len=25>` 实为函数名/日志标签 `check_download_file_md5`（恰 25 字符），非凭据；同段列出的 unpack_install_img/target_segment_file/get_rkimg_info/get_ydimg_info/segment_download_install_img/get_file_size 亦为函数/日志标签，不是控制动作。yd_ota_mgr.control 的动作表为 15 项（id 0–13、15；id 14 缺失；table@0x1b0c0，dispatch 0x6d28，response 0x57c4）。建议整合编辑/证据管理员裁定是否更新 L7-04 与术语表。
- **Proposal: conflicts.md / L7-04 ADUPS 端点补充（open）**：实测日志出现 iotapi.abupdate.com 明文 HTTP:80 的 v2 接口（/register/<productId>、/product/<productId>/<token>/ota/checkVersion），L7-04 `6.2 只列 fota4.adups.cn 与 testing.adups.cn；建议新增端点条目并记录 HSTS 仅在 HTTPS 生效、此处为明文。
- **Proposal: L2-07 ota_shm_data 布局回填（open）**：L2-07 `6 记录「偏移 9 的 1 字节 ota_flag，其余字段布局未知」；本桶给出 +9 ota_pkg_status、+0x0a 阶段字节、+0x0b ota_dl_status、+0x0c float 下载进度、+0x10 float 安装进度、+0x1c 版本串、+0x2c md5 串（0x556c 写入）。建议在 L2-07 或术语表回填，并保留「+0x0a 取值语义未知」。
- **Proposal: L1-03 运行证据补充（open）**：L1-03 记录「无 OTA 包与 ota_mgr 运行日志时间序列」；本桶 2026-12-16 只读窗口取得 /userdata/applog/ota.log（170 行）启动序列（set_dl_status -1 → init 0 → chk_ver ×4 → ADUPS HTTP:80 → 无新版本 status 0）。可回填为 X-02 交叉引用（E-a610b1a9c44b）。
- **Proposal: glossary.md 术语候选**：`ota_pkg_status`（ota_shm_data+0x09，u8；0 空闲）、`ota_dl_status`（+0x0b，u8；recovery=2/avb_update=1）、`prog`（ota_mgr 响应进度键，非 progress）、`check_download_file_md5`（内部函数标签）、`iotapi.abupdate.com`（ADUPS v2 生产主机，实测明文 HTTP）。
- **Proposal: 冲突候选（open）**：L7-04#7/`6.3 把内部函数标签与动作名混列；L7-04 将 0x9046 字符串误标为凭据；L1-03 记录无运行日志而本桶已取得（记录条件不同，属增量）。均交整合编辑/证据管理员处理，本卡未改任何单一事实源。

## 11. 复现命令

```sh
# 1) 静态证据（需 Python3 + capstone；在装有 capstone 的环境运行）
export OTA_BIN_DIR=<scratch_dir>   # 放入 rootfs_x 只读源中的 5 个对象：
#   usr/bin/ota_mgr, usr/bin/ota_download, usr/bin/update_engine,
#   usr/lib/libydhal_ota.so, usr/lib/libdmgr.so.1（文件名保持原名）
python3 evidence/X-02/scripts/x02_analysis.py --bin-dir "$OTA_BIN_DIR" --out-dir evidence/X-02

# 2) 只读设备探针（由调用方给密钥/端口/设备地址；脚本不写设备）
ssh -i <key> -p <port> root@<pen-ip> 'sh -s' < evidence/X-02/scripts/probe_live_x02.sh > <vault>/raw_probe_runtime.txt
# 既有日志另取到私有 vault（Tier 0，含凭据，不放入 evidence/）：
#   base64 /userdata/applog/ota.log  → 解码为 <vault>/ota.log.raw
python3 evidence/X-02/scripts/sanitize_live_x02.py \
  --raw-probe <vault>/raw_probe_runtime.txt --raw-log <vault>/ota.log.raw --out-dir evidence/X-02

# 3) manifest（sha256 → E-<前12位>）
python3 evidence/X-02/scripts/make_manifest.py

# 4) 设备侧等价只读单行（可选）
#   P=$(pidof ota_mgr); ls -l /proc/$P/fd; grep ota_shm_data /proc/$P/maps
#   tr '\0' '\n' < /proc/$P/environ | grep -E '^(SLOT|CHK_URL)='
#   ls -l /tmp/UpdateInfo /tmp/ota_boot /tmp/ota_filelock /tmp/foo.lock /userdata/cfg/ota_shm_data
#   od -An -tx1 -N 32 /userdata/cfg/ota_shm_data; cat /tmp/UpdateInfo
#   /usr/bin/update_engine --misc=display
```

- 复现注意：静态脚本要求 5 个对象字节完全一致（sha256 见 01，前缀与 L1-03/L7-04 一致）；若在 rootfs_x 直接运行，把 --bin-dir 指向由 5 个对象组成的临时目录。设备端命令全部只读，不调用 update_engine 的写入类 --misc，不触碰 /userdisk/antishutdown.sh。
- Tier 0 原始物在私有 vault：vault_evidence_raw/X-02/ota.log.raw（7,113 B，含 productSecret）、raw_probe_runtime.txt、UpdateInfo.raw；公开 evidence/ 仅含脱敏派生件与脚本。

## 12. 数字口径核对（本卡引用）

| 数值/口径 | 取值 | 来源/复算 | 与 numbers.json |
|---|---:|---|---|
| l7_04_ota_adups_urls | 18 | 08_adups_protocol.txt：fota4 8 条 + testing 10 条（不含 2 条统计 URL 与 host 字面量） | 一致；另 Proposal 统计 2/host 1 |
| l2_07_ota_shm_bytes | 8192 | 05 文件 + 10 活体 ls -l | 一致 |
| l1_03_misc_slot_a_priority / slot_b_priority / tries_remaining / successful_boot | 15 / 14 / 3 / 0 | 10 中 update_engine --misc=display | 一致 |
| l1_03_misc_updateinfo_offset / bytes | 1048576 / 512（0x100000/0x200） | L1-03 与活体 display 一致 | 一致 |
| 动作数 15 / 表槽 16 / 函数 55 / 动作事件 id 61,62 / shm 偏移 / SKU 计数 60-60-59-32 / 活体日志 7113 B 170 行 51 B 等 | 见 `10 | 02..11 可复算 | 未在 numbers.json；已在 `10 写 Proposal |

- 复算说明：01..11 内所有字节偏移/文件尺寸/哈希均由脚本重算或只读探针原文给出；02 的每个动作跳板与事件 id 由脚本在生成时反汇编校验（verified 行）；所有哈希在 manifest.json 中完整给出，E-id 即文件 sha256 前 12 位。
