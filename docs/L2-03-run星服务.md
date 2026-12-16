---
id: L2-03
layer: L2
title: run*服务(7个)
rubric: F
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: L2 run* 启动壳：/usr/bin/run* 脚本（S01/S22 直启 7 个核心 + S50launcher 6 个 + 事件驱动 2 个，共 15 个）的脚本原文、exec 目标、环境变量、实测 ps、调用点、权限与状态机
owner: w2
reviewer: ""
evidence: evidence/L2-03/manifest.json
unknowns:
  - "恢复分支未实跑：本轮只读采集，未 kill、未重启，guardian_run 重拉 run* 壳的实际间隔与行为未知"
  - "runGsorChger 的触发事件与频率未实测（只在 input-event-daemon 配置里见 gsensor 绑定）；runLcdEsd 的触发条件（lcdesd 绑定）与 hal-screen 实现未测"
  - "runCapFrame 在 Orange 板仅在 height==480 时改写 VENDOR_SENSOR_CALIBRATION_ID；本机当前校准参数 360x496，未观测到写动作，写入行为本身未验证"
  - "runBtMgr 子进程 bt-manager 的环境变量 SN（脚本 export）未采集（避免敏感值），vendor_storage 取值未验证"
  - "wpa_supplicant 被单独重启后 wifi-manager 是否重连未知"
  - "runBluez 流程里 hciattach 实测 PPID=1（推断由 bt_init.sh 拉起并自行 daemonize），不在 guardian_run 直管链上，其单独崩溃后的恢复路径未知"
  - "runResourceManager、runRkbtServer、runCapTools、runUbusd、run_screen_test.sh 在 etc/usr/bin/usr/sbin 的 grep 中无调用点，实际用途与被谁调用未知"
  - "runSysconfigMgr 第 23 行的 -z 判断把 sku 写成字面量（缺少 $ 符），恒假，Exam_V0 默认 SKU 分支是否曾生效未知（静态推断为永不生效）"
  - "runWpas 第 47-48 行 try_count=30 / try_insmod=3 声明后未使用，是否有历史版本用它们做超时未知"
  - "本桶未覆盖运行中的 dbus-daemon（经 runDbus 启动，进程归 L2-04）；mode 0700 的两个 monitor 脚本是否被非 root 调用未知"
updated_at: 2026-12-16
---

# L2-03 run*服务(7个)

> 桶名沿用 coverage.json 的「run*服务(7个)」：7 = S01systeminit / S22-app-launcher 直接交给 guardian_run 的 7 个 /usr/bin/run* 入口。按 W2 任务书，本卡同时覆盖 S50launcher 的 6 个 run* 入口与事件驱动的 runGsorChger / runLcdEsd，并对 /usr/bin/run* 全量 21 个普通文件给出清单。
> 文内证据短别名均可在 [manifest](../evidence/L2-03/manifest.json) 解析（E 编号 = E- 加该文件 sha256 前 12 位）。
> 置信标注约定：**【确证】** = 本桶采集的实测输出或快照文件原文直接可见；**【推断】** = 由确证事实推导、未直接观测；**【未知】** = 本检查范围未确认。

## 0. 结论速览

1. **13 个 guardian_run 托管入口全部是 run* 壳**：7 个核心（runDictPen、runSysconfigMgr、runSoundPlayer、runSoundRecord、runCapFrame、runWpas、runWifiMgr）+ 6 个 S50launcher 入口（run_uevent_monitor、run_input_event_monitor、runBluez、runBlueAlsa、runBtMgr、runOtaMgr）。本次实测 14 个 guardian_run 中 13 个的命令行是 /usr/bin/run*，第 14 个是 ubusd（不属本桶）。【确证】（E-c6f2321d74a6；与 numbers.json 的 l2_04_guardian_run_instances=14 一致）
2. **每个 run* 壳都是「先 killall -9 同名业务进程（11/13 个）→ 以前台方式 fork+exec 业务进程 → shell 自己 wait」**：实测业务进程 PPID = 壳 PID（222→162→159、343→326→323 等），壳不 exec 替换自身；所以 guardian_run 的直接子进程是 shell，业务进程退出后 shell 继续跑收尾（记账 / 关灯 / 搬日志 / 轮转）再退出，之后 guardian_run 才重载并重新拉起 shell。【确证】（E-c6f2321d74a6、E-514659aea6ea、E-f09ccbdc307c、E-805439e713c2）
3. **run* 壳的环境继承自 /etc/profile → /etc/profile.d/bootenv.sh**：31 项基础环境（S01 组多 LC_ALL=zh_CN.utf8 共 32 项；S22/S50 组 30 项，无 OLDPWD、无 LC_ALL）。其中 SLOT=_a 来自 /proc/cmdline 的 androidboot.slot_suffix=_a，ALSA_LIB_ADD_GAIN=1、ALSA_LIB_IS_DMIC=1 由 bootenv.sh 按板型导出，SN 为空串。这解开了 runDictPen 第 65 行判断 SLOT 不等于 _r 的来源：SLOT 不在脚本里定义，而在启动环境里。【确证】（E-514659aea6ea、E-db2467a095be、E-b6c93147a4e7）
4. **runGsorChger / runLcdEsd 不是常驻服务**：二者只在 /etc/input-event-daemon_Orange.conf 里以 gsensor = /usr/bin/runGsorChger、lcdesd = /usr/bin/runLcdEsd 绑定为 input-event-daemon 的事件钩子；S99input-event-daemon:93 开机还直接调用一次 runGsorChger。实测 ps 无这两个进程（一次性脚本）。【确证】（E-f72bed53d21c、E-3cfdc0d96a1e、E-c6f2321d74a6）
5. **依赖等待全部是无超时死等**：runWpas 等 ifconfig -a 出现 wlan0；runWifiMgr 等 ps 里出现 wpa_supplicant；runBtMgr 等 ps 里出现 bluetoothd；runBluez 的 bes 分支等 cat /dev/bes2600 输出 bt_opened（其余板型等 hci0）。四个 while 循环都没有计数上限（runWpas 里定义的 try_count=30、try_insmod=3 并未被引用）。【确证】（E-805439e713c2 各脚本原文）
6. **静态缺陷与副作用**：runSysconfigMgr:23 的条件 [ -z "sku" ] 少写 $ → 恒假，Exam_V0 默认 SKU 分支永不生效；runCapFrame:61-79 在 Orange 板每次启动读 VENDOR_SENSOR_CALIBRATION_ID，若 height==480 就 vendor_storage -w 改写校准参数（本机实测参数为 360x496，未触发改写）；S22-app-launcher:7 的 stop 分支 killall guardian_run 会连别的 guardian_run（含 ubusd 的监管壳）一起杀掉；runOtaMgr:14-16 把 /etc/client.crt 复制到 /tmp（证书文件名按要求不录）。【确证】（脚本静态原文）；【推断】（实际影响未做故障注入验证）

## 1. 口径、采集条件与证据索引

### 1.1 桶名「7 个」的口径与覆盖范围

| 类别 | 数量 | 脚本 | 与本桶关系 |
|---|---:|---|---|
| 核心（S01systeminit 6 + S22-app-launcher 1） | 7 | runDictPen、runSysconfigMgr、runSoundPlayer、runSoundRecord、runCapFrame、runWpas、runWifiMgr | 本桶主对象（§5 逐个） |
| S50launcher 的 run* 入口 | 6 | run_uevent_monitor、run_input_event_monitor、runBluez、runBlueAlsa、runBtMgr、runOtaMgr | 按任务书覆盖（§6） |
| 事件驱动（input-event-daemon 钩子） | 2 | runGsorChger、runLcdEsd | 按任务书覆盖（§7） |
| 非 guardian 的 run 脚本 | 1 | runDbus（S01systeminit:669 调 /usr/bin/runDbus start） | 仅列清单，运行中的 dbus-daemon 归 L2-04 |
| 快照中无任何调用点的 run* 文件 | 5 | runUbusd、runResourceManager、runRkbtServer、runCapTools、run_screen_test.sh | 仅列清单（§8） |

磁盘合计 21 个 /usr/bin/run* 普通文件（另 runcon、run-parts 为 busybox/coreutils 符号链接，不计）。【确证】（E-805439e713c2、E-5668f15e276a）

### 1.2 采集条件

| 项 | 值 |
|---|---|
| 静态基线 | SNAP-2026-12-15：服务器解包树 rootfs_x（system_a.img erofs 解包）；21 个 run* 脚本正文 sha256 与 inventory.json 及远端 sha256sum 三方比对 21/21 一致（E-5668f15e276a） |
| 运行态 | 另一次开机的只读采集：btime=1797344569，uptime=12971.36 s（约 3h36m）；与 W1/L2-04 记录的开机（btime=1797340550）不是同一次启动（E-c6f2321d74a6） |
| 采集方式 | 笔侧：ssh 管道 sh -s 只读脚本（E-65861e8b80e3、E-0842f6487d60、E-92d39eead68c）；服务器：ssh 管道 sudo sh -s（E-4ec6f9577adf、E-94da7e6742e1、E-5f2d19bbd14e）；本地复算（E-373cecbd385a、E-eaa82704fa04） |
| 只读性 | 未 kill、未重启、未写配置；笔上未落任何文件；所有命令为 ps / cat / readlink / grep / ls / awk |
| 脱敏 | SN→MEB0...；设备 IP→<pen-ip>；MAC→<MAC>；本机路径、密钥、服务器账号路径不入库；E-731656199109 扫描 0 命中 |

### 1.3 证据索引（20 条，全部 Tier 1）

| E-ID | 文件 | 类型 | 内容 |
|---|---|---|---|
| E-c6f2321d74a6 | evidence/L2-03/01_ps_run_services.txt | recorded | 实测 ps：btime/uptime、14 个 guardian_run、13 个 run* 壳、受管业务子进程 |
| E-514659aea6ea | evidence/L2-03/02_proc_shell.txt | recorded | 27 个 guardian_run / run* 壳进程的 cmdline、exe、Uid/Gid/CapEff、starttime_ticks、fd0-2、environ |
| E-f09ccbdc307c | evidence/L2-03/03_business_children.txt | recorded | 16 个受管业务子进程的 cmdline/exe/status/starttime |
| E-805439e713c2 | evidence/L2-03/04_runscripts_snapshot.txt | recorded | 快照 rootfs_x 中 21 个 /usr/bin/run* 脚本原文 + sha256sum + ls -l |
| E-f72bed53d21c | evidence/L2-03/05_callers.txt | recorded | init.d/inittab 对 run*/guardian_run 的引用（带行号）+ runGsorChger/runLcdEsd 全文引用 |
| E-3cfdc0d96a1e | evidence/L2-03/06_initd_context.txt | recorded | inittab、S01systeminit 560-700、S22-app-launcher、S50launcher、S99input-event-daemon 60-120、input-event-daemon_Orange.conf 原文 |
| E-5668f15e276a | evidence/L2-03/07_script_hash_check.txt | replay | 21 个 run* 脚本正文 sha256 三方比对（21/21 一致） |
| E-8a47459a81a6 | evidence/L2-03/08_timeline.txt | replay | 由 /proc/pid/stat 第22字段推导的启动时序（HZ=100 假设） |
| E-db2467a095be | evidence/L2-03/09_bootenv_rcs.txt | recorded | etc/profile.d/bootenv.sh（SN/SLOT/ALSA_LIB_* 来源）与 etc/init.d/rcS 原文 |
| E-b6c93147a4e7 | evidence/L2-03/10_extra_probe.txt | recorded | 笔侧探针：androidboot.slot_suffix=_a、/tmp 崩溃计数文件不存在、wpa.log 校验通过、Capframe 校准参数 360x496、save_core=0、/tmp/.screen_state=screen_on=0 与 charge_cur=6 |
| E-65861e8b80e3 | evidence/L2-03/scripts/collect_01_ps.sh | replay | 采集脚本：笔侧 ps / uptime |
| E-0842f6487d60 | evidence/L2-03/scripts/collect_02_proc.sh | replay | 采集脚本：guardian_run 与 run* 壳的 status/starttime/environ/fd |
| E-92d39eead68c | evidence/L2-03/scripts/collect_03_business.sh | replay | 采集脚本：受管业务子进程 status/starttime |
| E-4ec6f9577adf | evidence/L2-03/scripts/collect_static.sh | replay | 采集脚本：rootfs_x 上 run* 原文与 sha256 |
| E-94da7e6742e1 | evidence/L2-03/scripts/collect_static_callers.sh | replay | 采集脚本：调用点与引用 grep |
| E-5f2d19bbd14e | evidence/L2-03/scripts/collect_static_initd.sh | replay | 采集脚本：init.d 上下文摘录 |
| E-373cecbd385a | evidence/L2-03/scripts/derive_timeline.py | replay | 复算：starttime_ticks → 启动时序 |
| E-eaa82704fa04 | evidence/L2-03/scripts/verify_script_hashes.py | replay | 复算：脚本正文 sha256 三方比对 |
| E-731656199109 | evidence/L2-03/scripts/redact_scan.py | replay | 复算：脱敏扫描 |
| E-29eb2226ec6f | evidence/L2-03/scripts/make_manifest.py | replay | 生成 manifest（sha256 内容寻址） |

## 2. run* 总图：文件清单、调用点与常驻性

### 2.1 /usr/bin/run* 全量 21 个普通文件（inventory.json 与快照 sha256 一致）

