---
id: L4-07
layer: L4
title: IPC线程模型
rubric: B
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: L4 接口/契约层 · ubus（libubus/libubox/uloop + libydubus_sender/center + YDAL 包装）、D-Bus（system bus）、共享内存/信号量（/userdata/shm、/dev/shm sem.*、SysV IPC）、本地 socket（miniapp-dbg.socket 等）与信号；关键进程线程模型与 libev/libevent/uloop 事件循环（快照静态 + 2026-12-16 只读运行采样）
owner: w4
reviewer: ""
evidence: evidence/L4-07/manifest.json
unknowns:
  - "深度 II：运行面为 2026-12-16 04:33–04:42 CST 的单次只读窗口，未做受控 IPC 收发、strace 或抓包"
  - "探针时刻 /run/ubus/ubus.sock 路径缺失且 ubus list 失败（ubusd 146 仍持已绑定监听 socket inode 2281）；删除者/原因及对新客户端的影响未知，不能外推到 SNAP"
  - "SoundRecord 内 10 个名为 UbusCenter 的线程中 2 个 wchan=do_epoll_wait、8 个 futex_wait_queue_me；ydubus_center_init 有进程内单例守卫，多线程来源与职责未还原"
  - "SysV 共享内存段（7 个）与 /userdata/shm 两个 0 字节文件名（Miniapp2SoundRecord/SoundRecord2Miniapp）的逐一对应未验证；YShmSync 头部布局与 MsgType 未还原"
  - "libydubus_sender 经 youdao_console_run→shell 执行 ubus send 的调用开销/并发语义未动态验证（仅静态还原）；内嵌 JSON 转义边界未逐字节验证"
  - "D-Bus 上 bt-manager/bluetoothd/dnsmasq/mtp-server 的服务名、对象路径与调用频率未抓包"
  - "libev 在 miniapp/SoundPlayer/SoundRecord 内的具体 ev_* 使用者与回调未逐一反汇编；libubox uloop 与 libev 在同一进程内如何共存未证实"
  - "事件主题的订阅者矩阵与消息频率未采集；live 窗口因 ubus.sock 路径缺失未能 dump ubus 对象/方法表（仅 libubus 导出表与字符串）"
  - "版本差异未做：仅有 SNAP-2026-12-15 单一快照；libydubus_sender 的 31 个主题串只代表该版本白名单"
updated_at: 2026-12-16
---

# L4-07 · IPC 线程模型（rubric B 库/API）

> 对象：快照内 IPC 传输栈（ubus / D-Bus / 共享内存 / 本地 socket / 信号）与关键常驻进程的线程模型。静态面取服务器 `rootfs_x`（SNAP-2026-12-15 的 system_a.img 解包）；运行面取 2026-12-16 04:33–04:42 CST 对笔的只读探针（`/proc`、`/dev/shm`、`/proc/sysvipc`、`ubus list`）。17 个库/二进制的 live sha256 与 `inventory.json` 17/17 全等。【确证】（E-36f0daffec30、E-5713180f6088）
> 深度：**II**。运行面只有单次只读采样，没有受控 IPC 实验与抓包，按 SPEC §2.1 取 II。

## 0. 一页结论

- **ubus 是"libubus + 两个垫片 + 一层 C++ 包装"**：`libydubus_sender.so`（14,288 B，导出 10）与 `libydubus_center.so`（10,080 B，导出 3）落在 `libubus.so`（30,552 B，导出 31）之上；`libyddal_base_ipc.so`（422,384 B）再以 `YDALBASEAPI::YUbusSender/YUbusCenter` 包装。21 个 yddal/ydhal 库中无一直连 `ubus_*`（承 `docs/L3-03`）。【确证】（E-5713180f6088、E-82700f73ee7f）
- **发送路径已还原**：`ydubus_sender_send_event` 按主题表把字符串映射为 31 个主题之一，本地函数 `0x1344` 用 `sprintf("ubus send %s %s%c")` 拼命令，再调 `youdao_console_run`（libydhal_base.so 导出，456 B；内部 `system`/`popen` 式执行 + `fread` + `waitpid`）。**它不走 libubus API**，而是 shell 调 `ubus` CLI——这关闭了 L3-03 的未知"libydubus_sender 的 ubus 调用路径"。【确证】（E-3f8fb78de1f5、E-aa2ed571ad59）
- **接收路径 = 每实例一条脱管线程跑 uloop + ubus**：`YUbusCenterPrivate` 构造函数创建并 `detach` 一条 `std::thread`；线程体 `0x51aa8` 先 `pthread_setname_np("UbusCenter")` 再 `ydubus_center_init`：全局单例守卫 → `uloop_init` → `ubus_connect` → `ubus_register_event_handler`（5 个 `uevent.*` 接收主题）→ `uloop_run_timeout`。【确证】（E-295d70b5a781、E-8a9bc9bdf81b、E-3f8fb78de1f5、E-94521411f75c）
- **共享内存两套**：`libyddal_base_ipc` 用 SysV（`ftok/shmget/shmat/shmdt/shmctl`）+ 命名信号量（`sem_open/sem_timedwait/sem_post`）；live `/dev/shm` 有 14 个 32 B `sem.*`，`/proc/sysvipc/shm` 有 7 段共 10,558,184 B（miniapp 创建 4 段、CaptureFrame 创建 2 段、已退出 PID 297 创建 1 段）。【确证】（E-5713180f6088、E-36f0daffec30）
- **线程模型（live 04:33/04:41 CST）**：`miniapp` 51 线程（含 1 条 `UbusCenter` 在 epoll、`asio_for_ws`×2、`asio_for_timer`、`threadpool_1..3`、按键线程 3 等）；`SoundPlayer` 11 线程；`SoundRecord` 20 线程（其中 10 条名为 `UbusCenter`）；`CaptureFrame` 3 线程；14 个 `guardian_run` 各 1 线程；`ubusd`/`dbus-daemon`/`ota_mgr` 各 1 线程；整机 164 进程 / 283 线程。【确证】（E-36f0daffec30、E-fa212a03ba85）
- **异常（live）**：2026-12-16 04:33–04:35 CST，`/run/ubus/` 为空、`stat /var/run/ubus/ubus.sock` 报 ENOENT、`ubus list` 返回 `Failed to connect to ubus`；但 ubusd(146) 仍持监听 socket（fd 7 → inode 2281）与 8 条已接受连接。SNAP 时刻该文件存在且权限 0666（`l2_06_sock_mode_ubus`）。【确证】live 事实；【未知】unlink 来源；【推断】新客户端无法接入、既有连接不受影响。（E-36f0daffec30、E-00c82824a47c）

## 1. 采集口径与一致性

| 项 | 值 | 置信/证据 |
|---|---|---|
| 快照静态树 | 服务器 `rootfs_x`（SNAP-2026-12-15）；非符号链接 ELF 解析 1068 个（12 个解析失败） | 【确证】E-5713180f6088、E-befad118db30 |
| 运行探针 | 2026-12-16 04:33:22 / 04:35:56 / 04:41:58 CST；uptime 22,233–22,749 s | 【确证】E-36f0daffec30、E-00c82824a47c、E-fa212a03ba85 |
| live 哈希一致性 | 17 个库/二进制 sha256 与 `inventory.json` 全等（17/17） | 【确证】E-36f0daffec30 |
| 工具 | 服务器 python3.12 + pyelftools + capstone；本地 python3.14 做派生 | 【确证】E-5713180f6088、E-e1f2996e2baf |
| 脱敏 | 无完整 SN/密钥/本机绝对路径/设备 IP/构建路径；ELF rpath 替为 `<build-path-redacted>` | 【确证】E-e1f2996e2baf |

## 2. ubus 栈（静态）

### 2.1 核心库/守护表

| 文件 | 字节 | sha256（前 16） | 已定义/未定义 dynsym | DT_NEEDED 摘要 | 证据 |
|---|---|---|---|---|---|
| `usr/lib/libubus.so` | 30,552 | `da2788c733655754` | 31 / 48 | libubox, libc | E-5713180f6088 |
| `usr/lib/libubox.so` | 55,072 | `31340645a513d05c` | 114 / 69 | libc | 同上 |
| `usr/lib/libblobmsg_json.so` | 13,952 | `44c1d35464ff45df` | 6 / 29 | libubox, libjson-c.so.5 | 同上 |
| `usr/lib/libydubus_sender.so` | 14,288 | `0e129f198fa0bd39` | 10 / 22 | libblobmsg_json, libubus, libubox, libydhal_base, libcjson | 同上 |
| `usr/lib/libydubus_center.so` | 10,080 | `cb00845d4bc73f00` | 3 / 21 | libblobmsg_json, libubus, libubox | 同上 |
| `oem/YoudaoDictPen/output/libs/libyddal_base_ipc.so` | 422,384 | `fa66966d965fd26c` | 911 / 233 | libev.so.4, libydubus_center/sender, libuuid, libyddal_base_log, libcurl, libcrypto, libydhal_logging, libstdc++ | 同上 |
| `usr/sbin/ubusd` | 34,848 | `9efd4e05534e0493` | 0 / 71（已 strip） | libubox, libblobmsg_json, libjson-c | 同上 |
| `usr/bin/ubus`（CLI） | 18,296 | `c8bff3f34cb1506c` | 0 / 49 | libubus, libubox, libblobmsg_json, libjson-c | 同上 |

### 2.2 导出面（全表见 E-82700f73ee7f）

- `libydubus_sender.so` 10 个导出：`ydubus_sender_init`、`ydubus_sender_deinit`、`ydubus_sender_send_event`、`ydubus_sender_test`，以及队列辅助 `queue_create/queue_push/queue_pop/queue_destory`、全局量 `char_map_flag`、`isRunning`；未定义 22 个只含 libc/pthread/sem 与 `youdao_console_run`，**无任何 `ubus_*` 导入**。【确证】（E-5713180f6088、E-1f92a30e226e）
- `libydubus_center.so` 3 个导出：`ydubus_center_init/deinit/exit`；未定义 21 个含 `ubus_connect/free/reconnect/register_event_handler/remove_object`、`uloop_init/run_timeout/fd_add/done/timeout_set`、`blobmsg_format_json_with_cb`。【确证】（E-1f92a30e226e）
- `libubus.so` 31 个导出：28 个 `ubus_*`（`ubus_connect/connect_ctx/reconnect/free/shutdown`、`ubus_add_object/remove_object/lookup/lookup_id`、`ubus_invoke_fd/async`、`ubus_send_event/register_event_handler/register_subscriber/subscribe/unsubscribe`、`ubus_notify/notify_async`、`ubus_send_reply/complete_request`、`ubus_register_acl` 等）加 `acl_objects`、`__ubus_monitor`、`__ubus_strerror`；未定义含 `uloop_cancelled/uloop_init/uloop_fd_add/fd_delete/uloop_timeout_set/cancel`、`blobmsg_*`、`blob_*`、`usock`、`recvmsg/sendmsg/poll`。字符串含默认路径 `/var/run/ubus/ubus.sock`、`failed to connect to ubus`、`ubus.acl.sequence`。【确证】（E-5713180f6088、E-3f8fb78de1f5）
- `libubox.so` 114 个导出分三族：`uloop_*`（init/run_timeout/fd_add/fd_delete/timeout_*/process_add/process_delete/handle_sigchld/done 等 14 个）、`blobmsg_*`/`blob_*`、`ustream_*`/`usock_*`/`avl_*`/`runqueue_*`；未定义含 `epoll_create/epoll_ctl/epoll_wait`、`sigaction`、`waitpid`、`socket/bind/listen/connect`。【确证】（E-82700f73ee7f、E-1f92a30e226e）
- `libblobmsg_json.so` 6 个导出：`blobmsg_add_json_from_string/from_file`、`blobmsg_add_json_element`、`blobmsg_add_object`、`blobmsg_format_json_with_cb`、`blobmsg_format_json_value_with_cb`。【确证】（E-82700f73ee7f）

### 2.3 反向依赖（DT_NEEDED，1068 ELF 解析）

| 目标 | 消费者数 | 代表消费者 | 置信 |
|---|---|---|---|
| `libydubus_sender.so` | 45 | 21 个 yddal/ydhal、SoundPlayer/SoundRecord、CaptureFrame、ota_mgr、wifi-manager/bt-manager、sysconfig-manager、hal-* | 【确证】E-ea7ad1acf5ed |
| `libydubus_center.so` | 38 | jsapi_export_core/export、ResourceManager、SoundPlayer/SoundRecord、CaptureFrame、多数 yddal 库、bt-manager、wifi-manager、hal-audio/bt/gsensor/key/led/lte/pedestal/quectel/rtc/wifi、ota_mgr/ota_download、sysconfig-manager、eventer、input_subsytem_monitor | 【确证】E-ea7ad1acf5ed |
| `libubus.so` | 22 | jsapi_export_core/export、SoundRecord、libyddal_business/business_core、common_soundplayer/soundrecord/videoplayer、bt-manager、hal-bt/lte/quectel/wifi、input_subsytem_monitor、sender_tester、sysconfig-manager、ubus CLI、ueventmon、libydubus_center/sender、dnsmasq、eventer | 【确证】E-ea7ad1acf5ed |
| `libubox.so` | 25 | ubusd、libubus、libblobmsg_json、libjson_script、jshn、各 yddal/ota/bt/wifi/dnsmasq | 【确证】E-ea7ad1acf5ed |
| `libblobmsg_json.so` | 17 | ubusd、libubus 系、ota_mgr、bt-manager | 【确证】E-ea7ad1acf5ed |
| `libdbus-1.so.3` | 41 | dbus-daemon 与 dbus-* 工具、bluetoothd、bt-manager、dnsmasq、mtp-server、pulseaudio/bluealsa-aplay 与 pulse/bluealsa 模块、libdbus-c++/glib | 【确证】E-ea7ad1acf5ed |
| `libev.so.4` | 20 | 与 `l3_07_revdeps_libev=20` 一致；19 个 OEM/JSAPI 库 + libuwsc | 【确证】E-ea7ad1acf5ed |
| `libevent-2.1.so.7` | 0 | —（仅家族内部互链） | 【确证】E-ea7ad1acf5ed |
| `libyddal_base_ipc.so` | 18 | 全部 yddal/common_* + adapter | 【确证】E-ea7ad1acf5ed |