| # | 路径 | 字节 | mode | sha256 前 12 | 实测常驻 | 调用点（快照行号） |
|---:|---|---:|---|---|---|---|
| 1 | usr/bin/runBlueAlsa | 1865 | 0755 | dc7aed72eafe | 是 | S50launcher:23 |
| 2 | usr/bin/runBluez | 2685 | 0755 | 58eac84ad290 | 是 | S50launcher:22 |
| 3 | usr/bin/runBtMgr | 1020 | 0755 | 9774fce722ab | 是 | S50launcher:25 |
| 4 | usr/bin/runCapFrame | 3205 | 0755 | 46691bfe85e3 | 是 | S01systeminit:595 |
| 5 | usr/bin/runCapTools | 922 | 0755 | 650a820ab34e | 否 | 未见调用点 |
| 6 | usr/bin/runDbus | 1691 | 0755 | 0cc1478d9c80 | 是（dbus-daemon） | S01systeminit:669（非 guardian） |
| 7 | usr/bin/runDictPen | 1907 | 0755 | d24479f284fc | 是 | S01systeminit:578 |
| 8 | usr/bin/runGsorChger | 500 | 0755 | 6747cf2557e1 | 否（一次性） | input-event-daemon gsensor 钩子；S99input-event-daemon:93 |
| 9 | usr/bin/runLcdEsd | 46 | 0755 | dc7fc869a492 | 否（一次性） | input-event-daemon lcdesd 钩子 |
| 10 | usr/bin/runOtaMgr | 442 | 0755 | dde47fd3738f | 是 | S50launcher:26 |
| 11 | usr/bin/runResourceManager | 932 | 0755 | c1915193e236 | 否 | 未见调用点 |
| 12 | usr/bin/runRkbtServer | 791 | 0755 | 32926b00092b | 否 | 未见调用点 |
| 13 | usr/bin/runSoundPlayer | 1055 | 0755 | d1bda6d2a6e9 | 是 | S01systeminit:584（带参数 start） |
| 14 | usr/bin/runSoundRecord | 1344 | 0755 | 15ed0d814962 | 是 | S22-app-launcher:4（带参数 start） |
| 15 | usr/bin/runSysconfigMgr | 1571 | 0755 | ecc5bd4b8a90 | 是 | S01systeminit:582 |
| 16 | usr/bin/runUbusd | 57 | 0755 | 1ff24a1f0860 | 否 | 未见调用点（ubusd 由 S01systeminit:641 直接 guardian_run，不用此脚本） |
| 17 | usr/bin/runWifiMgr | 747 | 0755 | a626e6eb89f1 | 是 | S01systeminit:671 |
| 18 | usr/bin/runWpas | 2368 | 0755 | 8c6f3b807e6a | 是 | S01systeminit:670 |
| 19 | usr/bin/run_input_event_monitor | 302 | 0700 | d74fce2ff3ed | 是 | S50launcher:20 |
| 20 | usr/bin/run_screen_test.sh | 262 | 0755 | e80900398451 | 否 | 未见调用点（测试脚本） |
| 21 | usr/bin/run_uevent_monitor | 241 | 0700 | 0b358b1022f7 | 是 | S50launcher:19 |

【确证】（字节/mode/sha256：E-805439e713c2、E-5668f15e276a；常驻与调用点：E-c6f2321d74a6、E-f72bed53d21c）

### 2.2 两条启动网（实测父子链）

S01systeminit（rcS 调 start；实测 0.69–2.25 s）：

~~~text
guardian_run /usr/bin/runDictPen            159 → /bin/sh /usr/bin/runDictPen 162 → /usr/bin/miniapp 222
  … wait_miniapp_finish（/tmp/MiniappCreateFinishFlag）…
guardian_run /usr/bin/runSysconfigMgr       322 → /bin/sh runSysconfigMgr 325 → /usr/bin/sysconfig-manager 351（MEB0... + SKU）
guardian_run /usr/bin/runSoundPlayer start  323 → /bin/sh runSoundPlayer start 326 → /oem/YoudaoDictPen/output/SoundPlayer 343
guardian_run /usr/bin/runCapFrame           373 → /bin/sh runCapFrame 379 → /usr/bin/CaptureFrame 483
runDbus start（非 guardian，不在本桶）        → dbus-daemon --system
guardian_run /usr/bin/runWpas               423 → /bin/sh runWpas 428 → /usr/sbin/wpa_supplicant -Dnl80211 -iwlan0 -c/userdata/cfg/wpa_supplicant.conf 545
guardian_run /usr/bin/runWifiMgr            424 → /bin/sh runWifiMgr 427 → /usr/bin/wifi-manager 1 618
~~~

S22-app-launcher:4 与 S50launcher:19-26（实测 4.14–7.21 s）：

~~~text
guardian_run /usr/bin/runSoundRecord start        746 → /bin/sh runSoundRecord start 748 → /oem/YoudaoDictPen/output/SoundRecord 780
guardian_run /usr/bin/run_uevent_monitor         1036 → /bin/sh run_uevent_monitor 1041 → /usr/bin/ueventmon 1057
guardian_run /usr/bin/run_input_event_monitor    1050 → /bin/sh run_input_event_monitor 1052 → /usr/bin/input_subsytem_monitor 1070
guardian_run /usr/bin/runBluez                   1059 → /bin/sh runBluez 1061 →（bt_init.sh → hciattach 1591）+ bluetoothd 1623
guardian_run /usr/bin/runBlueAlsa                1072 → /bin/sh runBlueAlsa 1075 → /usr/bin/bluealsa ... 1147
guardian_run /usr/bin/runBtMgr                   1085 → /bin/sh runBtMgr 1088 → /usr/bin/bt-manager 0 1641
guardian_run /usr/bin/runOtaMgr                  1100 → /bin/sh runOtaMgr 1106 → /usr/bin/ota_mgr 1144
~~~

【确证】（E-c6f2321d74a6）

### 2.3 调用点原文（快照 init.d 行号）

~~~text
etc/init.d/S01systeminit:578:    /usr/bin/guardian_run /usr/bin/runDictPen &
etc/init.d/S01systeminit:582:    /usr/bin/guardian_run /usr/bin/runSysconfigMgr &
etc/init.d/S01systeminit:584:    /usr/bin/guardian_run /usr/bin/runSoundPlayer start &
etc/init.d/S01systeminit:595:    /usr/bin/guardian_run /usr/bin/runCapFrame &
etc/init.d/S01systeminit:603:    kill_services runCapFrame
etc/init.d/S01systeminit:641:        /usr/bin/guardian_run ubusd &
etc/init.d/S01systeminit:669:        /usr/bin/runDbus start
etc/init.d/S01systeminit:670:        /usr/bin/guardian_run /usr/bin/runWpas &
etc/init.d/S01systeminit:671:        /usr/bin/guardian_run /usr/bin/runWifiMgr &
etc/init.d/S22-app-launcher:4:    /usr/bin/guardian_run /usr/bin/runSoundRecord start &
etc/init.d/S50launcher:19:  guardian_run_service /usr/bin/run_uevent_monitor
etc/init.d/S50launcher:20:  guardian_run_service /usr/bin/run_input_event_monitor
etc/init.d/S50launcher:21:  #guardian_run_service /usr/bin/runWpas      （注释掉）
etc/init.d/S50launcher:22:  guardian_run_service /usr/bin/runBluez
etc/init.d/S50launcher:23:  guardian_run_service /usr/bin/runBlueAlsa
etc/init.d/S50launcher:24:  #guardian_run_service /usr/bin/runWifiMgr   （注释掉）
etc/init.d/S50launcher:25:  guardian_run_service /usr/bin/runBtMgr
etc/init.d/S50launcher:26:  guardian_run_service /usr/bin/runOtaMgr
etc/init.d/S99input-event-daemon:93:        /usr/bin/runGsorChger
~~~

- S50launcher 的 guardian_run_service()（:6-13）先 [ -f "$service_name" ] 判断存在，再 guardian_run $service_name & 并 sleep 0.01；所以只有 S50 的 6 项（runWpas/runWifiMgr 两行被注释，实际由 S01systeminit:670-671 启动）。【确证】（E-3cfdc0d96a1e、E-f72bed53d21c）
- S50launcher start 还先 rm -rf /data/applog/ota.log（:18），末尾跑 /usr/bin/en_swap.sh（:27）。【确证】（E-3cfdc0d96a1e）
- stop 侧：S50launcher:40-71 先写 /tmp/guard_list，killall guardian_run（kill_services），再逐个 killall 业务进程；S22-app-launcher:7 stop 直接 killall guardian_run；S01systeminit:682-683 stop killall runSoundRecord / runDictPen，capture_frame_stop 调 kill_services runCapFrame。【确证】（E-3cfdc0d96a1e）

## 3. 启动时序（本次开机实测）

btime=1797344569；t = /proc/pid/stat 第 22 字段（starttime_ticks）/ 100（HZ=100 假设，与 W1 用 dmesg 交叉核对的方法一致）。完整 42 行见 E-8a47459a81a6；下表为 run* 相关子集。

| t (s) | ticks | PID | cmdline |
|---:|---:|---:|---|
| 0.66 | 66 | 137 | /usr/bin/guardian_run ubusd |
| 0.69 | 69 | 159 | /usr/bin/guardian_run /usr/bin/runDictPen |
| 0.69 | 69 | 162 | /bin/sh /usr/bin/runDictPen |
| 0.77 | 77 | 222 | /usr/bin/miniapp |
| 2.03 | 203 | 322 | /usr/bin/guardian_run /usr/bin/runSysconfigMgr |
| 2.03 | 203 | 323 | /usr/bin/guardian_run /usr/bin/runSoundPlayer start |
| 2.03 | 203 | 325 | /bin/sh /usr/bin/runSysconfigMgr |
| 2.03 | 203 | 326 | /bin/sh /usr/bin/runSoundPlayer start |
| 2.07 | 207 | 343 | /oem/YoudaoDictPen/output/SoundPlayer |
| 2.08 | 208 | 351 | /usr/bin/sysconfig-manager MEB0... OVERHEAD_Y01_SKU_CHN_PRO |
| 2.15 | 215 | 373 | /usr/bin/guardian_run /usr/bin/runCapFrame |
| 2.15 | 215 | 379 | /bin/sh /usr/bin/runCapFrame |
| 2.25 | 225 | 423 | /usr/bin/guardian_run /usr/bin/runWpas |
| 2.25 | 225 | 424 | /usr/bin/guardian_run /usr/bin/runWifiMgr |
| 2.25 | 225 | 427 | /bin/sh /usr/bin/runWifiMgr |
| 2.25 | 225 | 428 | /bin/sh /usr/bin/runWpas |
| 2.38 | 238 | 483 | /usr/bin/CaptureFrame |
| 2.52 | 252 | 545 | /usr/sbin/wpa_supplicant -Dnl80211 -iwlan0 -c/userdata/cfg/wpa_supplicant.conf |
| 2.73 | 273 | 618 | /usr/bin/wifi-manager 1 |
| 4.14 | 414 | 746 | /usr/bin/guardian_run /usr/bin/runSoundRecord start |
| 4.14 | 414 | 748 | /bin/sh /usr/bin/runSoundRecord start |
| 4.21 | 421 | 780 | /oem/YoudaoDictPen/output/SoundRecord |
| 4.70 | 470 | 1036 | /usr/bin/guardian_run /usr/bin/run_uevent_monitor |
| 4.70 | 470 | 1041 | /bin/sh /usr/bin/run_uevent_monitor |
| 4.71 | 471 | 1050 | /usr/bin/guardian_run /usr/bin/run_input_event_monitor |
| 4.71 | 471 | 1052 | /bin/sh /usr/bin/run_input_event_monitor |
| 4.73 | 473 | 1057 | /usr/bin/ueventmon |
| 4.73 | 473 | 1059 | /usr/bin/guardian_run /usr/bin/runBluez |
| 4.73 | 473 | 1061 | /bin/sh /usr/bin/runBluez |
| 4.74 | 474 | 1070 | /usr/bin/input_subsytem_monitor |
| 4.75 | 475 | 1072 | /usr/bin/guardian_run /usr/bin/runBlueAlsa |
| 4.75 | 475 | 1075 | /bin/sh /usr/bin/runBlueAlsa |
| 4.77 | 477 | 1085 | /usr/bin/guardian_run /usr/bin/runBtMgr |
| 4.77 | 477 | 1088 | /bin/sh /usr/bin/runBtMgr |
| 4.79 | 479 | 1100 | /usr/bin/guardian_run /usr/bin/runOtaMgr |
| 4.79 | 479 | 1106 | /bin/sh /usr/bin/runOtaMgr |
| 4.86 | 486 | 1144 | /usr/bin/ota_mgr |
| 4.87 | 487 | 1147 | /usr/bin/bluealsa --profile=a2dp-source --profile=hfp-ag --a2dp-volume --sbc-quality=0 |
| 6.81 | 681 | 1591 | hciattach -s 1500000 /dev/ttyS1 bes 1500000 flow nosleep |
| 7.05 | 705 | 1623 | /usr/libexec/bluetooth/bluetoothd -C -n -d -E |
| 7.21 | 721 | 1641 | /usr/bin/bt-manager 0 |

【确证】（E-8a47459a81a6、E-c6f2321d74a6）；说明：PID 与 W1/L2-04 记录不同（另一次开机），但顺序与依赖一致：hciattach 6.81 s → bluetoothd 7.05 s → bt-manager 7.21 s。bt-manager 实测 PPID=1088（runBtMgr 壳）而非 guardian_run，说明脚本的 bluetoothd 等待循环（runBtMgr:12-21）在 7.05 s 后放行。【确证】

## 4. 环境变量与身份

### 4.1 共同继承的 31 项基础环境（27 个壳进程实测）

来源：/etc/init.d/rcS 先 source /etc/profile，/etc/profile 再 source /etc/profile.d/bootenv.sh；bootenv.sh 用 expr 从 /proc/cmdline 取 serialno= → SN、slot_suffix= → SLOT，并按 get_pcba_version 导出 ALSA_LIB_ADD_GAIN=1，Orange 板再导出 ALSA_LIB_IS_DMIC=1。【确证】（E-db2467a095be、E-b6c93147a4e7）