## 3. 发送路径：YDAL → ydubus_sender → shell → ubus CLI

1. `YDALBASEAPI::YUbusSender::sendMessage(int, const char*)`（libyddal_base_ipc.so）是上层唯一发送入口；`YUbusSender::Instance` 单例，`sendMessage` 8 B 跳板到私有实现 `YUbusSenterPrivate::sendMessage`（12 B）→ 导入 `ydubus_sender_send_event(topicId, payload)`。【确证】符号/反汇编（E-295d70b5a781、E-1f92a30e226e）
2. `ydubus_sender_init/deinit` 在该版本为近空实现（20 B/8 B，仅保存参数/返回 0）；`ydubus_sender_send_event`（1,320 B）把整数 id 映射到 31 个硬编码主题串，再以 `strlen(payload)` 与 payload 指针调用本地函数 `0x1344`。队列辅助 `queue_create/push/pop/destory` 用 `pthread_mutex + sem_init/sem_timedwait/sem_post`（存在但 send_event 未直接调用）。【确证】反汇编（E-3f8fb78de1f5）
3. 本地函数 `0x1344`：先调 `0x11a8`（算转义后长度）与 `0x1238`（写转义串，推断为 JSON 字符转义），`malloc` 后 `sprintf(buf, "ubus send %s %s%c", topic, escaped, 0)`（模板位于 rodata `0x21f0`）；长度 > 0x1fff 则打印 `cmd len over %d, ubus_cmd:%s` 并返回 -1；否则 `youdao_console_run(buf, NULL)`，随后释放两个缓冲区。返回值恒 0 而忽略 console_run 结果（推断：调用方无法感知 ubus 发送失败）。【确证】反汇编（E-aa2ed571ad59）；【推断】转义语义与失败忽略的后果
4. `youdao_console_run(cmd, out)`（libydhal_base.so，456 B）：空串返回 -1；若命令末尾是 `&` → `system(cmd)` 并检查退出码；否则调用内部 `0x1d8c`（popen 式，未标注符号）→ `fread(…, 0xfff)` → 去尾换行 → `fclose` → `waitpid` → 把输出 `strcpy` 到 out。因此 ubus 发送实际经过`/bin/sh -c "ubus send <topic> <json>"`。【确证】反汇编（E-3f8fb78de1f5、E-aa2ed571ad59）；【推断】每次事件一次进程创建/CLI 往返
5. 31 个主题串（来自 `libydubus_sender.so` 字符串，全部以 `yd_` 开头）：`yd_bt_mgr.bt_device.{list,event,status,control}`、`yd_net_mgr.network.{control,status,list}`、`yd_sender_event.test`、`yd_ota_mgr.{control,status}`、`yd_ota_dl.control`、`yd_dal_common.soundrecord.{control,status}`、`yd_dal_common.soundplayer.{control,status}`、`yd_screen_mgr.screen.status`、`yd_gsensor_mgr.gsensor_device.status`、`yd_capture_frame.status`、`yd_lps_mgr.{control,notify,status}`、`yd_alarm.rtc.status`、`yd_dal_common.{control,status}`、`yd_lte_mgr.{control,status}`、`yd_quectel_mgr.{control,status,notify}`、`yd_camera_3a.{control,status}`。【确证】（E-3f8fb78de1f5、E-94521411f75c）

## 4. 接收路径：YUbusCenter 线程 → ydubus_center → uloop

1. `YUbusCenter::YUbusCenter()`（0x51efc，800 B）`new YUbusCenterPrivate` 并批量 `make_shared<ObserverImpl<…>>`（共 28 处 make_shared 调用：string 键 24 个、`audio_device_type_t,string` 2 个、`char*,unsigned long` 2 个）；`YUbusCenterPrivate` 构造函数（0x51cc4，472 B）`std::thread::_M_start_thread` 后立即 `std::thread::detach`。【确证】反汇编（E-295d70b5a781）
2. 线程体是 lambda `operator()` @0x51aa8：`std::string(rodata 0x57c3a)` → `substr(0,15)` → `pthread_setname_np(pthread_self(), name)`；该 rodata 串就是 `"UbusCenter"`。随后调用 `ydubus_center_init(obj@0x76818, cb, 0)` 并打印 `init ydubus_center_init ret: <ret>`。【确证】（E-8a9bc9bdf81b、E-94521411f75c）
3. `ydubus_center_init`（0x1354，276 B）：先查全局单例指针（非 0 直接返回 -1），校验首参后保存可选回调，`uloop_init()` → `ubus_connect(arg2)` → 保存 ctx → 设置 ctx 偏移 0xa0 处的处理函数 → 调 0x1260（推断：注册事件接收器）→ 调 0x1134（返回 <0 则失败）→ 调 0xe08（推断：事件循环）。`ydubus_center_deinit` 只做 `uloop_done` + `ubus_free` + 清全局指针；`ydubus_center_exit` 调 0xdf0（推断为 `uloop_end`/退出循环）。【确证】反汇编（E-3f8fb78de1f5）；【推断】0xdf0 语义
4. 5 个 D-Bus 无关的 **ubus 接收主题**（center 字符串）：`uevent.digital_audio_device.status`、`uevent.input_subsystem.status`、`uevent.power_supply.status`、`uevent.mtp.status`（另 1 条 "invoke get from uevent.power_supply.status by id" 属方法调用说明）。配套导入含 `blobmsg_format_json_with_cb`（把事件 blobmsg 转成 JSON 文本回调）。【确证】（E-94521411f75c、E-1f92a30e226e）
5. live 观察与此对应：`miniapp` 有 1 条 `UbusCenter` 线程 wchan=`do_epoll_wait`；`SoundRecord` 有 10 条同名线程（2 条 `do_epoll_wait`、8 条 `futex_wait_queue_me`）；`SoundPlayer` 无线程名 `UbusCenter`（仍映射 libydubus_center）。【确证】live 线程名/wchan（E-36f0daffec30）；【未知】多实例来源（单例守卫与 10 条活线程的矛盾待解）
6. `ubusd`（34,848 B，已 strip）导入 `uloop_init/uloop_run_timeout/uloop_fd_add/uloop_fd_delete/uloop_done`、`accept/recvmsg/sendmsg`、`blobmsg_*`、`usock`、`signal`；字符串含 `/var/run/ubus/ubus.sock`、`  -s <socket>:`、`Set the unix domain socket to listen on`、`ubus.object.add`、`ubus.object.remove`、`ubus.acl.sequence`、`ubus.`。即 ubusd 自身跑 uloop 事件循环。【确证】（E-5713180f6088、E-3f8fb78de1f5）

## 5. D-Bus（system bus）

- `libdbus-1.so.3.19.4`：309,168 B，sha256 `20a5b300ac4a13e9…`，SONAME `libdbus-1.so.3`，已定义 547 / 未定义 116；NEEDED 仅 libc；未定义含 `socket/socketpair/connect/bind/listen/poll/fork/execvp` 与 `pthread_mutex_*/pthread_cond_*`；字符串 640 条 IPC 相关（dbus 内部 _dbus_* 与 dbus_* 符号）。【确证】（E-5713180f6088）
- `dbus-daemon`：198,912 B，sha256 `02178b4b37676c45…`，NEEDED `libdbus-1.so.3, libexpat.so.1, libc`；已定义 0（strip）/未定义 355（285 条 IPC 相关）；由 `S01systeminit → runDbus start` 以 `dbus-daemon --system` 启动（docs/L2-01、L2-04）。【确证】（E-5713180f6088）
- live（04:33 CST）：PID 414，`dbus-daemon --system`，1 线程（S），uid/gid=1000，CapEff=0；SigIgn 空，SigCgt=`SIGHUP,SIGTERM`；持有 `/var/run/dbus/system_bus_socket`（1 监听 inode 1550 + 5 已连接 inode 10083/10334/10541 等）。socket 权限 0777 root:root（`l2_06_sock_mode_dbus_system=0777`），SNAP 与 live 一致。【确证】（E-95db97b756c9、E-36f0daffec30；权限数值见 numbers.json / docs/L2-06）
- 运行时映射 `libdbus-1.so.3` 的进程（04:41 CST，5 个）：dbus-daemon(414)、bluetoothd(1623)、bt-manager(1641)、dnsmasq(1158)、mtp-server(670)。【确证】（E-fa212a03ba85）
- `bt-manager`（252,160 B，sha256 `c2144802280a68ba…`）：NEEDED `libdbus-1.so.3, libubus.so, libubox.so, libblobmsg_json.so, libydubus_center/sender.so, libglib-2.0`；未定义 110 条 IPC 相关，含 `dbus_bus_get/dbus_connection_send/dbus_message_* / dbus_pending_call_*` 与 `ydubus_sender_send_event`；3 线程 live（全部 S）。BlueZ 接口串见 docs/L0-08（`org.bluez.LEAdvertisingManager1` 等）。【确证】符号/NEEDED/线程；【推断】BlueZ 调用走 D-Bus
- 【未知】dnsmasq 与 mtp-server 是否实际使用 D-Bus 连接、连接到的总线名与调用频率未抓取。

## 6. 共享内存与信号量

### 6.1 机制（静态）

- `libyddal_base_ipc.so` 导入：`ftok, shmget, shmat, shmdt, shmctl, sem_open, sem_close, sem_unlink, sem_wait, sem_post, sem_timedwait, sem_trywait, sem_getvalue, pthread_mutex_lock/unlock, pthread_setname_np`；导出 `YDALBASEAPI::YShmSync(const char*,int,int)`、`YShmSync::read/write`、`YShmAsync(int,int)` 与内部 `YShmSyncPrivate/YShmAsyncPrivate`（C1/C2、semaphore、semTimedWait、read/write、cdcMonoTimeUs）。字符串：`m_shm->semWrite == SEM_FAILED`、`m_shm->semRead == SEM_FAILED`、`YShmSyncPrivate::read lock begin`、`YShmSyncPrivate::write lock begin`、`YShmSyncPrivate shmid : `、`YShmAsyncPrivate create len : `、`DALShmSync`。【确证】（E-5713180f6088、E-6820184a1238）
- 上层：`YDALCOMMONAPI::WriteShmTask::run`（libyddal_common_soundplayer.so）调用 `YShmSync::write`（构造参数含 `MsgType`）；`YSoundRecordInterfacePrivate::writeShm(char*, size_t, bool)` 调用同一个 `YShmSync::write`（libyddal_common_soundrecord.so）；两者字符串都带共享内存名，soundrecord 明确含 `/userdata/shm/SoundRecord2Miniapp` 与 `/userdata/shm/Miniapp2SoundRecord`。【确证】符号/字符串（承 docs/L3-03、docs/L0-06；本卡 E-5713180f6088）
- 结论：`YShmSync` 以 SysV 共享内存段 + 段头内嵌/配套命名 `sem_t` 做双向同步；`YShmAsync` 用 shm 内信号量做异步；消息以整块字节写入（MsgType 在前，布局【未知】）。【确证】导入符号/字符串；【推断】头部布局与用途

### 6.2 运行态（live 04:33 CST）

| 观察 | 值 | 证据 |
|---|---|---|
| `/userdata/shm` | 仅 2 个普通文件、0 字节：`Miniapp2SoundRecord`、`SoundRecord2Miniapp`（mtime Nov 27 19:33） | 【确证】E-36f0daffec30 |
| `/dev/shm/sem.*` | 14 个，均 32 字节：`AudioOutputSem{Mutex,Read,Write}`、`IsPlaying`、`Miniapp2SoundRecordSem{Read,Write}`、`SoundRecord2MiniappSem{Read,Write}`、`SoundPlayerSem{Read,Write}`、`ShareRing_434f4352`、`ShareRing_434f4944`、`camera_mode`、`camera_reinit` | 【确证】E-36f0daffec30 |
| SysV shm | 7 段，合计 10,558,184 B；perm 644/640；uid/gid 0 | 【确证】E-36f0daffec30、E-95db97b756c9 |
| 段明细 | cpid=222(miniapp)：33,816 B、16,416 B、16,416 B、4,096 B（nattch=2）；cpid=483(CaptureFrame)：4,285,984 B、6,201,376 B（nattch=2）；cpid=297（已不存在）：80 B（nattch=1） | 【确证】E-36f0daffec30；PID 归属由 cpid 列 |
| SysV sem | 3 个信号量数组，各 1 个 sem，perm 644，otime 更新到 04:33:50 | 【确证】E-36f0daffec30 |
| `/proc/sysvipc/shm` 时间列 | ctime=22:22:50（开机时刻）、atime=02:07:27、dtime=02:17:54（多数段） | 【确证】E-36f0daffec30；语义按 Linux ipc/shm 字段（推断） |