| 变量 | 观测值 | 备注 |
|---|---|---|
| PATH | /bin:/sbin:/usr/bin:/usr/sbin | runBluez 里 bt_init.sh、hciattach 走 PATH 解析 |
| HOME / USER / SHELL | / ； root ； /bin/sh | |
| PWD / OLDPWD | / ； /system/lib/modules | OLDPWD 只在 S01 组出现 |
| SHLVL / TERM / COLUMNS / LANG / PS1 / EDITOR | 2 ； vt102 ； 512 ； en_US.utf8 ； 见证据（含转义提示符）； /bin/vi | |
| SN | 空串（观测到 SN=） | 来自 cmdline serialno=（本机为空）；runBtMgr 会覆盖后再传给 bt-manager |
| SLOT | _a | 来自 androidboot.slot_suffix=_a（E-b6c93147a4e7） |
| ALSA_LIB_ADD_GAIN / ALSA_LIB_IS_DMIC | 1 / 1 | bootenv.sh 导出；runSoundPlayer/runSoundRecord 在 Orange 板再 export IS_DMIC=true |
| XDG_RUNTIME_DIR | /var/run | |
| ADBD_SHELL / ADB_TCP_PORT | /bin/sh / 5555 | 调试服务遗留环境 |
| GStreamer/播放器 12 项 | GST_DEBUG_NO_COLOR=1、GST_INSPECT_NO_COLORS=1、GST_V4L2_PREFERRED_FOURCC=NV12:YU12:NV16:YUY2、GST_V4L2SRC_DEFAULT_DEVICE=/dev/video-camera0、GST_V4L2SRC_MAX_RESOLUTION=3840x2160、GST_V4L2SRC_RK_DEVICES=_mainpath:_selfpath:_bypass:_scale、GST_V4L2_USE_LIBV4L2=1、GST_VIDEO_CONVERT_PREFERRED_FORMAT=NV12:NV16:I420:YUY2、GST_VIDEO_CONVERT_USE_RGA=1、GST_VIDEO_FLIP_USE_RGA=1、PLAYBIN2_PREFERRED_AUDIOSINK=pulsesink、AUTOAUDIOSINK_PREFERRED=pulsesink | 完整 31 项见 E-514659aea6ea |

组间差异（逐 pid 集合比较）：pid 137（guardian_run ubusd）31 项；S01 组 159–428 共 32 项 = 31 + LC_ALL=zh_CN.utf8（S01systeminit 在 ubusd 之后 export LC_ALL）；S22/S50 组 746–1106 共 30 项 = 31 − OLDPWD − LC_ALL（rcS 是逐脚本 fork 子进程，cd 的 OLDPWD 不跨进程）。【确证】（E-514659aea6ea）

### 4.2 脚本内 export 与关键局部变量（板型 = RK3562_Orange_V0 实测）

| 脚本 | export | 局部变量/常量 | 子进程实际拿到的关键环境 |
|---|---|---|---|
| runDictPen | LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs:$LD_LIBRARY_PATH:/etc/miniapp/jsapis:/etc/miniapp/messageknife（:4） | APP_PATH、save_core、LOG_FILE | LD_LIBRARY_PATH 追加 3 段；cwd=/oem/YoudaoDictPen/output（:3） |
| runSysconfigMgr | 无 | service_name、sys_config_state、pcba_version、sn、sku、save_core | 继承 32 项；argv 含 SN 与 SKU（实测 SKU=OVERHEAD_Y01_SKU_CHN_PRO） |
| runSoundPlayer | LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs:$LD_LIBRARY_PATH（:16）；ALSA_LIB_IS_DMIC=true（:22，Orange） | save_core | ALSA_LIB_IS_DMIC 由 1 改为 true |
| runSoundRecord | LD_LIBRARY_PATH（:24）；ALSA_LIB_IS_DMIC=true（:30，Orange）；Almond/Olive 分支另设 ALSA_LIB_ADD_GAIN（:17-22，本机不走） | save_core | ALSA_LIB_IS_DMIC=true；logger 记录 ALSA_LIB_ADD_GAIN=1 |
| runCapFrame | 无 | pcba、mode、start_cmd、calibration_param、argv、ori_x/y/w/h、LOG_FILE | mode 为空、start_cmd 为空（Orange 不在 mode 分支内，落 else:51） |
| runWpas | 无 | save_core；try_count=30、try_insmod=3（声明后未使用，:47-48） | 继承 |
| runWifiMgr | 无 | service_name、wpa_state、wifi（sys_config wifi；非 0 归一为 1） | argv=1（实测 /usr/bin/wifi-manager 1） |
| run_uevent_monitor | 无 | runtime_dir=/usr | 继承 |
| run_input_event_monitor | 无 | 无 | 继承 |
| runBluez | 无 | board、bt_open_state / hci0_state | 继承 |
| runBlueAlsa | 无 | 无 | 继承 |
| runBtMgr | export SN（vendor_storage -r VENDOR_SN_ID 或 yd_misc_info_tool，:24-28；本机走 else） | service_name、bt（sys_config bt；非 1 归一为 0）、pcba_version | 传给 bt-manager；未采集 bt-manager environ（敏感值） |
| runOtaMgr | 无 | LOG_FILE=/userdata/applog/ota.log | 继承 |
| runGsorChger | 无 | power_state、screen_state | 一次性；继承 |
| runLcdEsd | 无 | 无 | 一次性；继承 |

【确证】（E-805439e713c2、E-514659aea6ea）

### 4.3 身份、权限与 fd（实测）

| 项 | 观测 | 证据 |
|---|---|---|
| Uid/Gid | 27 个 guardian_run / run* 壳 + 16 个业务子进程全部 Uid=0 Gid=0（4 字段全 0） | E-514659aea6ea、E-f09ccbdc307c |
| CapEff | 000001ffffffffff（full）全部一致 | 同上 |
| exe | guardian_run → /usr/bin/guardian_run；13 个壳 → /usr/bin/busybox（cmdline 为 /bin/sh /usr/bin/runX ...） | 同上 |
| guardian_run 的 fd0/1/2 | /dev/null、/dev/console、/dev/console | E-514659aea6ea |
| 脚本文件 mode | run_uevent_monitor、run_input_event_monitor 为 0700；其余 run* 0755 | E-805439e713c2 |
| 业务子进程 comm | 多为自报 main（SoundPlayer/SoundRecord）；sysconfig-manager、CaptureFrame、wpa_supplicant、wifi-manager、ueventmon、input_subsytem_monitor、ota_mgr、bluealsa、hciattach、bluetoothd、bt-manager 为自身名 | E-f09ccbdc307c |



## 5. 七个核心 run* 逐个解剖（S01systeminit 6 + S22-app-launcher 1）

### 5.1 runDictPen（S01systeminit:578）

| 项 | 内容 |
|---|---|
| 脚本定位 | /usr/bin/runDictPen；1907 B；0755；sha256 d24479f284fc6042c2b67b9957d6deed4bd2e6c4ba7e35fd37fd74e7b13ae554（E-805439e713c2、E-5668f15e276a） |
| 拉起链 | S01systeminit:578 调 /usr/bin/guardian_run /usr/bin/runDictPen → guardian_run 159 → /bin/sh /usr/bin/runDictPen 162 → /usr/bin/miniapp 222（PPID=162，S<）【确证】（E-c6f2321d74a6） |
| 脚本做什么 | cd /oem/YoudaoDictPen/output（:3）；export LD_LIBRARY_PATH=$APP_PATH/libs:$LD_LIBRARY_PATH:/etc/miniapp/jsapis:/etc/miniapp/messageknife（:4）；缺则 mkdir /userdata/applog（:6-8）、/userdisk/corefile（:11-13）、/userdata/DictPenData/CapData（:24-26）；save_core 取自 /userdata/cfg/debug.cfg（:15），为 1 则 ulimit -c 10485760 + kernel.core_uses_pid=1 + kernel.core_pattern=/userdisk/corefile/core-%e-%p-%t（:16-19），否则 ulimit -c 0（:21）；rm -rf /data/applog/DictPen*（:39）；LOG_FILE=/userdata/applog/DictPen_日期_时间.log（:41） |
| exec 了什么 | /usr/bin/switchPartition（:44，输出丢弃）；echo before miniapp > /dev/kmsg（:45）；**/usr/bin/miniapp > $LOG_FILE 2>&1（:46）**。无 exec 内建：miniapp 是壳的子进程（PPID 162）【确证】 |
| 退出后收尾 | :48-68：读 /tmp/app_crash_time；距上次退出 <15 s 则 /tmp/app_crash_count 加 1，否则清 0；若 count>5 且 $SLOT 不等于 _r → /usr/bin/update_engine --misc=clear 然后 reboot。本次采集时这两个文件都不存在（miniapp 自开机未退出）【确证】（E-b6c93147a4e7）；SLOT=_a（环境，§4.1）→ 守卫条件成立【确证】 |
| 环境变量 | 继承 32 项（含 LC_ALL=zh_CN.utf8、SLOT=_a、SN 空串）；自设 LD_LIBRARY_PATH；cwd=/oem/YoudaoDictPen/output |
| 实测 ps | 159 1 root /usr/bin/guardian_run /usr/bin/runDictPen；162 159 root {runDictPen} /bin/sh /usr/bin/runDictPen；222 162 root S< /usr/bin/miniapp；ticks 69/69/77 → 0.69/0.69/0.77 s【确证】（E-c6f2321d74a6、E-8a47459a81a6） |
| 状态机 | 正常：miniapp 常驻；退出：miniapp 退 → 壳记账（必要时 clear+reboot）→ 壳退 → guardian_run 约 1 s 重载再拉壳；无退避；有 15 s / >5 次 + SLOT 守卫【确证】（脚本原文）；真实重拉时序【未知】（未实跑） |
| 依赖 | /usr/bin/switchPartition、/usr/bin/update_engine、/usr/bin/miniapp；/dev/kmsg；/userdata/applog 与 /userdisk/corefile 目录 |
| 证据 | E-805439e713c2、E-c6f2321d74a6、E-514659aea6ea、E-8a47459a81a6、E-db2467a095be、E-b6c93147a4e7 |

### 5.2 runSysconfigMgr（S01systeminit:582）

| 项 | 内容 |
|---|---|
| 脚本定位 | /usr/bin/runSysconfigMgr；1571 B；0755；sha256 ecc5bd4b8a90111be8a07ac1b369d69337abed2522a758a8434cdd6596f029c8 |
| 拉起链 | S01systeminit:582（在 wait_miniapp_finish 之后）→ guardian_run 322 → /bin/sh /usr/bin/runSysconfigMgr 325 → /usr/bin/sysconfig-manager 351，argv 实测为（MEB0... OVERHEAD_Y01_SKU_CHN_PRO）【确证】（E-c6f2321d74a6、E-f09ccbdc307c） |
| 脚本做什么 | service_name=sysconfig-manager(:3)；先 /usr/bin/killall -9 sysconfig-manager(:4)；若 /data/cfg/sys_config.conf 不含 sku= 则 rm -f 该文件(:7-10)；pcba=get_pcba_version(:12)；6 个板型(Cherry_Cvitek_1826_V0/V1_5G、CV1826_Melon_V0、Plum_V0、PineApple_V0、Y08_CV1813_V0) 走 yd_misc_info_tool -r YD_LINUX_SN_ID / YD_LINUX_SKU_ID(:13-16)；Almond_V0 走 vendor_storage(:17-19)；else 走 vendor_storage -r VENDOR_SN_ID / VENODR_RESERVE_ID_14(:20-22)。本机 Orange 落 else，实测 SKU 与 /data/cfg/sys_config.conf 的 sku 读数一致【确证】（E-c6f2321d74a6） |
| 缺陷行 | :23 写成 if [ -z "sku" ]（字面量、缺 $）→ 恒假；:24-26 的 Exam_V0 默认 SKU 分支永不执行【确证】（静态原文）；【推断】（运行期从不生效） |
| exec 了什么 | save_core=1：/usr/bin/sysconfig-manager "$sn" "$sku" > /data/applog/sysconfig-manager.log 2>&1（:35）；否则 > /dev/null（:38，只吞 stdout，stderr 仍走继承的 /dev/console）【确证】（脚本原文 + fd 实测 E-514659aea6ea） |
| 环境变量 | 继承 32 项；无 export；argv 携带 SN 与 SKU（本卡将 SN 脱敏） |
| 实测 ps | 322 1 root guardian_run /usr/bin/runSysconfigMgr；325 322 root /bin/sh /usr/bin/runSysconfigMgr；351 325 root /usr/bin/sysconfig-manager MEB0... OVERHEAD_Y01_SKU_CHN_PRO；ticks 203/203/208 → 2.03/2.03/2.08 s【确证】 |
| 状态机 | 正常：sysconfig-manager 常驻；退出：壳跑完即退 → guardian 约 1 s 重拉 shell → shell 再 killall 同名残留、重读 SN/SKU 并重启 sysconfig-manager【确证】（静态）；实跑【未知】 |
| 证据 | E-805439e713c2、E-c6f2321d74a6、E-f09ccbdc307c、E-514659aea6ea |

### 5.3 runSoundPlayer（S01systeminit:584，带参数 start）