- 【推断】`/userdata/shm/<name>` 的 0 字节文件是 `ftok()` 的键路径（`YShmSync(const char*,…)` + `ftok` 导入支持），实际数据段是 SysV shm；但两处文件名与 4 个 miniapp 创建段的对应关系未验证。【未知】
- 【推断】CaptureFrame 创建的两段（约 4.09 MiB / 5.91 MiB，nattch=2）是相机帧/预览共享缓冲，消费方大概率是 miniapp（两者都处理 camera）；未抓映射/读写。【未知】
- `soundplayer` 侧还出现 `/dev/shm/sem.AudioOutputSem*`、`IsPlaying`、`SoundPlayerSem*`，与 SNAP 时 L0-06 的 fds 记录一致；live 03 文件未逐个核对 fd，仅目录存在性确证。【确证】目录存在；【未知】各 PID 当前 fd 持有

## 7. 本地 socket 与其他 IPC 通道

| 路径 | 权限（SNAP/live） | 持有者（live） | 说明 | 置信 |
|---|---|---|---|---|
| `/var/run/miniapp-dbg.socket` | 0755（`l2_06_sock_mode_miniapp_dbg`） | miniapp(222) fd 73 → inode 1884（SNAP 为 inode 2671） | 服务端 `libfalcon.so` 含 `socket failed`/`bind failed`/`listen() error`/`prot/method/uri/qs`；客户端 `miniapp_cli` 含 `socket(AF_LOCAL, SOCK_STREAM, 0)`、`connect`、`send`、`HTTP/1.1` 及子命令 memoryApp/trimImageCache/debugApp/debugService/memoryUsage/memoryUsageGC/dumpMemory/install/uninstall/start/capture/captureFB/injectKey/setRenderConfig 等（30 条以内用法串） | 【确证】E-36f0daffec30、E-5713180f6088、docs/L1-05；协议与鉴权【未知】 |
| `/tmp/UNIX.domain0`、`/tmp/UNIX.domain1` | 0755 | rkaiq_3A_server(411) | SOCK_STREAM 命名监听；用途未在二进制中命名 | 【确证】E-36f0daffec30；用途【未知】 |
| `/var/run/wpa_supplicant/wlan0` | 0700（SNAP） | wpa_supplicant(545) | 控制接口（wifi-manager 用 wpa_ctrl 连接） | 【确证】E-36f0daffec30、E-5713180f6088 |
| `/tmp/wpa_ctrl_618-2/-3` | 0755（SNAP） | wifi-manager(618) | wpa_ctrl 客户端 socket | 【确证】E-36f0daffec30 |
| `/dev/log` | 0666（l2_06_sock_mode_dev_log） | syslogd(751) | syslog DGRAM | 【确证】E-36f0daffec30、E-fa212a03ba85 |
| `/var/run/sdp` | 0760（SNAP） | bluetoothd(1623) | BlueZ SDP | 【确证】E-36f0daffec30 |
| `/var/run/dhcpcd/sock`、`unpriv.sock` | — | dhcpcd(1016) | DHCP 控制 | 【确证】E-36f0daffec30 |
| `/var/run/ubus/ubus.sock` | SNAP 0666；**live 缺失** | ubusd(146) 仍持监听 inode 2281 + 8 已接受连接 | 见 §9 异常 | 【确证】E-36f0daffec30、E-00c82824a47c |
| `/var/run/dbus/system_bus_socket` | 0777（l2_06_sock_mode_dbus_system） | dbus-daemon(414) | 1 监听 inode 1550 + 5 已连接 | 【确证】E-36f0daffec30 |

- `/proc/net/unix` live 计数：SOCK_STREAM 监听 8 条、SOCK_STREAM 已连接 29 条、SOCK_DGRAM 监听 28 条；命名监听 8 个（上表 + ubus/dbus）。【确证】（E-36f0daffec30）
- 【推断】`miniapp-dbg.socket` 是 falcon 托管的本地 HTTP-over-AF_UNIX 管理与调试口（承 docs/L1-05 §7）；本卡仅补充 live 持有者/fd 与二进制导入证据，未验证握手与鉴权。

## 8. 关键进程线程模型（live 04:33/04:41 CST）

| 进程（PID） | exe | 线程数 | 线程名/状态要点 | 映射 IPC 库 | 证据 |
|---|---|---|---|---|---|
| miniapp (222) | `/usr/bin/miniapp`（6,032 B 启动器） | 51 | 32 条未命名 `miniapp`；命名：`ocrStartThread`、`asio_for_ws`×2、`AppUpdater`×2、`WinInputLoop`、`UbusCenter`(epoll)、`asio_for_timer`(epoll)、`SoundPlayer_1`、`threadpool_1..3`、`main`、`homeKey`/`powerKey`/`headKey`(select)、`lookupThread`、`delay_close_au`、`volume_ctrl`；另有 1 条 `inet_csk_accept`、1 条 tcp 收包等待；全部 state=S | libev.so.4、libfalcon.so、libubus/libubox/libydubus_*、libyddal_base_ipc.so | E-36f0daffec30、E-fa212a03ba85 |
| SoundPlayer (343) | `oem/…/SoundPlayer`（395,344 B） | 11 | `tts`、`main`、`audSycThread`、`delay_close_au`、`volume_ctrl`、`YAudioOutput`、`MediaPlayer_1`、`sp_data_monito`、`sp_read_shm`、`asio_for_ws`/`asio_for_timer`(epoll)；无 `UbusCenter` 名线程；SNAP 时 L0-06 记录 10 线程，本窗口 11 | libev、libubus/libubox/libydubus_*、libyddal_base_ipc | E-36f0daffec30 |
| SoundRecord (780) | `oem/…/SoundRecord`（374,864 B） | 20 | `UbusCenter`×10（2 条 epoll、8 条 futex_wait）、`asio_for_ws`×2、`main`、`asio_for_timer`、`SoundRecord`×3、`RecordAdapter_`、`delay_close_au`、`volume_ctrl` | 同上 | E-36f0daffec30 |
| CaptureFrame (483) | `/usr/bin/CaptureFrame`（62,040 B） | 3 | 3 条均名 `CaptureFrame`，state=S；无 libev | libubus/libubox/libydubus_*（+ libydhal_devices） | E-36f0daffec30、E-fa212a03ba85 |
| guardian_run ×14 | `/usr/bin/guardian_run`（10,016 B） | 各 1 | 14 实例；SigIgn=`SIGINT,SIGQUIT,SIGPIPE`（继承），SigCgt 空；导入 `fork,sigaction,execvp,wait`；无 IPC 库映射 | 无 | E-36f0daffec30、E-95db97b756c9 |
| ubusd (146) | `/usr/sbin/ubusd` | 1 | SigIgn=`SIGINT,SIGQUIT,SIGPIPE`；SigCgt=`SIGHUP,SIGTERM,SIGCHLD`；fd 4=anon_inode:[eventpoll]，fd 7=socket inode 2281（监听），fd 8–15 另 8 条已连接 socket | libubox、libblobmsg_json（无 libubus） | E-36f0daffec30、E-00c82824a47c、E-95db97b756c9 |
| dbus-daemon (414) | `/usr/bin/dbus-daemon --system` | 1 | uid 1000；SigIgn 空；SigCgt=`SIGHUP,SIGTERM`；6 个 socket fd | libdbus-1 | E-36f0daffec30 |
| ota_mgr (1144) | `/usr/bin/ota_mgr` | 1 | SigCgt=`SIGINT,SIGUSR1,SIGUSR2,SIGTERM,SIGCHLD,SIGRT33`；导入 `shmget/shmctl/ftok/sem_init/.../pthread_create/sigaction` | libubus/libubox/libydubus_* | E-36f0daffec30 |
| wifi-manager (618) | `/usr/bin/wifi-manager 1` | 3 | SigCgt=`SIGTERM,SIGCHLD,SIGRT33`；3 线程全 S；fd 含 wpa_ctrl 一对 | libubus/libubox/libydubus_* | E-36f0daffec30 |
| bt-manager (1641) | `/usr/bin/bt-manager 0` | 3 | SigCgt=`SIGTERM,SIGCHLD,SIGRT33`；3 线程全 S；导入大量 `dbus_*` 与 `pthread_create` | libdbus-1、libubus/libubox/libydubus_* | E-36f0daffec30 |
| sysconfig-manager (351) | `/usr/bin/sysconfig-manager` | 2 | SigCgt（未在本表断言）；导入 `pthread_create/sigaction/uloop_cancelled/ydubus_center_init` | libubus/libubox/libydubus_* | E-36f0daffec30、E-fa212a03ba85 |
| 整机 | — | 164 进程 / 283 线程 | 线程数 = `/proc/*/status Threads` 求和；SNAP 时 L2-06 记录 `l2_06_tasks_snapshot=172`（口径/时刻不同，不作矛盾） | — | E-fa212a03ba85 |