| 项 | 内容 |
|---|---|
| 脚本定位 | /usr/bin/runSoundPlayer；1055 B；0755；sha256 d1bda6d2a6e93598ba8dc61725f7be45c65d2d3edc300b617f0ee8cf58c0e1f1 |
| 拉起链 | S01systeminit:584 传参数 start → guardian_run 323（/usr/bin/guardian_run /usr/bin/runSoundPlayer start）→ /bin/sh /usr/bin/runSoundPlayer start 326 → /oem/YoudaoDictPen/output/SoundPlayer 343（comm 自报 main）【确证】（E-c6f2321d74a6、E-f09ccbdc307c） |
| 脚本做什么 | :3 若 /oem/YoudaoDictPen/output/SoundPlayer 不存在则 exit 0；:5-12 save_core → ulimit（同前，本机 save_core=0 → ulimit -c 0）；start()：export LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs:$LD_LIBRARY_PATH（:16）；killall -9 SoundPlayer（:17）；get_pcba_version 为 RK3562_Orange_V0 时 export ALSA_LIB_IS_DMIC=true（:20-23）；最后跑 SoundPlayer（:24）；stop 分支为 killall -9 SoundPlayer（:28-32）；restart/reload 先 stop 再 start（:34-37）；无参数或未知参数打印 Usage 并 exit 1（:50-53） |
| exec 了什么 | /oem/YoudaoDictPen/output/SoundPlayer > /data/applog/SoundPlayer.log 2>&1（:24）——前台子进程，壳 wait |
| 环境变量 | 继承 32 项；自设 LD_LIBRARY_PATH（前置 /oem/YoudaoDictPen/output/libs）；ALSA_LIB_IS_DMIC 由 1 改写为 true |
| 实测 ps | 323 1 root guardian_run /usr/bin/runSoundPlayer start；326 323 root {runSoundPlayer} /bin/sh /usr/bin/runSoundPlayer start；343 326 root {main} /oem/YoudaoDictPen/output/SoundPlayer；ticks 203/203/207 → 2.03/2.03/2.07 s【确证】 |
| 状态机 | 正常：SoundPlayer 常驻；退出：壳 echo done 后退出 → guardian 约 1 s 重拉（再 killall -9 SoundPlayer 后启动）；无退避/无计数【确证】（静态）；实跑【未知】 |
| 证据 | E-805439e713c2、E-c6f2321d74a6、E-f09ccbdc307c、E-514659aea6ea |

### 5.4 runSoundRecord（S22-app-launcher:4，带参数 start）

| 项 | 内容 |
|---|---|
| 脚本定位 | /usr/bin/runSoundRecord；1344 B；0755；sha256 15ed0d814962886d5658b333454da64913b59ecf2f8c5c2e971f2c652c08a59c |
| 拉起链 | S22-app-launcher:4（先 freq_adj high）→ guardian_run 746 → /bin/sh /usr/bin/runSoundRecord start 748 → /oem/YoudaoDictPen/output/SoundRecord 780（comm 自报 main）【确证】（E-c6f2321d74a6、E-f09ccbdc307c、E-3cfdc0d96a1e） |
| 脚本做什么 | :3 存在性检查；:6-13 save_core → ulimit；start()：Almond_V0 → export ALSA_LIB_ADD_GAIN=3；RK3562_Olive_V0 → export ALSA_LIB_ADD_GAIN=1、ALSA_LIB_IS_DMIC=1（:17-22）；logger -t alsa-lib-input-gain -p user.err 打印 ALSA_LIB_ADD_GAIN 值（:23）；export LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs:$LD_LIBRARY_PATH（:24）；killall -9 SoundRecord（:25）；Orange → export ALSA_LIB_IS_DMIC=true（:28-31）；最后跑 SoundRecord（:32） |
| exec 了什么 | /oem/YoudaoDictPen/output/SoundRecord > /data/applog/SoundRecord.log 2>&1（:32）——前台子进程 |
| 环境变量 | 继承 30 项（S22 组无 OLDPWD/LC_ALL）；自设 LD_LIBRARY_PATH 与 ALSA_LIB_IS_DMIC=true（本机 Orange）；ALSA_LIB_ADD_GAIN 维持 bootenv 的 1 |
| 实测 ps | 746 1 root guardian_run /usr/bin/runSoundRecord start；748 746 root /bin/sh /usr/bin/runSoundRecord start；780 748 root {main} /oem/YoudaoDictPen/output/SoundRecord；ticks 414/414/421 → 4.14/4.14/4.21 s【确证】 |
| 状态机 | 正常：SoundRecord 常驻；退出：壳退 → guardian 约 1 s 重拉；无退避【确证】（静态）；实跑【未知】 |
| 证据 | E-805439e713c2、E-c6f2321d74a6、E-f09ccbdc307c、E-514659aea6ea、E-3cfdc0d96a1e |

### 5.5 runCapFrame（S01systeminit:595，capture_frame_start）

| 项 | 内容 |
|---|---|
| 脚本定位 | /usr/bin/runCapFrame；3205 B；0755；sha256 46691bfe85e3a27c4831e8a880e2158293292b2edf223304c7112d4b6493f2c0 |
| 拉起链 | S01systeminit 的 capture_frame_start()：touch /tmp/.3A_not_init → guardian_run /usr/bin/runCapFrame（:595）→ guardian_run 373 → /bin/sh /usr/bin/runCapFrame 379 → /usr/bin/CaptureFrame 483（cmdline 无参数）【确证】（E-c6f2321d74a6、E-3cfdc0d96a1e） |
| 脚本做什么 | :3-23 建 /userdata/applog、/userdisk/corefile、/userdata/DictPenData/CapData 与 save_core ulimit；:25-52 pcba → mode：Orange 不在任何分支内，落 else:51 → mode 为空、start_cmd 为空；:54-56 计算 log_num 却未使用，随后无条件 find /data/applog -name Capframe* 取最旧一个 xargs rm；:58 LOG_FILE=/userdata/applog/Capframe_日期_时间.log |
| Orange 校准改写 | :61-79：vendor_storage -r VENDOR_SENSOR_CALIBRATION_ID -t string → 正则取 top/left/width/height → 若 height 等于 480，则 new_h=496、new_y=ori_y-8，并 vendor_storage -w VENDOR_SENSOR_CALIBRATION_ID 写回 top=new_y,left=ori_x,width=ori_w,height=new_h。本次实测校准参数为 top=0,left=0,width=496,height=360（Capframe 日志里的 crop 360x496@48,120），height 不是 480 → 未触发写回【确证】（E-b6c93147a4e7）；该 log 行证明 CaptureFrame 读到的就是同一参数【推断】 |
| exec 了什么 | $start_cmd /usr/bin/CaptureFrame $mode > $LOG_FILE 2>&1（:82）——本机 start_cmd 与 mode 皆空，实测 cmdline 只有 /usr/bin/CaptureFrame；退出后 /usr/bin/len_onoff.sh off 与 off IR（:85-86）；把 /userdisk/corefile/Capframe* 轮转到最多 4 个（:88-98）；cp $LOG_FILE /userdisk/corefile/（:100） |
| 环境变量 | 继承 32 项；无 export；局部 pcba/mode/start_cmd/calibration_param/ori_* /LOG_FILE |
| 实测 ps | 373 1 root guardian_run /usr/bin/runCapFrame；379 373 root /bin/sh /usr/bin/runCapFrame；483 379 root /usr/bin/CaptureFrame；ticks 215/215/238 → 2.15/2.15/2.38 s【确证】 |
| 状态机 | 正常：CaptureFrame 常驻采帧；退出：壳关补光/IR、归档日志 → 壳退 → guardian 约 1 s 重拉（再次读校准、可能再次 -w）；无退避【确证】（静态）；实跑恢复【未知】 |
| 证据 | E-805439e713c2、E-c6f2321d74a6、E-f09ccbdc307c、E-b6c93147a4e7、E-3cfdc0d96a1e |

### 5.6 runWpas（S01systeminit:670）

| 项 | 内容 |
|---|---|
| 脚本定位 | /usr/bin/runWpas；2368 B；0755；sha256 8c6f3b807e6af7cb7f33088a4784d70cbce63dd87b2534e83fc28d7bb496d7a2 |
| 拉起链 | S01systeminit:670 → guardian_run 423 → /bin/sh /usr/bin/runWpas 428 → /usr/sbin/wpa_supplicant -Dnl80211 -iwlan0 -c/userdata/cfg/wpa_supplicant.conf 545（PPID 428）【确证】（E-c6f2321d74a6、E-f09ccbdc307c） |
| 脚本做什么 | :3-5 mkdir -p /userdata/cfg；:7 每次启动用一行 wpa_supplicant start ... 覆盖 /data/applog/wpa.log；:8-24 校验 /userdata/cfg/wpa_supplicant.conf 是否恰各行含一次 ctrl_interface=/var/run/wpa_supplicant 与 update_config=1，失败则试 .bak → 再失败 cp /etc/wpa_supplicant.conf 覆盖；:25-26 cp 到 .bak 并 sync；:29 killall -9 wpa_supplicant；:32-35 删旧 /var/run/wpa_supplicant/wlan0；:37-44 save_core → ulimit；:46 echo runwpa--------------- > /dev/kmsg；:47-48 try_count=30、try_insmod=3（死变量）；:49-57 while : 死等 ifconfig -a 出现 wlan0（sleep 0.1）；:59-63 若存在 /data/cfg/bes2600_dpd_flag → 删 flag、删 golden、把 /userdata/cfg/bes2600_dpd.bin 复制为 /data/cfg/bes2600_dpd_golden.bin |
| exec 了什么 | :66 /usr/sbin/wpa_supplicant -Dnl80211 -iwlan0 -c/userdata/cfg/wpa_supplicant.conf（前台子进程，无重定向：stdout/stderr 继承壳的 /dev/console）【确证】 |
| 环境变量 | 继承 32 项；无 export；局部 save_core、try_count、try_insmod、wlan0_state |
| 实测 ps | 423 1 root guardian_run /usr/bin/runWpas；428 423 root /bin/sh /usr/bin/runWpas；545 428 root /usr/sbin/wpa_supplicant -Dnl80211 -iwlan0 -c/userdata/cfg/wpa_supplicant.conf；ticks 225/225/252 → 2.25/2.25/2.52 s；/data/applog/wpa.log 头三行实测为 wpa_supplicant start ... / check wpas.conf content format / check wpa_supplicant.conf successfully!（走了校验通过分支）【确证】（E-b6c93147a4e7） |
| 状态机 | 正常：wpa_supplicant 常驻；退出：壳退 → guardian 约 1 s 重拉（脚本再次 killall 同名、校验配置、等 wlan0、重启）；若 wlan0 永不出现 → 脚本死循环；wpa_supplicant 单独重启后 wifi-manager 是否重连【未知】 |
| 证据 | E-805439e713c2、E-c6f2321d74a6、E-f09ccbdc307c、E-b6c93147a4e7 |

### 5.7 runWifiMgr（S01systeminit:671）

| 项 | 内容 |
|---|---|
| 脚本定位 | /usr/bin/runWifiMgr；747 B；0755；sha256 a626e6eb89f1e90092ea6dfe30e8e23595454bc45824bb9402943a073f5d2f92 |
| 拉起链 | S01systeminit:671 → guardian_run 424 → /bin/sh /usr/bin/runWifiMgr 427 → /usr/bin/wifi-manager 1 618（PPID 427）【确证】（E-c6f2321d74a6、E-f09ccbdc307c） |
| 脚本做什么 | service_name=wifi-manager(:3)；killall -9 wifi-manager(:4)；:6-14 while : 死等 ps 里出现 wpa_supplicant（grep -v grep，sleep 0.1）；:15 再 sleep 0.1；:18 wifi=$(sys_config wifi)，:19-21 非 0 一律归一为 1（注释 :17 写成 bt state 属复制残留）；:23-32 save_core → ulimit；真分支 /usr/bin/wifi-manager $wifi > /data/applog/wifimgr.log 2>&1，假分支 > /dev/null 2>&1 |
| exec 了什么 | /usr/bin/wifi-manager $wifi（本机 wifi=1 → 实测 argv 为 1）【确证】 |
| 环境变量 | 继承 32 项；无 export；局部 service_name、wpa_state、wifi |
| 实测 ps | 424 1 root guardian_run /usr/bin/runWifiMgr；427 424 root /bin/sh /usr/bin/runWifiMgr；618 427 root /usr/bin/wifi-manager 1；ticks 225/225/273 → 2.25/2.25/2.73 s（晚于 wpa_supplicant 2.52 s）【确证】 |
| 状态机 | 正常：wifi-manager 常驻；退出：壳退 → guardian 约 1 s 重拉（重读 sys_config wifi）；若 wpa_supplicant 永不出现 → 死等【确证】（静态）；实跑【未知】 |
| 证据 | E-805439e713c2、E-c6f2321d74a6、E-f09ccbdc307c |

## 6. S50launcher 的 6 个 run* 入口

S50launcher 的 guardian_run_service()（:6-13）：[ -f 脚本 ] 成立才 guardian_run 脚本 &，sleep 0.01；6 项顺序即 :19-26（runWpas、runWifiMgr 两行被注释）。【确证】（E-3cfdc0d96a1e、E-f72bed53d21c）

### 6.1 run_uevent_monitor（S50launcher:19）

| 项 | 内容 |
|---|---|
| 定位 | /usr/bin/run_uevent_monitor；241 B；**0700**；sha256 0b358b1022f7799617c208fcde3fcee7472e7c0d462dd297d9560bff04bf0d74 |
| 脚本 | runtime_dir=/usr（:2）；killall -9 ueventmon（:4）；存在则 rm -f /data/applog/ueventmon.log（:6-8）；用 runtime_dir 拼出 /usr/bin/ueventmon >> /data/applog/ueventmon.log 2>&1（:10，追加写）【确证】 |
| exec 目标 | /usr/bin/ueventmon（实测 1057，PPID 1041=壳） |
| 实测 ps | 1036 guardian_run /usr/bin/run_uevent_monitor → 1041 /bin/sh run_uevent_monitor → 1057 /usr/bin/ueventmon；ticks 470/470/473 → 4.70/4.70/4.73 s【确证】（E-c6f2321d74a6） |
| 状态机 | 受 guardian；ueventmon 退出 → 壳退 → 约 1 s 重拉；每次重拉先 killall 同名、删旧日志；无退避【确证】（静态）；实跑【未知】 |
| 证据 | E-805439e713c2、E-c6f2321d74a6、E-f09ccbdc307c、E-3cfdc0d96a1e |

### 6.2 run_input_event_monitor（S50launcher:20）

| 项 | 内容 |
|---|---|
| 定位 | /usr/bin/run_input_event_monitor；302 B；**0700**；sha256 d74fce2ff3ed0482710229615f25bb9d8c4629672116fb14839aa9ec8f2d7188 |
| 脚本 | killall -9 input_subsytem_monitor（:4）；存在则 rm -f /data/applog/input_subsytem_monitor.log（:6-8）；/usr/bin/input_subsytem_monitor >> /data/applog/input_subsytem_monitor.log 2>&1（:10）【确证】 |
| exec 目标 | /usr/bin/input_subsytem_monitor（实测 1070，PPID 1052） |
| 实测 ps | 1050 guardian_run /usr/bin/run_input_event_monitor → 1052 /bin/sh → 1070 /usr/bin/input_subsytem_monitor；ticks 471/471/474 → 4.71/4.71/4.74 s【确证】 |
| 状态机 | 同 6.1（受 guardian，shell 退出后约 1 s 重拉；先 killall 同名、删旧日志）【确证】（静态） |
| 证据 | E-805439e713c2、E-c6f2321d74a6、E-f09ccbdc307c |

### 6.3 runBluez（S50launcher:22）

| 项 | 内容 |
|---|---|
| 定位 | /usr/bin/runBluez；2685 B；0755；sha256 58eac84ad29075fe1592a950792106d92381f58799212025fd37ce6ddcc523b2 |
| 脚本 | 定义 5 个 hciattach 函数：run_rtl_hciattach(:3-15)、run_bes_hciattach(:17-30)、run_skw_hciattach(:32-45)、run_skw_hciattach_y05(:47-60)、run_hciattach(:62-98 按 board 选分支，本机 RK3562_Orange_V0 → run_bes_hciattach(:71-73))；:101 killall -9 bluetoothd；:103-110 save_core → ulimit；:112 run_hciattach；:114 前台 /usr/libexec/bluetooth/bluetoothd -C -n -d -E > /dev/null 2>&1 |
| 本机走的 run_bes_hciattach | :19-27 while : 死等 cat /dev/bes2600 输出含 bt_opened（sleep 0.1）；:28 sleep 0.1；:29 调 bt_init.sh start（PATH 解析，非绝对路径）；bt_init.sh 再拉起 hciattach（实测 1591：hciattach -s 1500000 /dev/ttyS1 bes 1500000 flow nosleep，PPID=1）【确证】（E-c6f2321d74a6）；【推断】（PPID=1 因 bt_init.sh 内 daemonize） |
| 实测 ps | 1059 guardian_run /usr/bin/runBluez → 1061 /bin/sh /usr/bin/runBluez → 1623 /usr/libexec/bluetooth/bluetoothd -C -n -d -E（PPID 1061）；另有 1591 hciattach（PPID 1）；ticks 473/473/681/705 → 4.73/4.73/6.81/7.05 s；bt_init.sh 调用的 hciattach 由 681 ticks 出现【确证】（E-8a47459a81a6、E-f09ccbdc307c） |
| 状态机 | 正常：bluetoothd 常驻；bluetoothd 退出 → 壳退 → guardian 约 1 s 重拉 runBluez（先 killall bluetoothd，再等 bt_opened、再 bt_init.sh start、再 bluetoothd）；bt_opened 永不出现 → 死等；hciattach 不在 guardian 直管链上，其单独退出后的恢复路径【未知】 |
| 证据 | E-805439e713c2、E-c6f2321d74a6、E-f09ccbdc307c、E-8a47459a81a6 |

### 6.4 runBlueAlsa（S50launcher:23）

| 项 | 内容 |
|---|---|
| 定位 | /usr/bin/runBlueAlsa；1865 B；0755；sha256 dc7aed72eafe8afa326d53c091691dd8d361715474908c362e10afb9005b5704 |
| 脚本 | :4 killall -9 bluealsa；:6-13 save_core → ulimit；:15-35 按 get_pcba_version 走 9 个分支：本机 RK3562_Orange_V0(:23-24) → /usr/bin/bluealsa --profile=a2dp-source --profile=hfp-ag --a2dp-volume --sbc-quality=0 > /dev/null 2>&1；else 分支(:33-34) → 仅 --profile=a2dp-source --sbc-quality=0 |
| 实测 ps | 1072 guardian_run /usr/bin/runBlueAlsa → 1075 /bin/sh → 1147 /usr/bin/bluealsa --profile=a2dp-source --profile=hfp-ag --a2dp-volume --sbc-quality=0（PPID 1075）；ticks 475/475/487 → 4.75/4.75/4.87 s；bluealsa 4.87 s 起、bluetoothd 7.05 s 才起（两者采集时都存活）【确证】 |
| 状态机 | 受 guardian；退出 → 约 1 s 重拉（先 killall 同名）；无退避【确证】（静态）；bluealsa 在 bluetoothd 未就绪期间如何等待/重试【未知】 |
| 证据 | E-805439e713c2、E-c6f2321d74a6、E-f09ccbdc307c、E-8a47459a81a6 |

### 6.5 runBtMgr（S50launcher:25）

| 项 | 内容 |
|---|---|
| 定位 | /usr/bin/runBtMgr；1020 B；0755；sha256 9774fce722abf169884dba36c8bee15af8680c94ff4d9e74b0ace9198926c44b |
| 脚本 | :4 killall -9 bt-manager；:7-10 bt=$(sys_config bt)，非 1 归一为 0；:12-21 while : 死等 ps 出现 bluetoothd（sleep 0.1），再 sleep 0.1；:23-28 PineApple_V0/Y08_CV1813_V0 走 yd_misc_info_tool，其余（含本机）走 vendor_storage -r VENDOR_SN_ID，export SN=…；:30-39 save_core → ulimit → /usr/bin/bt-manager $bt（+ > 日志或 /dev/null 2>&1） |
| 实测 ps | 1085 guardian_run /usr/bin/runBtMgr → 1088 /bin/sh → 1641 /usr/bin/bt-manager 0（PPID 1088）；ticks 477/477/721 → 4.77/4.77/7.21 s，晚于 bluetoothd 7.05 s——与脚本等 bluetoothd 后再起一致【确证】（E-8a47459a81a6） |
| 环境 | 继承 30 项（S50 组）；脚本 export SN（实测 bt-manager 进程的 environ 未采集：含 SN 敏感值）【未知】 |
| 状态机 | 受 guardian；退出 → 约 1 s 重拉（重读 sys_config bt、等 bluetoothd）；bluetoothd 永不出现 → 死等【确证】（静态） |
| 证据 | E-805439e713c2、E-c6f2321d74a6、E-f09ccbdc307c、E-8a47459a81a6 |

### 6.6 runOtaMgr（S50launcher:26）

| 项 | 内容 |
|---|---|
| 定位 | /usr/bin/runOtaMgr；442 B；0755；sha256 dde47fd3738fd698f39e833f03f123465da8b3cb3696ab43c181f161370c5d14 |
| 脚本 | :2 LOG_FILE=/userdata/applog/ota.log；:3 killall -9 ota_mgr；:5-12 save_core → ulimit；:14-16 若 /etc/client.crt 存在则 cp 到 /tmp（证书文件名按要求不录）；:17 /usr/bin/ota_mgr >> $LOG_FILE 2>&1（追加） |
| 实测 ps | 1100 guardian_run /usr/bin/runOtaMgr → 1106 /bin/sh → 1144 /usr/bin/ota_mgr（PPID 1106）；ticks 479/479/486 → 4.79/4.79/4.86 s【确证】 |
| 备注 | S50launcher:18 start 之前 rm -rf /data/applog/ota.log，脚本自身不清日志；副本落到 /tmp 属敏感面（见 §10） |
| 状态机 | 受 guardian；退出 → 约 1 s 重拉（先 killall 同名）【确证】（静态） |
| 证据 | E-805439e713c2、E-c6f2321d74a6、E-f09ccbdc307c、E-3cfdc0d96a1e |

## 7. 事件驱动的 2 个 run*

### 7.1 runGsorChger（gsensor 钩子）

| 项 | 内容 |
|---|---|
| 定位 | /usr/bin/runGsorChger；500 B；0755；sha256 6747cf2557e16730da6abec8b2c3dbb340afef6f0c5c907ceac1c58c786a7b61 |
| 被谁调用 | (a) /etc/input-event-daemon_Orange.conf:31 gsensor = /usr/bin/runGsorChger（其余板型 conf 亦有，如 Y02/Y03/Y05/Y07/Y02-1/Almond/Olive/Melon_pro 等）；(b) /etc/init.d/S99input-event-daemon:93 在启动流程内直接调用一次（同一行 :92-97 只对 Almond/Melon/Orange/Y02/Y02-1/Y03/Y07 等板型执行）【确证】（E-f72bed53d21c、E-3cfdc0d96a1e） |
| 脚本 | :5 power_state=$(cat /sys/class/power_supply/ac/online)；:7 若 /tmp/.screen_state 存在 → screen_state=$(cut -d= -f2)；:10-13 screen_state 为 0 且 power_state 为 1 → echo 6 > /sys/kernel/rk817_cur/charge_cur；:14-17 screen_state 为 1 且 power_state 为 1 → echo 1；:19-21 文件不存在 → echo screen_on=1 > /tmp/.screen_state（只创建，不写 charge_cur）【确证】 |
| 实测佐证 | 采集时 /tmp/.screen_state 内容 screen_on=0（12 B）、/sys/class/power_supply/ac/online=1、/sys/kernel/rk817_cur/charge_cur=6 —— 与脚本 :10-13 的 0/1→6 分支结果一致【确证】（E-b6c93147a4e7）；由此推断该文件曾被某次触发写入 screen_on=0【推断】 |
| 常驻性 | 实测 ps 无 runGsorChger（一次性脚本）【确证】（E-c6f2321d74a6） |
| 状态机 | 无状态（每次调用读两处状态、写一处 sysfs）；失败（ac 不在线）→ 不写；无 guardian、无重试 |
| 证据 | E-805439e713c2、E-f72bed53d21c、E-3cfdc0d96a1e、E-b6c93147a4e7 |

### 7.2 runLcdEsd（lcdesd 钩子）

| 项 | 内容 |
|---|---|
| 定位 | /usr/bin/runLcdEsd；46 B；0755；sha256 dc7fc869a4920f334c4c6362d6365ae0f7ae186405a0d90900deadbc99dc7b43 |
| 脚本全文（4 行） | #!/bin/sh ； hal-screen off ； sleep 1 ； hal-screen on |
| 被谁调用 | 仅见 /etc/input-event-daemon 系列 conf 的 lcdesd = /usr/bin/runLcdEsd（Orange conf :34；另见 Y02/Y02-1/Y03/Y05/Y07 等 conf）；无 init.d 直接调用【确证】（E-f72bed53d21c） |
| 常驻性 | 实测 ps 无 runLcdEsd【确证】（E-c6f2321d74a6） |
| 语义 | 屏 ESD 事件时执行一次 关屏 → 1 s → 开屏 的复位序列；hal-screen 本体不在本桶（L0-03/L5 边界）【推断】 |
| 证据 | E-805439e713c2、E-f72bed53d21c、E-c6f2321d74a6 |

## 8. 其余 run* 文件（未常驻 / 快照中无调用点）

| 文件 | 字节 | mode | 摘要 | 调用点 |
|---|---:|---|---|---|
| usr/bin/runDbus | 1691 | 0755 | 标准 D-Bus init 包装：start() 调 dbus-uuidgen --ensure + dbus-daemon --system；stop 用 killall dbus-daemon 并删 /var/run/messagebus.pid | S01systeminit:669 调 /usr/bin/runDbus start（进程 dbus-daemon 归 L2-04）【确证】 |
| usr/bin/runUbusd | 57 | 0755 | killall -9 ubusd；ubusd | 未见调用点（实际 ubusd 由 S01systeminit:641 直接 guardian_run）【确证】 |
| usr/bin/runResourceManager | 932 | 0755 | start/stop/restart：killall -9 ResourceManager 后跑 /oem/YoudaoDictPen/output/ResourceManager > /data/applog/ResourceManager.log 2>&1 | 未见调用点【确证】（E-f72bed53d21c、E-805439e713c2） |
| usr/bin/runRkbtServer | 791 | 0755 | 按板型选 APP_PATH（Apollo 系 → /oem/YoudaoApollo/output，否则 /oem/YoudaoDictPen/output），LD_LIBRARY_PATH、save_core 后用 /data/cfg/debug.cfg（注意与其它脚本的 /userdata/cfg/debug.cfg 不同），跑 rkbtsource_server | 未见调用点【确证】 |
| usr/bin/runCapTools | 922 | 0755 | 拉起 ImgViewer -platform linuxfb（&）、cap_raw_pic.sh（&）、export_udisk；并按板型写 /sys/kernel/debug/touch{screen,3427}/suspend 与 send_event | 未见调用点【确证】 |
| usr/bin/run_screen_test.sh | 262 | 0755 | export LD_LIBRARY_PATH、QT_QPA_FB_DRM=1；killall -9 guardian_run；killall -9 YoudaoDictPen | 未见调用点（测试用）【确证】 |

【确证】（E-805439e713c2、E-f72bed53d21c；grep 范围为 etc、usr/bin、usr/sbin，未含 oem 下二进制内字符串）

## 9. 状态机与恢复语义总表