- 事件循环线程的可复算特征：UbusCenter / asio_for_timer / asio_for_ws 的 wchan 为 `do_epoll_wait`；按键线程 homeKey/powerKey/headKey 为 `do_select`；其余大部分为 `futex_wait_queue_me`（线程池/条件变量）。【确证】wchan（E-36f0daffec30）
- 【推断】miniapp 的 `asio_for_ws`×2、`asio_for_timer` 来自 libyddal_base 内的 Asio `epoll_reactor`（L3-03 namespaces.tsv 见 asio epoll_reactor 符号）；其与 uloop（UbusCenter）在同进程并存，二者各自线程独立。

## 9. 运行期拓扑与异常（live 04:33–04:42 CST）

### 9.1 映射 IPC 库的进程（15 个）

| PID | comm | 映射（去重） |
|---|---|---|
| 222 | miniapp | libev, libfalcon, libyddal_base_ipc, libubus, libubox, libblobmsg_json, libydubus_center, libydubus_sender |
| 343 / 780 | SoundPlayer / SoundRecord（comm=main） | libev, libyddal_base_ipc, libubus, libubox, libblobmsg_json, libydubus_center, libydubus_sender |
| 483 | CaptureFrame | libubus, libubox, libblobmsg_json, libydubus_center, libydubus_sender |
| 146 | ubusd | libubox, libblobmsg_json |
| 351 | sysconfig-manager | libubus, libubox, libblobmsg_json, libydubus_center, libydubus_sender |
| 618 | wifi-manager | 同上 |
| 1641 | bt-manager | 同上 + libdbus-1 |
| 1144 | ota_mgr | 同上 |
| 1070 | input_subsytem_monitor | 同上 |
| 1057 | ueventmon | libubus, libubox, libblobmsg_json |
| 414 / 1623 / 1158 / 670 | dbus-daemon / bluetoothd / dnsmasq / mtp-server | 均仅映射 libdbus-1（414 为 daemon） |

【确证】（E-fa212a03ba85）

### 9.2 ubus.sock 路径缺失（live 异常）

- 04:33:22 首次探针：`/proc/net/unix` 仍有 `/var/run/ubus/ubus.sock` 监听 inode 2281，且 8 条 `st=03` 已连接 inode（1527/2310/2543/2895/3423/3459/9850/10574）；ubusd(146) 的 fd 7 即 inode 2281。但 `ls -la /run/ubus` 只有 `.`/`..`（目录 mtime 02:17），`/run/ubus/ubus.sock` 文件不存在；`ubus list` 输出 `Failed to connect to ubus`（`ubus list -v` 同）。【确证】（E-36f0daffec30）
- 04:35:56 复核：`stat /var/run/ubus/ubus.sock` → `No such file or directory`；`ls -la /var/run/ubus/` 空；`ubus list` 仍失败；ubusd 146 仍存活（1 线程，9 个 socket fd：1 监听 + 8 已连接）。【确证】（E-00c82824a47c）
- 对照 SNAP：`l2_06_sock_mode_ubus=0666` 且 SNAP 时 /run/ubus/ubus.sock 存在、ubusd 146 监听；`docs/L2-04` 时间线显示启动 0.65 s ubusd 即监听。故这是 **live 时刻的路径缺失**，非快照态。【确证】（numbers.json、E-00c82824a47c、docs/L2-04）
- 【推断】已建立的 8 条连接（内核 socket 对象）不受 unlink 影响，仍可与 ubusd 通信；但任何新 `ubus` 客户端（含 CLIs、本次 `ubus list`）因找不到路径而 connect 失败。这也会让 `libydubus_sender` 的 `ubus send` CLI 路径（每次新进程）全部失败——影响需实验确认。【推断】
- 【未知】谁在 02:17 左右移除了 socket 文件（目录 mtime=02:17:54，与 SysV shm 的 dtime 同秒）；是 tmpfs 清理、外部脚本还是其他进程未查。该现象已按 Proposal 记入 conflicts 提案（§13）。

## 10. 事件循环与版本