| 入口 | 业务进程（实测） | 退出时壳的收尾 | 重拉者 / 触发 | 依赖死等（无超时） |
|---|---|---|---|---|
| runDictPen | /usr/bin/miniapp | crash 记账：<15 s 间隔累计 >5 次且 SLOT!=_r → update_engine --misc=clear + reboot | guardian_run 约 1 s 重载（L2-02/L2-04 反汇编结论） | 无 |
| runSysconfigMgr | /usr/bin/sysconfig-manager | 无 | 同上 | 无 |
| runSoundPlayer start | /oem/.../SoundPlayer | echo done | 同上 | 无 |
| runSoundRecord start | /oem/.../SoundRecord | echo done | 同上 | 无 |
| runCapFrame | /usr/bin/CaptureFrame | len_onoff.sh off / off IR；轮转 corefile 至 4 个；cp 日志 | 同上 | 无 |
| runWpas | /usr/sbin/wpa_supplicant | 无 | 同上 | wlan0 出现（ifconfig -a） |
| runWifiMgr | /usr/bin/wifi-manager 1 | 无 | 同上 | wpa_supplicant 进程出现（ps） |
| run_uevent_monitor | /usr/bin/ueventmon | 无（推回 guardian） | 同上 | 无 |
| run_input_event_monitor | /usr/bin/input_subsytem_monitor | 无 | 同上 | 无 |
| runBluez | bluetoothd（+ hciattach 由 bt_init.sh 起，PPID 1） | 无（推回 guardian） | 同上 | /dev/bes2600 输出 bt_opened（或 hci0 出现） |
| runBlueAlsa | /usr/bin/bluealsa | 无 | 同上 | 无 |
| runBtMgr | /usr/bin/bt-manager 0 | 无 | 同上 | bluetoothd 进程出现（ps） |
| runOtaMgr | /usr/bin/ota_mgr | 无 | 同上 | 无 |
| runGsorChger | 无（一次性） | — | input-event-daemon 事件钩子 + S99input-event-daemon:93 一次 | 无 |
| runLcdEsd | 无（一次性） | — | input-event-daemon 事件钩子 | 无 |

- 重拉机制（约 1 s 重载 + fork）的证据不在本桶重复采集，引用 L2-04 的 guardian_run 反汇编（见 evidence/L2-04/manifest.json 的 08_guardian_disasm.txt）；本桶只确证「壳 wait 业务进程」的父子链与脚本逻辑。【确证】（E-c6f2321d74a6、E-f09ccbdc307c、E-805439e713c2）
- 所有 13 条受管链的 guardian_run 实测 PPID=1、Uid=0、cap full、fd0=/dev/null、fd1/2=/dev/console（与 L2-04 一致）。【确证】（E-514659aea6ea）

## 10. 权限、安全边界与静态缺陷

### 10.1 脚本的写操作面（全部 root 执行）

| 脚本 | 写 / 改 / 删 | 行号 |
|---|---|---|
| runDictPen | rm -rf /data/applog/DictPen*；写 /proc/sys/kernel/core_uses_pid、core_pattern（仅 save_core=1）；写 /dev/kmsg；写 /tmp/app_crash_time、/tmp/app_crash_count；update_engine --misc=clear + reboot（条件） | 17-19、39、45、48-68 |
| runSysconfigMgr | rm -f /data/cfg/sys_config.conf（不含 sku= 时）；写 core_*（若 save_core=1） | 9、33-34 |
| runSoundPlayer / runSoundRecord | 写 core_*（若 save_core=1）；日志 > /data/applog/SoundPlayer.log、SoundRecord.log | 8-10 / 8-10 |
| runCapFrame | rm 最旧 /data/applog/Capframe*；写 core_*；**vendor_storage -w VENDOR_SENSOR_CALIBRATION_ID（Orange 且 height==480）**；rm /userdisk/corefile/Capframe* 至 4 个；cp 日志入 /userdisk/corefile | 16、56、77、96、100 |
| runWpas | 覆盖 /data/applog/wpa.log；cp /etc/wpa_supplicant.conf 或 .bak 到 /userdata/cfg；cp 到 .bak；rm /var/run/wpa_supplicant/wlan0；删 /data/cfg/bes2600_dpd_flag、bes2600_dpd_golden.bin 并复制新 golden | 7、15、18、22、25、33、60-62 |
| runWifiMgr | 写 core_*（若 save_core=1） | 25-27 |
| runBtMgr / runBlueAlsa / runBluez | 写 core_*（若 save_core=1） | 32-34 / 8-10 / 105-107 |
| run_uevent_monitor / run_input_event_monitor | rm -f /data/applog/ueventmon.log、/data/applog/input_subsytem_monitor.log | 7 / 7 |
| runOtaMgr | cp /etc/client.crt /tmp（若存在） | 14-16 |
| runGsorChger | 写 /sys/kernel/rk817_cur/charge_cur（6 或 1）；若无 /tmp/.screen_state 则创建并写 screen_on=1 | 12、16、20 |
| runLcdEsd | 调 hal-screen off / on | 2-4 |

【确证】（E-805439e713c2）

### 10.2 静态缺陷 / 风险清单

| # | 位置 | 观察 | 影响（推断） |
|---|---|---|---|
| D1 | runSysconfigMgr:23 | if [ -z "sku" ] 少了 $，恒为假 | Exam_V0 的默认 SKU（OVERHEAD_D2_SKU_CLA_ADV）分支永不执行 |
| D2 | runCapFrame:54-56 | log_num 计算后未用；随后无条件 find … | xargs rm 删除最旧一个 Capframe 日志（无匹配时 rm 无参数报错，无害） |
| D3 | runCapFrame:61-79 | Orange 板启动时可能 vendor_storage -w 改写相机校准参数（条件是 height 恰为 480） | 每次崩溃重启都可能重复评估；本机实测 360x496 未触发 |
| D4 | runWpas:47-48 | try_count=30、try_insmod=3 未使用；:50-57 while : 无超时 | wlan0 不出现则壳永不退出，guardian 也看不到退出事件 |
| D5 | runWifiMgr:17 | 注释写 check system config bt state，实际读 sys_config wifi | 可读性缺陷，无功能影响 |
| D6 | runBtMgr:12-21、runBluez:19-27 | 以 ps 文本匹配 / 读 /dev/bes2600 的无界轮询 | 依赖不上线则死等（无退避/无超时） |
| D7 | runBluez:5、29、114 与 runWpas:66 等 | bt_init.sh、hciattach 依赖 PATH；其余目标多为绝对路径 | PATH 被改写时解析目标可变（当前 PATH 固定） |
| D8 | runOtaMgr:14-16 | 把 /etc/client.crt 复制到 /tmp（world-writable 目录） | 凭据/证书副本暴露面（文件名不录）；是否被 ota_mgr 使用【未知】 |
| D9 | S22-app-launcher:7 | stop 分支 killall guardian_run（不带 -9） | 会波及全部 guardian_run（含 ubusd 监管壳），非仅本脚本所管条目；S50launcher:45 的 kill_services guardian_run 更用 -9 |
| D10 | runWpas:32-35 | 删除 /var/run/wpa_supplicant/wlan0 后不重建目录 | 目录权限问题未验证【未知】 |

## 11. 关键主张回原（供 G6 抽样）

| # | 主张 | 回原证据 | 复核方式 |
|---|---|---|---|
| K1 | 13 个 run* 壳由 guardian_run 托管（7 核心 + 6 S50），14 个 guardian_run 中第 14 个是 ubusd | E-c6f2321d74a6 | 数 /usr/bin/guardian_run 行 = 14；其中 /usr/bin/run* = 13 |
| K2 | runDictPen 的崩溃守卫：15 s 窗口内 >5 次且 SLOT!=_r → update_engine --misc=clear + reboot；SLOT 实测 =_a，来自 androidboot.slot_suffix=_a | E-805439e713c2（runDictPen 第 48-68 行）、E-514659aea6ea（environ SLOT=_a）、E-b6c93147a4e7（slot_suffix 行） | 读三处文本逐字比对 |
| K3 | runCapFrame 在 Orange 板读 VENDOR_SENSOR_CALIBRATION_ID，height==480 才 vendor_storage -w 改写成 496；本机实测校准参数为 360x496（height=360），未触发 | E-805439e713c2（runCapFrame 第 61-79 行）、E-b6c93147a4e7（Capframe 日志行） | 读脚本 + 读实测日志参数 |

## 12. numbers.json 提案（Proposal）

本卡未改动 numbers.json / coverage.json / glossary.md / conflicts.md / SPEC.md。下列计数为新键，建议整合编辑合入：

Proposal: numbers.l2_03_run_star_files = 21（口径：inventory.json 中 usr/bin/run* 普通文件计数，不含 runcon/run-parts 两个 symlink；与快照 sha256 21/21 一致，E-5668f15e276a）
Proposal: numbers.l2_03_run_star_core = 7（口径：S01systeminit 直启 6 + S22-app-launcher 直启 1；E-f72bed53d21c）
Proposal: numbers.l2_03_run_star_guarded = 13（口径：本次实测 ps 中被 /usr/bin/guardian_run 直接托管的 /usr/bin/run* 壳数 = 7 核心 + 6 S50；E-c6f2321d74a6）
Proposal: numbers.l2_03_run_star_s50 = 6（口径：S50launcher:19-26 的 guardian_run_service 项数，runWpas/runWifiMgr 两行被注释；E-3cfdc0d96a1e）
Proposal: numbers.l2_03_run_star_event = 2（口径：runGsorChger、runLcdEsd 仅在 input-event-daemon conf 与 S99input-event-daemon:93 出现，非常驻；E-f72bed53d21c）
Proposal: numbers.l2_03_guardian_instances_retest = 14（口径：本次采集 14 个 guardian_run，与既有 l2_04_guardian_run_instances=14 一致，无冲突；E-c6f2321d74a6）

## 13. 未知与后续

1. 恢复分支：建议下一实验窗口（允许写）对单一服务 kill 业务进程，记录 guardian_run 重拉间隔与 PID 迁移；本卡因此 depth 收口为 II（静态解剖 + 部分运行证据），不达 III。
2. 事件钩子：runGsorChger / runLcdEsd 的触发事件与频率需抓 input-event-daemon 事件流；hal-screen 实现不在本桶。
3. vendor_storage 校准改写（D3）与 /tmp 证书副本（D8）属安全敏感面，建议在 L2 安全桶 / L8 复核。
4. runResourceManager、runRkbtServer、runCapTools、runUbusd、run_screen_test.sh 的历史用途（可能用于其它板型）需在 oem 二进制字符串中再查。
5. hciattach 的恢复路径、bt-manager 的 SN 环境传递、wifi-manager 对 wpa_supplicant 重启的重连行为均未实测。

## 附录 A：七个核心 run* 脚本原文（快照 rootfs_x，逐字节还原；sha256 见 E-5668f15e276a）

### A.1 /usr/bin/runDictPen

~~~sh
#!/bin/sh
APP_PATH=/oem/YoudaoDictPen/output
cd $APP_PATH
export LD_LIBRARY_PATH=$APP_PATH/libs:$LD_LIBRARY_PATH:/etc/miniapp/jsapis:/etc/miniapp/messageknife

if [ ! -d /userdata/applog ] ;then
	mkdir /userdata/applog
fi

#enable core dump
if [ ! -d /userdisk/corefile ] ;then
	mkdir /userdisk/corefile
fi

save_core=`cat /userdata/cfg/debug.cfg | grep "save_core=" | awk -F= '{print $2}'`
if [ "1" == "$save_core" ] ;then
    ulimit -c 10485760
    echo 1 > /proc/sys/kernel/core_uses_pid
    echo "/userdisk/corefile/core-%e-%p-%t" > /proc/sys/kernel/core_pattern
else
    ulimit -c 0
fi

if [ ! -d /userdata/DictPenData/CapData ] ;then
	mkdir -p /userdata/DictPenData/CapData
fi


#log_num=`find /userdata/applog/ -name "DictPen*" | wc -l`
#log_num=`expr $log_num - 10`
#
#log_file=`find /userdata/applog/ -name "DictPen*"`
#if [ "${log_file}" ];then
#	echo ${log_file} | xargs ls -tr | head -1 | xargs rm
#fi

#find /data/applog/ -name "DictPen*" | xargs ls -tr | head -1 | xargs rm

rm -rf /data/applog/DictPen*

LOG_FILE=/userdata/applog/DictPen_`date +%Y%m%d_%H%M%S`.log

#export ENABLE_BOOT_TIME_TRACK=1
/usr/bin/switchPartition > /dev/null 2>&1
echo "before miniapp" >/dev/kmsg
/usr/bin/miniapp > $LOG_FILE 2>&1

now_time=`date +%s`
if [ ! -f /tmp/app_crash_time ] || [ "" == "`cat /tmp/app_crash_time`" ] ;then
        echo $now_time > /tmp/app_crash_time
fi
if [ ! -f /tmp/app_crash_count ] || [ "" == "`cat /tmp/app_crash_count`" ] ;then
        echo 0 > /tmp/app_crash_count
fi
last_crash_time=`cat /tmp/app_crash_time`

if [ `expr $now_time - $last_crash_time` -lt 15 ]; then
        app_crash_cnt=`cat /tmp/app_crash_count`
        echo `expr $app_crash_cnt + 1` > /tmp/app_crash_count
else
	echo 0 > /tmp/app_crash_count
fi
echo $now_time > /tmp/app_crash_time

if [ `cat /tmp/app_crash_count` -gt 5 -a "$SLOT" != "_r" ] ; then
        /usr/bin/update_engine --misc=clear
        reboot
fi

~~~

### A.2 /usr/bin/runSysconfigMgr

~~~sh
#!/bin/sh

service_name="sysconfig-manager"
/usr/bin/killall -9 ${service_name}

# check sys_config.conf
sys_config_state=`cat /data/cfg/sys_config.conf | grep sku=`
if [ -z "${sys_config_state}" ]; then
	rm -f /data/cfg/sys_config.conf
fi

pcba_version=`/usr/bin/get_pcba_version`
if [ "${pcba_version}" == "Cherry_Cvitek_1826_V0" ] || [ "${pcba_version}" == "Cherry_Cvitek_1826_V1_5G" ] || [ "${pcba_version}" == "CV1826_Melon_V0" ] || [ "${pcba_version}" == "Plum_V0" ] || \
    [ "${pcba_version}" == "PineApple_V0" ] || [ "${pcba_version}" == "Y08_CV1813_V0" ];then
	sn=`yd_misc_info_tool -r YD_LINUX_SN_ID -t string | awk '{print $2}'`
	sku=`yd_misc_info_tool -r YD_LINUX_SKU_ID -t string | awk '{print $2}'`