| 循环实现 | 载体 | 静态特征 | 运行面（live 采样） | 置信 |
|---|---|---|---|---|
| uloop | `libubox.so`（114 导出中的 `uloop_*`） | 导入 `epoll_create/epoll_ctl/epoll_wait,sigaction,waitpid,pipe,poll`；导出 `uloop_init/run_timeout/fd_add/fd_delete/timeout_add/set/cancel/process_add/handle_sigchld/done` | ubusd(146) 单线程 epoll；miniapp 的 `UbusCenter` 线程 wchan=do_epoll_wait；SoundRecord 2 条 UbusCenter epoll | 【确证】E-5713180f6088、E-fa212a03ba85 |
| libev 4.27（版本推断承 L3-07） | `usr/lib/libev.so.4.0.0`（54,920 B，`9113a5ea096e30dd…`，97 定义/60 未定义） | 导入 `epoll_create1/epoll_ctl/epoll_wait,eventfd,pipe,poll,sigaction,waitpid`；定义 `ev_run/ev_loop_new/ev_loop_destroy/ev_async_*/ev_timer_*/ev_io_*/ev_child_*/ev_signal_*` 等 | 仅 miniapp(222)、SoundPlayer(343)、SoundRecord(780) 映射 libev（libyddal_base 导入 `ev_loop_new/ev_loop_destroy`，承 L3-03 imports_all.tsv） | 【确证】映射；ev_* 具体调用点【未知】 |
| Asio epoll_reactor | libyddal_base / adapter_core | 导出/导入 `asio::detail::epoll_reactor` 符号（L3-03 namespaces.tsv） | miniapp 线程 `asio_for_ws`×2、`asio_for_timer`、`SoundPlayer`/`SoundRecord` 的 `asio_for_*`，wchan=do_epoll_wait | 【确证】符号+线程名；对应关系【推断】 |
| libevent 2.1.12-stable | `usr/lib/libevent-2.1.so.7.0.1`（317,568 B，`0663cb54f3ec684b…`，641 定义/106 未定义） | 导入 `epoll_*,timerfd_*,eventfd,socketpair,sigaction`；DT_NEEDED 消费者 0；无进程映射 | 无 | 【确证】E-5713180f6088、E-ea7ad1acf5ed（数值 `l3_07_libevent_version`、`l3_07_revdeps_libev=20`） |

- 三种"循环"并存的分工（推断）：ubus 控制面用 **uloop**（libubox/ubusd/ydubus_center）；OEM 业务/音频/相机用 **libev + Asio epoll**（各自线程）；libevent 只是被安装的依赖，当前无消费者与运行映射。【推断】
- libev 的 20 个 DT_NEEDED 消费者：19 个 OEM yddal/JSAPI/二进制（`libyddal_adapter/base/base_ipc/business*/common_*/db.so`、SoundPlayer、SoundRecord、ResourceManager、libjsapi_export_core/export）加 `usr/lib/libuwsc.so.3.3.5`；与本卡独立全树复算（20）一致（`l3_07_revdeps_libev=20`）。【确证】（E-ea7ad1acf5ed）

## 11. 数据格式要点

- **ubus 事件（发送侧）**：`ydubus_sender_send_event(id, payload)` 把 payload 序列化为文本并拼进 shell 命令 `ubus send <topic> <payload>`；转义函数 0x11a8/0x1238 的存在与 `sprintf("ubus send %s %s%c")` 说明 payload 按 JSON 文本传递（`ubus` CLI 的 `blobmsg_add_json_from_string` 导入印证）。【确证】字符串/反汇编；【推断】JSON 转义细节
- **ubus 事件（接收侧）**：`ydubus_center_init` 注册 5 个 `uevent.*` 接收主题（§4.4），回调链导入 `blobmsg_format_json_with_cb` 把 blobmsg 转 JSON 交给 C++ 观察者（`YUbusCenterPrivate` 构造中建立 25 个 `ObserverImpl` 字符串/音频键）。【确证】符号/反汇编；【推断】观察者键=事件字段/主题
- **共享内存**：段头含 `sem_t` 类字段（`m_shm->semRead/semWrite` 字符串）；`YShmSync` 同步读写（write/read + semTimedWait）、`YShmAsync` 异步（semaphore(int)）；消息以 `MsgType` 标记（结构【未知】）。【确证】符号/字符串；布局【未知】
- **D-Bus**：按 libdbus 1.3.x 标准线上协议通信（libdbus-1.so.3.19.4）【推断】；未抓报文【未知】；BlueZ 对象串见 docs/L0-08。【确证】符号/字符串
- **本地调试 socket**：HTTP/1.1 文本请求（`miniapp_cli` 字符串 `HTTP/1.1`；falcon 解析 prot/method/uri/qs）。【确证】字符串；协议字段【未知】

## 12. 版本差异

- 单一快照 SNAP-2026-12-15，无历史版本对比；本卡只能做同快照内并存版本比较：【确证】
  - libdbus 文件 `libdbus-1.so.3.19.4`（SONAME `libdbus-1.so.3`）；libev `libev.so.4.0.0`（SONAME `libev.so.4`，版本串 4.27 为 L3-07 推断）；libevent `2.1.12-stable`（`l3_07_libevent_version`）；libubus/libubox/libydubus_* 无版本后缀（SONAME 与文件名同）。【确证】E-5713180f6088、numbers.json
  - `libevent` 虽为 2.1.12-stable 且导出 641，但 DT_NEEDED 消费者 0 且 live 无映射；实际 ubus 控制面是 `libubox` 的 uloop，业务面是 `libev` + Asio。**"装了 libevent 并不表示它在用"**。【确证】E-ea7ad1acf5ed、E-fa212a03ba85

## 13. Proposal（单一事实源提案，未改源文件）

Proposal: numbers.json 新增 `l4_07_elf_scanned = 1068`（source: evidence/L4-07/02_static_ipc_elf.json；method: rootfs_x 非符号链接 ELF 逐个读 PT_DYNAMIC，pyelftools；12 个解析失败）。
Proposal: numbers.json 新增 `l4_07_live_sha_match = 17`（source: 01_live_probe.txt LIB_HASHES；method: 17 个库/二进制 sha256 与 inventory.json 全等；snapshot 设备时刻 2026-12-16 04:33 CST）。
Proposal: numbers.json 新增 `l4_07_live_procs = 164`、`l4_07_live_threads = 283`、`l4_07_live_threads_by_proc = {miniapp:51, SoundPlayer:11, SoundRecord:20, CaptureFrame:3, guardian_run_each:1, ubusd:1, dbus-daemon:1, ota_mgr:1, wifi-manager:3, bt-manager:3, sysconfig-manager:2}`（source: evidence/L4-07/03_live_maps_threads.txt；method: /proc/*/status Threads 求和；时刻 2026-12-16 04:41:58 CST）。
Proposal: numbers.json 新增 `l4_07_core_lib_defined = {libubus:31, libubox:114, libblobmsg_json:6, libydubus_sender:10, libydubus_center:3, libdbus-1:547, libev:97, libevent:641, libyddal_base_ipc:911}`（source: 02_static_ipc_elf.json / 04_exports_defined.tsv；method: .dynsym 有名符号已定义计数）。
Proposal: numbers.json 新增 `l4_07_revdeps = {libubus.so:22, libubox.so:25, libblobmsg_json.so:17, libydubus_sender.so:45, libydubus_center.so:38, libdbus-1.so.3:41, libev.so.4:20, libevent-2.1.so.7:0, libyddal_base_ipc.so:18}`（source: 05b_revdeps.tsv；method: rootfs_x 1068 ELF 的 DT_NEEDED 计数；libev=20 与既有 l3_07_revdeps_libev=20 一致）。
Proposal: numbers.json 新增 `l4_07_ydubus_sender_topics = 31`（source: 06_disasm_shims.txt 的 libydubus_sender.so 字符串；method: 正则 `^yd_[a-z0-9_]+\.[a-z0-9_.]+$` 去重计数）。
Proposal: numbers.json 新增 `l4_07_sysv_shm_segments_live = 7`、`l4_07_sysv_shm_bytes_live = 10558184`、`l4_07_dev_shm_sem_files_live = 14`、`l4_07_sysv_sem_arrays_live = 3`（source: 01_live_probe.txt 的 /proc/sysvipc/{shm,sem} 与 /dev/shm 列表；时刻 2026-12-16 04:33 CST）。
Proposal: numbers.json 备注：`l0_06` 的 SoundPlayer 快照线程数为 10，本卡 live 04:33 CST 读数为 11（source: evidence/L4-07/01_live_probe.txt；不修改既有键，仅注记时间差）。
Proposal: conflicts.md 新增一条（类型：过期/作用域）：甲——SNAP 时 `/var/run/ubus/ubus.sock` 存在、0666（numbers `l2_06_sock_mode_ubus`；docs/L2-04）；乙——2026-12-16 04:33–04:35 CST live 该路径 ENOENT、`ubus list` 失败，但 ubusd 146 仍持监听 inode 2281；证据：E-36f0daffec30、E-00c82824a47c；owner：整合编辑/证据管理员；status：open；下一步：查 02:17 删除来源（tmpfs 清理/外部脚本）、复测新客户端连接。
Proposal: docs/L3-03 的 unknowns "libydubus_sender.so 的未定义符号中无 ubus_*，其调用 ubus 的实际路径未还原" 可由本卡结论关闭：实际路径为 `youdao_console_run` → shell `ubus send <topic> <json>`（E-3f8fb78de1f5、E-aa2ed571ad59）；供 Lead/整合编辑同步，他桶文件本卡未改。
Proposal: glossary 可收录「UbusCenter（线程名）」「youdao_console_run（libydhal_base 导出的 shell 命令执行助手）」，待整合编辑裁定。

## 14. 证据索引（均在本卡 manifest.json）

| E 编号 | 文件 | 内容 |
|---|---|---|
| E-5713180f6088 | 02_static_ipc_elf.json | 23 个 ELF 的 sha256/NEEDED/dynsym/字符串 + 1068 ELF 反依赖 |
| E-36f0daffec30 | 01_live_probe.txt | live 04:33 CST 只读探针（17 哈希、23 进程、socket、shm、sysvipc、ubus list） |
| E-00c82824a47c | 01b_live_confirm.txt | live 04:35 CST ubus.sock 路径复核 |
| E-fa212a03ba85 | 03_live_maps_threads.txt | live 04:41 CST 线程总数/关键进程线程数/映射 IPC 库的进程 |
| E-befad118db30 | 03b_static_summary.txt | 静态汇总 |
| E-82700f73ee7f | 04_exports_defined.tsv | 已定义 dynsym 全表 |
| E-1f92a30e226e | 05_undefined_symbols.tsv | 未定义导入表 |
| E-ea7ad1acf5ed | 05b_revdeps.tsv | DT_NEEDED 反依赖 |
| E-3f8fb78de1f5 | 06_disasm_shims.txt | sender/center/youdao_console_run 反汇编 + sender 全字符串 |
| E-aa2ed571ad59 | 07_disasm_sender_helper.txt | sender 0x1344 helper（sprintf → youdao_console_run） |
| E-94521411f75c | 08_center_strings_sender_templates.txt | center 全字符串 + sender 模板地址 |
| E-6820184a1238 | 08_strings_ipc.txt | 23 文件 IPC 字符串摘录 |
| E-295d70b5a781 | 09_disasm_base_ipc.txt | YUbusCenterPrivate/YUbusCenter/YUbusSender 构造 |
| E-8a9bc9bdf81b | 10_disasm_ubuscenter_thread.txt | YUbusCenter 线程 lambda @0x51aa8 |
| E-95db97b756c9 | 11_signal_decode.txt | live 信号掩码解码 |
| E-e1f2996e2baf | EVIDENCE.md | 证据包说明（复现/脱敏/限制） |
| E-3ec8f72f237c / E-7901872d5ebb / E-e5bce718a8de | scripts/analyze_ipc.py / disasm_ipc.py / disasm_range.py | 静态分析脚本 |
| E-53589a9e4b1e / E-4ac0f0797c0d | scripts/build_derived.py / build_manifest.py | 派生/清单脚本 |
| E-8ff518e2ae85 / E-d2dd02648117 / E-7e3597265bc5 | scripts/probe_pen.sh / probe_confirm.sh / probe_maps.sh | 只读探针脚本 |

交叉引用（外部卡/证据，不属本 manifest）：[L3-03 libyddal 平台层](./L3-03-libyddal平台层.md)（ydubus 垫片、YShm 符号）、[L3-07 网络库](./L3-07-网络库.md)（libev/libevent 版本与反依赖）、[L2-02 guardian_run](./L2-02-guardian_run守护模型.md)（信号面/守护模型）、[L2-04 常驻进程](./L2-04-常驻进程.md)、[L2-06 用户权限与进程模型](./L2-06-用户权限与进程模型.md)（socket 权限/tasks 快照）、[L0-06 音频](./L0-06-音频.md)（SoundPlayer/SoundRecord 线程/shm）、[L1-05 调试与日志接口](./L1-05-调试与日志接口.md)（miniapp-dbg.socket）、[L2-01 init 体系](./L2-01-init体系与init.d脚本.md)（ubusd/dbus-daemon 启动）。

## 15. 覆盖说明与未知

- 覆盖：ubus 4 个核心库 + 2 个垫片 + C++ 包装的导出/导入/反汇编；D-Bus 2 个文件；共享内存机制 + live SysV/Posix 采样；9 类本地 socket；14 个关键进程的线程数/线程名/wchan/信号掩码；libev/libevent/uloop/Asio 四种事件循环；1068 ELF 反依赖。【确证】本卡 manifest 24 个条目（E-5713180f6088、E-36f0daffec30、E-fa212a03ba85）
- 【未知】见 front-matter `unknowns`（单次只读窗口、ubus.sock 缺失原因、SoundRecord 10 条 UbusCenter 线程来源、SysV 段与 shm 名对应、MsgType 布局、D-Bus 消息/服务名、libev 具体回调、订阅矩阵、版本历史）。