elif [ "${pcba_version}" == "Almond_V0" ];then
	sn=`vendor_storage -r VENDOR_SN_ID -t string | awk '{print $2}'`
	sku=`vendor_storage -r VENODR_RESERVE_ID_14 -t string | awk '{print $2}'`
else
	sn=`vendor_storage -r VENDOR_SN_ID -t string | awk '{print $2}'`
	sku=`vendor_storage -r VENODR_RESERVE_ID_14 -t string | awk '{print $2}'`
	if [ -z "sku" ];then
		if [ "${pcba_version}" == "Exam_V0" ];then
			sku="OVERHEAD_D2_SKU_CLA_ADV"
		fi
	fi
fi

save_core=`cat /userdata/cfg/debug.cfg | grep "save_core=" | awk -F= '{print $2}'`
if [ "1" == "$save_core" ] ;then
	ulimit -c 10485760
	echo 1 > /proc/sys/kernel/core_uses_pid
	echo "/userdisk/corefile/core-%e-%p-%t" > /proc/sys/kernel/core_pattern
	/usr/bin/sysconfig-manager  "$sn" "$sku" > /data/applog/sysconfig-manager.log 2>&1
else
	ulimit -c 0
	/usr/bin/sysconfig-manager  "$sn" "$sku" > /dev/null
fi

~~~

### A.3 /usr/bin/runSoundPlayer

~~~sh
#! /bin/sh

[ -f /oem/YoudaoDictPen/output/SoundPlayer ] || exit 0

save_core=`cat /userdata/cfg/debug.cfg | grep "save_core=" | awk -F= '{print $2}'`
if [ "1" == "$save_core" ] ;then
	ulimit -c 10485760
	echo 1 > /proc/sys/kernel/core_uses_pid
	echo "/userdisk/corefile/core-%e-%p-%t" > /proc/sys/kernel/core_pattern
else
	ulimit -c 0
fi

start() {
	# kill bluealsa
    export LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs:${LD_LIBRARY_PATH}
	/usr/bin/killall -9 SoundPlayer

	printf "Starting SoundPlayer: "
	if [ "x`get_pcba_version`" = "xRK3562_Orange_V0" ]; then
		# orange platform we only use pdm mic link to soc directly
		export ALSA_LIB_IS_DMIC=true
	fi
	/oem/YoudaoDictPen/output/SoundPlayer > /data/applog/SoundPlayer.log 2>&1
	echo "done"
}

stop() {
	printf "Stopping SoundPlayer: "
	/usr/bin/killall -9 SoundPlayer
	echo "done"
}

restart() {
	stop
	start
}

# See how we were called.
case "$1" in
  start)
	start
	;;
  stop)
	stop
	;;
  restart|reload)
	restart
	;;
  *)
	echo "Usage: $0 {start|stop|reload|restart}"
	exit 1
esac

exit $?
~~~

### A.4 /usr/bin/runSoundRecord

~~~sh
#! /bin/sh

[ -f /oem/YoudaoDictPen/output/SoundRecord ] || exit 0


save_core=`cat /userdata/cfg/debug.cfg | grep "save_core=" | awk -F= '{print $2}'`
if [ "1" == "$save_core" ] ;then
	ulimit -c 10485760
	echo 1 > /proc/sys/kernel/core_uses_pid
	echo "/userdisk/corefile/core-%e-%p-%t" > /proc/sys/kernel/core_pattern
else
	ulimit -c 0
fi

start() {
	# kill SoundRecord
	if [ "`get_pcba_version`" == "Almond_V0" ]; then
		export ALSA_LIB_ADD_GAIN=3
	elif [ "`get_pcba_version`" == "RK3562_Olive_V0" ]; then
		export ALSA_LIB_ADD_GAIN=1
		export ALSA_LIB_IS_DMIC=1
	fi
	logger -t "alsa-lib-input-gain" -p user.err "ALSA_LIB_ADD_GAIN=${ALSA_LIB_ADD_GAIN}"
    export LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs:${LD_LIBRARY_PATH}
	/usr/bin/killall -9 SoundRecord

	printf "Starting SoundRecord: "
	if [ "x`get_pcba_version`" = "xRK3562_Orange_V0" ]; then
		# orange platform we only use pdm mic link to soc directly
		export ALSA_LIB_IS_DMIC=true
	fi
	/oem/YoudaoDictPen/output/SoundRecord > /data/applog/SoundRecord.log 2>&1
	echo "done"
}

stop() {
	printf "Stopping SoundRecord: "
	/usr/bin/killall -9 SoundRecord
	echo "done"
}

restart() {
	stop
	start
}

# See how we were called.
case "$1" in
  start)
	start
	;;
  stop)
	stop
	;;
  restart|reload)
	restart
	;;
  *)
	echo "Usage: $0 {start|stop|reload|restart}"
	exit 1
esac

exit $?

~~~

### A.5 /usr/bin/runCapFrame

~~~sh
#!/bin/sh

if [ ! -d /userdata/applog ]; then
	mkdir /userdata/applog
fi

#enable core dump
if [ ! -d /userdisk/corefile ]; then
	mkdir /userdisk/corefile
fi

save_core=$(cat /userdata/cfg/debug.cfg | grep "save_core=" | awk -F= '{print $2}')
if [ "1" == "$save_core" ]; then
	ulimit -c 10485760
	echo 1 >/proc/sys/kernel/core_uses_pid
	echo "/userdisk/corefile/core-%e-%p-%t" >/proc/sys/kernel/core_pattern
else
	ulimit -c 0
fi

if [ ! -d /userdata/DictPenData/CapData ]; then
	mkdir -p /userdata/DictPenData/CapData
fi

pcba=$(get_pcba_version)
if [ "$pcba" == "Cherry_V0" ]; then
	mode=cherry_auto
elif [ "$pcba" == "Cherry-3566_V0" ]; then
	mode=cherry_auto
elif [ "$pcba" == "Cherry_X3" ]; then
	mode=cherry_no_oid
elif [ "$pcba" == "Dictpen2.0_V5" ]; then
	mode=g2_auto
elif [ "$pcba" == "Cherry_Cvitek_1826_V0" ] \
	|| [ "$pcba" == "Cherry_Cvitek_1826_V1_5G" ] \
	|| [ "${pcba}" == "CV1826_Melon_V0" ] \
	|| [ "${pcba}" == "PineApple_V0" ] \
	|| [ "${pcba}" == "Plum_V0" ]; then
	mode=cherry_auto
elif [ "$pcba" == "Y08_CV1813_V0" ]; then
	mode=""
	start_cmd="chrt -f 50 "   #set SCHED_FIFO priority
elif [ "$pcba" == "Almond_V0" ]; then
	mode=cherry_no_oid
elif [ "$pcba" == "RK3562_Melon_V0" ] || [ "$pcba" == "RK3562_Olive_V0" ]; then
	mode=cherry_no_oid
elif [ "$pcba" == "RK3562_Y07_V0" ] || [ "$pcba" == "RK3562_Y03_V0" ]; then
	mode=""
	start_cmd="chrt -r 10"   #set SCHED_RR priority
else
	mode=""
fi

log_num=$(find /data/applog/ -name "Capframe*" | wc -l)
log_num=$(expr $log_num - 10)
find /data/applog/ -name "Capframe*" | xargs ls -tr | head -1 | xargs rm

LOG_FILE=/userdata/applog/Capframe_$(date +%Y%m%d_%H%M%S).log

# Add y01 calibration auto adapter 360x480 -> 360x496
if [ "$pcba" == "RK3562_Orange_V0" ]; then
	calibration_param=$(vendor_storage -r VENDOR_SENSOR_CALIBRATION_ID -t string)
	argv=$(echo "$calibration_param" | grep -Eo "top=[0-9]+,left=[0-9]+,width=[0-9]+,height=[0-9]+")
	if [ ! "$argv" ]; then
		echo "No match camera sensor calibration crop paramters, check VENDOR_SENSOR_CALIBRATION_ID!"
	else
		ori_x=$(echo "$argv" | grep -Eo "left=[0-9]+" | grep -Eo "[0-9]+")
		ori_y=$(echo "$argv" | grep -Eo "top=[0-9]+" | grep -Eo "[0-9]+")
		ori_w=$(echo "$argv" | grep -Eo "width=[0-9]+" | grep -Eo "[0-9]+")
		ori_h=$(echo "$argv" | grep -Eo "height=[0-9]+" | grep -Eo "[0-9]+")
		echo "Ori calibration RECT=[${ori_w}x${ori_h}@${ori_x},${ori_y}]"
		if [ "$ori_h" -eq 480 ]; then
			echo "Fix y01 calibration auto adapter 360x480 -> 360x496"
			new_h=$((ori_h + 16))
			new_y=$((ori_y - 8))
			echo "New calibration RECT=[${ori_w}x${new_h}@${ori_x},${new_y}]"
			vendor_storage -w VENDOR_SENSOR_CALIBRATION_ID -t string -i "top=${new_y},left=${ori_x},width=${ori_w},height=${new_h}"
		fi
	fi
fi
#stdbuf -o0 /usr/bin/CaptureFrame $mode > $LOG_FILE 2>&1
$start_cmd /usr/bin/CaptureFrame $mode >$LOG_FILE 2>&1

#if crashed ,turn off led
/usr/bin/len_onoff.sh off
/usr/bin/len_onoff.sh off IR

#delete redundant logs if number of logs is more than 4.
f_path="/userdisk/corefile/Capframe*"
f_num=$(ls $f_path|wc -l)
f_num=$((f_num - 4))

while [ $f_num -gt 0 ]
do
	f_name=$(ls -t $f_path|tail -n 1)
	rm $f_name
	f_num=$((f_num - 1))
done

cp $LOG_FILE /userdisk/corefile/

~~~

### A.6 /usr/bin/runWpas

~~~sh
#!/bin/sh
# check cfg dir
if [ ! -d /userdata/cfg ] ;then
	mkdir -p /userdata/cfg
fi
# check wpas.conf content format each startup
echo "wpa_supplicant start ..." > /data/applog/wpa.log
if [ -f "/userdata/cfg/wpa_supplicant.conf" ]; then
	echo "check wpas.conf content format" >> /data/applog/wpa.log
	if [ `grep -c "ctrl_interface=/var/run/wpa_supplicant" /userdata/cfg/wpa_supplicant.conf` -eq 1 ] \
		&& [ `grep -c "update_config=1" /userdata/cfg/wpa_supplicant.conf` -eq 1 ]; then
		echo "check wpa_supplicant.conf successfully!" >> /data/applog/wpa.log
	elif [ `grep -c "ctrl_interface=/var/run/wpa_supplicant" /userdata/cfg/wpa_supplicant.conf.bak` -eq 1 ] \
		&& [ `grep -c "update_config=1" /userdata/cfg/wpa_supplicant.conf.bak` -eq 1 ]; then
		cp /userdata/cfg/wpa_supplicant.conf.bak /userdata/cfg/wpa_supplicant.conf
		echo "cp /userdata/cfg/wpa_supplicant.conf.bak /userdata/cfg/wpa_supplicant.conf" >> /data/applog/wpa.log
	else
		cp /etc/wpa_supplicant.conf /userdata/cfg/wpa_supplicant.conf
		echo "cp /etc/wpa_supplicant.conf /userdata/cfg/wpa_supplicant.conf" >> /data/applog/wpa.log
	fi
else
	cp /etc/wpa_supplicant.conf /userdata/cfg/wpa_supplicant.conf
	echo "cp /etc/wpa_supplicant.conf /userdata/cfg/wpa_supplicant.conf" >> /data/applog/wpa.log
fi
cp /userdata/cfg/wpa_supplicant.conf /userdata/cfg/wpa_supplicant.conf.bak
sync

# kill wpas
/usr/bin/killall -9 wpa_supplicant

# rm wpas tmp unix-socket fd
if [ -f /var/run/wpa_supplicant/wlan0 ] ;then
	/bin/rm /var/run/wpa_supplicant/wlan0
	echo "/bin/rm /var/run/wpa_supplicant/wlan0" >> /data/applog/wpa.log
fi

save_core=`cat /userdata/cfg/debug.cfg | grep "save_core=" | awk -F= '{print $2}'`
if [ "1" == "$save_core" ] ;then
	ulimit -c 10485760
	echo 1 > /proc/sys/kernel/core_uses_pid
	echo "/userdisk/corefile/core-%e-%p-%t" > /proc/sys/kernel/core_pattern
else
	ulimit -c 0
fi

echo "runwpa---------------" > /dev/kmsg
try_count=30
try_insmod=3
wlan0_state=`ifconfig -a | grep wlan0`
while :
do
	if [ "" != "${wlan0_state}" ]; then
		break
	fi
	sleep 0.1
	wlan0_state=`ifconfig -a | grep wlan0`
done

if [ -e /data/cfg/bes2600_dpd_flag ];then
	rm -rf /data/cfg/bes2600_dpd_flag
	rm -rf /data/cfg/bes2600_dpd_golden.bin
	cp /userdata/cfg/bes2600_dpd.bin /data/cfg/bes2600_dpd_golden.bin -rf
fi

# start wpas
/usr/sbin/wpa_supplicant -Dnl80211 -iwlan0 -c/userdata/cfg/wpa_supplicant.conf

~~~

### A.7 /usr/bin/runWifiMgr

~~~sh
#!/bin/sh

service_name="wifi-manager"
/usr/bin/killall -9 ${service_name}

wpa_state=`ps | grep wpa_supplicant | grep -v grep`
while :
do
	if [ "" != "${wpa_state}" ]; then
		break
	fi
	sleep 0.1
	wpa_state=`ps | grep wpa_supplicant | grep -v grep`
done
sleep 0.1

# check system config bt state
wifi=`sys_config wifi`
if [ "0" != "$wifi" ];then
    wifi=1
fi

save_core=`cat /userdata/cfg/debug.cfg | grep "save_core=" | awk -F= '{print $2}'`
if [ "1" == "$save_core" ] ;then
	ulimit -c 10485760
	echo 1 > /proc/sys/kernel/core_uses_pid
	echo "/userdisk/corefile/core-%e-%p-%t" > /proc/sys/kernel/core_pattern
	/usr/bin/${service_name} $wifi > /data/applog/wifimgr.log 2>&1
else
	ulimit -c 0
	/usr/bin/${service_name} $wifi > /dev/null  2>&1
fi

~~~


## 附录 B：S50 六个 + 事件驱动两个 + runDbus 脚本原文

### B.1 /usr/bin/run_uevent_monitor

~~~sh
#!/bin/sh
runtime_dir=/usr
# kill ueventmon
/usr/bin/killall -9 ueventmon
    
if [ -f /data/applog/ueventmon.log ] ;then
	rm -f /data/applog/ueventmon.log
fi
# start ueventmon
${runtime_dir}/bin/ueventmon >> /data/applog/ueventmon.log 2>&1

~~~

### B.2 /usr/bin/run_input_event_monitor

~~~sh
#!/bin/sh

# kill input_subsytem_monitor
/usr/bin/killall -9 input_subsytem_monitor

if [ -f /data/applog/input_subsytem_monitor.log ] ;then
	rm -f /data/applog/input_subsytem_monitor.log
fi
# start input_subsytem_monitor
/usr/bin/input_subsytem_monitor >> /data/applog/input_subsytem_monitor.log 2>&1

~~~

### B.3 /usr/bin/runBluez

~~~sh
#!/bin/sh

function run_rtl_hciattach()
{
	bt_init.sh start
	hci0_state=`hciconfig | grep hci0`
	while :
	do
		if [ "" != "${hci0_state}" ]; then
			break
		fi
		sleep 0.1
		hci0_state=`hciconfig | grep hci0`
	done
}

function run_bes_hciattach()
{
	bt_open_state=`cat /dev/bes2600 | grep bt_opened`
	while :
	do
		if [ -n "${bt_open_state}" ]; then
			break
		fi
		sleep 0.1
		bt_open_state=`cat /dev/bes2600 | grep bt_opened`
	done
	sleep 0.1
	bt_init.sh start
}

function run_skw_hciattach()
{
	insmod /lib/modules/rfcomm.ko
	insmod /lib/modules/skwbt.ko
	hci0_state=`hciconfig | grep hci0`
	while :
	do
		if [ "" != "${hci0_state}" ]; then
			break
		fi
		sleep 0.1
		hci0_state=`hciconfig | grep hci0`
	done
}

function run_skw_hciattach_y05()
{
	insmod /system/lib/modules/rfcomm.ko
	insmod /system/lib/modules/skwbt.ko
	hci0_state=`hciconfig | grep hci0`
	while :
	do
		if [ "" != "${hci0_state}" ]; then
			break
		fi
		sleep 0.1
		hci0_state=`hciconfig | grep hci0`
	done
}

function run_hciattach()
{
	board=`get_pcba_version`
	if [ "${board}" == "Almond_V0" ]; then
		run_bes_hciattach
	elif [ "${board}" == "RK3562_Melon_V0" ]; then
		run_bes_hciattach
	elif [ "${board}" == "RK3562_Olive_V0" ]; then
		run_bes_hciattach
	elif [ "${board}" == "RK3562_Orange_V0" ] || [ "${board}" == "RK3562_Y02_V0" ] || [ "${board}" == "RK3562_Y02-1_V0" ] || \
		 [ "${board}" == "RK3562_Y03_V0" ]; then
		run_bes_hciattach
	elif [ "${board}" == "RK3562_Popcorn_V0" ]; then
		run_bes_hciattach
	elif [ "${board}" == "Cherry_Cvitek_1826_V1_5G" ]; then
		run_bes_hciattach
	elif [ "${board}" == "CV1826_Melon_V0" ]; then
		run_bes_hciattach
    elif [ "${board}" == "Plum_V0" ] || [ "${board}" == "PineApple_V0" ] || [ "${board}" == "PineApple_V0" ]; then
		run_bes_hciattach
	elif [ "${board}" == "Apollo_Pro_V0" ]; then
		sleep 0.1
		btmgmt le off
		run_bes_hciattach
	elif [ "${board}" == "Hermes_V0" ] || [ "${board}" == "Hermes_V1" ]; then
		run_rtl_hciattach
	elif [ "${board}" == "Y09_RV1106_V0" ] || [ "${board}" == "Y09P_RV1106_V0" ] || [ "${board}" == "Y08_CV1813_V0" ]; then
		run_skw_hciattach
	elif [ "${board}" == "RK3562_Y07_V0" ]; then
		run_skw_hciattach_y05
	elif [ "${board}" == "RK3326S_Y05_V0" ]; then
		run_skw_hciattach_y05
	else
		run_rtl_hciattach
	fi
	sleep 0.1
}

# kill bluetoothd
/usr/bin/killall -9 bluetoothd

save_core=`cat /userdata/cfg/debug.cfg | grep "save_core=" | awk -F= '{print $2}'`
if [ "1" == "$save_core" ] ;then
	ulimit -c 10485760
	echo 1 > /proc/sys/kernel/core_uses_pid
	echo "/userdisk/corefile/core-%e-%p-%t" > /proc/sys/kernel/core_pattern
else
	ulimit -c 0
fi

run_hciattach

/usr/libexec/bluetooth/bluetoothd -C -n -d -E > /dev/null 2>&1

~~~

### B.4 /usr/bin/runBlueAlsa

~~~sh
#!/bin/sh

# kill bluealsa
/usr/bin/killall -9 bluealsa

save_core=`cat /userdata/cfg/debug.cfg | grep "save_core=" | awk -F= '{print $2}'`
if [ "1" == "$save_core" ] ;then
	ulimit -c 10485760
	echo 1 > /proc/sys/kernel/core_uses_pid
	echo "/userdisk/corefile/core-%e-%p-%t" > /proc/sys/kernel/core_pattern
else
	ulimit -c 0
fi

if [ "x`get_pcba_version`" = "xRK3562_Y03_V0" ]; then
	/usr/bin/bluealsa --profile=a2dp-source --profile=hfp-ag --a2dp-volume --sbc-quality=0 > /dev/null 2>&1
elif [ "x`get_pcba_version`" = "xRK3562_Y07_V0" ]; then
	/usr/bin/bluealsa --profile=a2dp-source --profile=hfp-ag --a2dp-volume --sbc-quality=0 > /dev/null 2>&1
elif [ "x`get_pcba_version`" = "xRK3562_Y02_V0" ]; then
	/usr/bin/bluealsa --profile=a2dp-source --profile=hfp-ag --a2dp-volume --sbc-quality=0 > /dev/null 2>&1
elif [ "x`get_pcba_version`" = "xRK3562_Y02-1_V0" ]; then
	/usr/bin/bluealsa --profile=a2dp-source --profile=hfp-ag --a2dp-volume --sbc-quality=0 > /dev/null 2>&1
elif [ "x`get_pcba_version`" = "xRK3562_Orange_V0" ]; then
	/usr/bin/bluealsa --profile=a2dp-source --profile=hfp-ag --a2dp-volume --sbc-quality=0 > /dev/null 2>&1
elif [ "x`get_pcba_version`" = "xY08_CV1813_V0" ]; then
	/usr/bin/bluealsa --profile=a2dp-source --profile=hfp-ag --a2dp-volume --sbc-quality=0 > /dev/null 2>&1
elif [ "x`get_pcba_version`" = "xY09P_RV1106_V0" ]; then
	/usr/bin/bluealsa --profile=a2dp-source --profile=hfp-ag --a2dp-volume --sbc-quality=0 > /dev/null 2>&1
elif [ "x`get_pcba_version`" = "xY09_RV1106_V0" ]; then
	/usr/bin/bluealsa --profile=a2dp-source --profile=hfp-ag --a2dp-volume --sbc-quality=0 > /dev/null 2>&1
elif [ "x`get_pcba_version`" = "xRK3326S_Y05_V0" ]; then
	/usr/bin/bluealsa --profile=a2dp-source --profile=hfp-ag --a2dp-volume --sbc-quality=0 > /dev/null 2>&1
else
	/usr/bin/bluealsa --profile=a2dp-source --sbc-quality=0 > /dev/null 2>&1
fi

~~~

### B.5 /usr/bin/runBtMgr

~~~sh
#!/bin/sh

service_name="bt-manager"
/usr/bin/killall -9 ${service_name}

# check system config bt state
bt=`sys_config bt`
if [ "1" != "$bt" ];then
    bt=0
fi

bluez_state=`ps | grep bluetoothd | grep -v grep`
while :
do
	if [ "" != "${bluez_state}" ]; then
		break
	fi
	sleep 0.1
	bluez_state=`ps | grep bluetoothd | grep -v grep`
done
sleep 0.1

pcba_version=`/usr/bin/get_pcba_version`
if [ "${pcba_version}" == "PineApple_V0" ] || [ "${pcba_version}" == "Y08_CV1813_V0" ];then
    export SN=$(yd_misc_info_tool -r YD_LINUX_SN_ID -t string | awk '{print $2}')
else
    export SN=$(vendor_storage -r VENDOR_SN_ID | awk '{print $2}')
fi

save_core=`cat /userdata/cfg/debug.cfg | grep "save_core=" | awk -F= '{print $2}'`
if [ "1" == "$save_core" ] ;then
	ulimit -c 10485760
	echo 1 > /proc/sys/kernel/core_uses_pid
	echo "/userdisk/corefile/core-%e-%p-%t" > /proc/sys/kernel/core_pattern
	/usr/bin/${service_name} $bt > /data/applog/btmgr.log 2>&1
else
	ulimit -c 0
	/usr/bin/${service_name} $bt > /dev/null  2>&1
fi

~~~

### B.6 /usr/bin/runOtaMgr

~~~sh
#!/bin/sh
LOG_FILE=/userdata/applog/ota.log
/usr/bin/killall -9 ota_mgr

save_core=`cat /userdata/cfg/debug.cfg | grep "save_core=" | awk -F= '{print $2}'`
if [ "1" == "$save_core" ] ;then
	ulimit -c 10485760
	echo 1 > /proc/sys/kernel/core_uses_pid
	echo "/userdisk/corefile/core-%e-%p-%t" > /proc/sys/kernel/core_pattern
else
	ulimit -c 0
fi

if [ -e /etc/client.crt ];then
    cp /etc/client.crt /tmp
fi
/usr/bin/ota_mgr >> $LOG_FILE 2>&1

~~~

### B.7 /usr/bin/runGsorChger

~~~sh
#!/bin/sh

# when hal-screen off

power_state=$(cat /sys/class/power_supply/ac/online)

if [ -e /tmp/.screen_state  ]; then
	screen_state=$(cat /tmp/.screen_state | cut -d"=" -f2)
	#echo $screen_state
	if [ $screen_state == "0"  ]; then
		if [ $power_state == "1"  ]; then
			echo 6 > /sys/kernel/rk817_cur/charge_cur
		fi
	elif [ $screen_state == "1"  ]; then
		if [ $power_state == "1"  ]; then
			echo 1 > /sys/kernel/rk817_cur/charge_cur
		fi
	fi
else
	echo "screen_on=1" > /tmp/.screen_state
fi

~~~

### B.8 /usr/bin/runLcdEsd

~~~sh
#!/bin/sh
hal-screen off
sleep 1
hal-screen on
~~~

### B.9 /usr/bin/runDbus

~~~sh
#!/bin/sh
#
# messagebus:   The D-BUS systemwide message bus
#
# chkconfig: 345 97 03
# description:  This is a daemon which broadcasts notifications of system events \
#               and other messages. See http://www.freedesktop.org/software/dbus/
#
# processname: dbus-daemon
# pidfile: /var/run/messagebus.pid
#

# Sanity checks.
[ -x /usr/bin/dbus-daemon ] || exit 0

# Create needed directories.
[ -d /var/run/dbus ] || mkdir -p /var/run/dbus
[ -d /var/lock/subsys ] || mkdir -p /var/lock/subsys
[ -d /tmp/dbus ] || mkdir -p /tmp/dbus

RETVAL=0

start() {
    printf "Starting system message bus: "

    dbus-uuidgen --ensure
    dbus-daemon --system
    RETVAL=$?
    echo "done"
    [ $RETVAL -eq 0 ] && touch /var/lock/subsys/dbus-daemon
}

stop() {
    printf "Stopping system message bus: "

    ## we don't want to kill all the per-user $processname, we want
    ## to use the pid file *only*; because we use the fake nonexistent 
    ## program name "$servicename" that should be safe-ish
    killall dbus-daemon
    RETVAL=$?
    echo "done"
    if [ $RETVAL -eq 0 ]; then
        rm -f /var/lock/subsys/dbus-daemon
        rm -f /var/run/messagebus.pid
    fi
}

# See how we were called.
case "$1" in
    start)
        start
        ;;
    stop)
        stop
        ;;
    restart)
        stop
        start
        ;;
    condrestart)
        if [ -f /var/lock/subsys/$servicename ]; then
            stop
            start
        fi
        ;;
    reload)
        echo "Message bus can't reload its configuration, you have to restart it"
        RETVAL=$?
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|condrestart|reload}"
        ;;
esac
exit $RETVAL

~~~


---

> 证据完整性：本卡引用的 20 条 E 编号与 evidence/L2-03/manifest.json 一一对应；脚本正文与 inventory.json 的 sha256 21/21 一致（E-5668f15e276a）；脱敏扫描 0 命中（E-731656199109）。
