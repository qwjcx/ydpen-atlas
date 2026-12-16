---
id: X-06
layer: X
title: init以外脚本与自动化
rubric: F
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: init 之外的脚本与自动化全图：/usr/bin、/usr/sbin、/etc 下 shell 脚本、/etc/mdev.conf 与 udev 规则、cron/at、watchdog、时间同步、日志轮转、WiFi/BT 管理脚本、输入事件与省电/休眠/关机、OTA 自动检查、S99 钩子、工厂/测试钩子、login shell 环境与 ifup 钩子；区分原厂与项目期注入
owner: w10
reviewer: ""
evidence: evidence/X-06/manifest.json
unknowns:
  - "本桶只读扫描未覆盖 /userdisk 与 /userdata 的完整内容（rootfs_x 为空目录）：其中脚本是否为原厂/项目期注入仅按 L2-05/L2-07 既有鉴定，未逐文件复核"
  - "S99-auto-reboot 的 auto_reboot.sh 分支与 S99_run_test_scripts 在 SNAP 镜像仅见条件文件 power_lost_test.sh；auto_reboot.sh 缺失、skip_login.sh 不在 rootfs 快照，二者真实触发与副作用未运行观测"
  - "recovery_wifi_bt 经 mdev 在 add/remove 被调用（ACTION!=change 直接退出）；udev 61-bes.rules 的 ACTION==change 路径因 udevd 未运行未触发，bes2600 change 事件来源未知"
  - "/etc/mdev.conf 为 0666 但在只读 erofs 上运行期不可改；经 remount_diskpart（debug.cfg remount_rw=1）或 root 重挂后规则注入的实际影响未实验"
  - "at/atd、logrotate 未在盘上找到；是否存在其它同名/异名同类自动化服务未做全盘证明"
  - "watchdog 只见 U-Boot 字符串、S01 停止命令、sysfs inactive；libydhal_devices.so 的 feed_watchdog 调用方未知，看门狗实际复位未测试"
  - "watch_ntpd.sh 的 480 s 轮询、断网/恢复与 ntpd -gq 退出时序未做受控实验（仅有历史 syslog 行）"
  - "wifi_start.sh、reconnect_saved_bt.sh、check_ota_version、check_updata_result、tar_syslog、start_logging、check_stop_input_deamon_times.sh、check_lost_found_dir.sh 在 rootfs 文本与已扫库串中未见调用者，可能由 miniapp/console_run/人工调用，未证实"
  - "check_ota_space 仅见 libyddal_adapter_core.so 串引用，参数构造与删除动作是否在真实 OTA 流程触发未观测"
  - "启动期 4 次 chk_ver 的始发客户端未定位（miniapp/JS 或其它 ubus 客户端）"
  - "system_sleep_wakeup / system_power_off 的完整唤醒-关机状态机只在静态层复核；本次未触发静置休眠/唤醒，低电量、RTC 唤醒、Y07 等分支未实跑"
  - "pm-utils 的 sleep.d 钩子是否会被任何路径调用未证实；正常休眠直接写 /sys/power/state，不经过 pm-utils"
  - "usbmount 与 ifup/ifdown 钩子（wait_iface、nfs_check）因 udevd 未运行、interfaces 仅 lo，实际未被触发；手工调用影响未知"
  - "input-event-daemon 的 [Keys] 活动映射仅见注释；各机型 conf 的 factory_reset 键映射均为注释，是否另有按键组合或 HAL 调用 factory_reset 未证实"
  - "本桶证据为 2026-12 只读窗口的静态/串扫与既有运行态转引；未对设备做任何写入、服务启停或重放实验"
updated_at: 2026-12-16
---

# X-06 init以外脚本与自动化

> 快照 SNAP-2026-12-15；静态取自服务器 rootfs_x（与 inventory.json 同源），补窗为 2026-12-16 17:27 CST 的笔端只读探针（recorded，另一个开机周期）。
> 证据短别名 E-xxxxxxxxxxxx 在本桶 [manifest](../evidence/X-06/manifest.json) 或既有桶 manifest 中解析；本桶证据文件见 §1.2。
> 置信约定：**【确证】** = 本快照原文/哈希或已记录条件的只读运行态观测；**【推断】** = 由直接证据推导、未实跑；**【未知】** = 未确认。
> 范围口径：只展开 init（inittab/rcS/S01…S99 外壳）之外的脚本与自动化；init.d 24 项本身见 L2-01，run* 守护入口见 L2-03/L2-04。**项目期注入只登记、不计原厂面**（§2.3）。

## 0. 结论速览

1. **全树 shebang 脚本 268 个（numbers.json l8_02_scripts_shebang）；本桶在五个目录的 scoped 扫描命中 234 个**：usr/bin 146、etc 30（其中 init.d 22）、rockchip-test 51、opt/unixbench 4、usr/sbin 3。解释器以 #!/bin/sh（123；另有 #! /bin/sh 11）、#!/bin/bash（54；另有 #!/bin/bash -e 6）、perl（37）为主。【确证】（X-06#1 E-d3352bcedee5、X-06#11 E-ad8f5dc5eda0）
2. **init 之外没有统一调度器**，自动化来自五类触发：常驻定时循环（watch_ntpd.sh 480 s、crond 2 条任务、syslogd 轮转）；事件驱动（mdev 热插拔三条规则、input-event-daemon 的 Idle/Switches/Extend 配置）；S99 开机钩子（5 个 S99*）；HAL/JS 经 youdao_console_run 触发的脚本（factory_*、input-event-handle、check_ota_space、system_power_*/sleep 等）；手动测试/运维脚本（rockchip-test 15 项、auto_aging_test 等）。【确证】（X-06#2 E-133cbd347390）
3. **/etc/mdev.conf 是 0666 的 190 B 文件（sha12 1986c8c41046），三条规则均带 0666 与 root 命令**：adb_mtp[0-9] → usbdevice_action.sh（add→S98usbdevice start / remove→stop）；input/event[0-9](@) → input_rule.sh；bes2600(*) → recovery_wifi_bt $ACTION。S01systeminit 在 0.92 s 把 /proc/sys/kernel/hotplug 设为 /sbin/mdev 并 mdev -s。【确证】（X-06#3 E-279c5c7eb32f、X-06#7 E-04a5f9eacdba、E-b596d2db6ca8）
4. **mdev 的 666 立即生效：live /dev/input/event0…event9 与 /dev/bes2600 均为 crw-rw-rw-（0666）** → 任何本地用户可注入/读取输入事件、可向 WiFi/BT 芯片控制节点写入；/etc/mdev.conf 本身 0666 但在只读 erofs 上不可改，只有 remount_diskpart（debug.cfg remount_rw=1）或 root 重挂后失效。【确证】live 权限与 mdev 规则；【推断】影响（X-06#7、X-06#3）
5. **本机没有运行 udevd**：ps 0 个 udevd（两次开机窗口一致）；/usr/bin/S10udev 存在但不在 /etc/init.d、全文 0 调用者。因此 usr/lib/udev/rules.d 30 个 + /etc/udev/rules.d 1 个（共 31 个规则；usbmount、61-bes、61-usbdevice、61-partition-init、88-camera、99-permissions、90-pulseaudio）在出厂启动路径上**不生效**；唯一运行过的热插拔路径是 mdev，dmesg 可见 recovery_wifi_bt 在 add 事件被调用后因 ACTION!=change 退出（1.106899 / 1.311238）。【确证】（X-06#5 E-31b432d0e21a、X-06#7、E-e196e9f29cec、E-394a18162f72）
6. **cron 只有 S99crond 写入的 2 行**：*/2 分钟 /usr/bin/check_user_space.sh；*/1 分钟 /sbin/hwclock -w。crond(busybox) 以 root 常驻；/var/spool 是指向 ../tmp 的软链；crontab 实测为 /var/spool/cron/crontabs/root（0600，106 B）。盘上没有 /etc/cron*、at、atd、logrotate 二进制或配置（busybox applet 里无 at/atd）。【确证】（X-06#4 E-222ff189444a、X-06#7、E-b596d2db6ca8）
7. **watchdog 原厂正常运行时不启用**：U-Boot bootcmd 有 start_watchdog_when_nomal_boot；S01systeminit:617 执行 echo stop > /sys/class/misc/watchdog/control（dmesg 0.912553 control_store: 603: stop）；live 与快照 sysfs 均为 state=inactive、timeout=20、nowayout=0。**没有常驻喂狗进程**；/usr/sbin/watchdog 是 busybox 符号链接，无 /etc/watchdog.conf、无调用者；libydhal_devices.so 字符串含 feed_watchdog 与 stop 命令，但 readelf -Ws 无该导出、调用链未知。【确证】（X-06#6 E-d088b774de9d、X-06#7、E-766c50d73416、E-394a18162f72）
8. **时间同步是单脚本循环**：/usr/bin/watch_ntpd.sh 每 480 s 检查；若 ps 无 ntpd 且（ping -c1 -W2 0.pool.ntp.org 成功 **或** wlan0 没有 inet 地址）→ ntpd -gq &（一次性校时）。check_wlan0_ip 在“无 inet”时返回 0（真）→ 开机还没拿到 IP 也会触发回调式校时。无 chrony/systemd-timesyncd；ntpd 是独立 ELF（757,832 B），非常驻。RTC 由 cron 每分钟 hwclock -w 写回，S01DebugUart 另有 hwclock -t。【确证】脚本原文与 live ps；【未知】断网/恢复时序（X-06#4、X-06#7、E-394a18162f72）
9. **日志轮转由 syslogd 内置完成，没有 logrotate**：S22syslogd 参数 -s 1200 -b 10（>1200 KB 轮转、保留 10 份；numbers l1_05_syslog_messages_rotations=10，实测 messages.0–.9）。/etc/syslog.conf 6 条路由：cron.info→syslog/cron.log；local1.*→applog/UserAction.log；local2.*→applog/OfflineRM.log；local7.*→applog/YD_PEN_APP.log；user.alert+kern.alert→syslog/rk817_battery.log。空间治理由 cron 每 2 分钟的 check_user_space.sh 在 /userdata 使用率 >90%（Dictpen2.0 为 50%）时删除/截断 corefile、kernel_panic*、applog 与 CapData（rm_free.sh 还会截断仍被打开文件的 fd）。【确证】（X-06#4、E-4f6f63ad910e、E-b596d2db6ca8）
10. **input-event-daemon 是空闲/省电自动化的执行引擎**：Orange 出厂模板 [Idle] 为 30s hal-screen down；60s len_onoff.sh off; hal-screen off; freq_adj low；600s system_sleep_wakeup；reset=hal-screen reset; system_post_wakeup；[Switches] RADIO:0→ifconfig wlan0 down；[Extend] gsensor→runGsorChger；[InputSh] lcdesd→runLcdEsd。运行态 live 阈值为 570/600/1200 s（bright_time=600，经 input-event-handle 改写；numbers l0_09_idle_thresholds_s）。配置副本在可写 /userdata（/data/cfg），bind mount 覆盖 /etc/input-event-daemon.conf → 配置即 root 命令面。【确证】（X-06#3、X-06#4、E-1136b3415a98、E-980fcee259fe）
11. **休眠/关机脚本有“五道门槛”**：system_sleep_wakeup(719 行) 与 system_power_off(174 行) 在动作前检查 OTA 标志（/data/cfg/ota_shm_data 偏移 9，非 0 即阻止）、/tmp/mp3playing、充电中、通话、miniapp 下载；任一命中就每 60 s 轮询而不睡/不关。Orange 分支写 +10800 s wakealarm（numbers l0_09_orange_sleep_wakealarm_s=10800）后 echo mem > /sys/power/state。safe_powerdown 会 killall guardian_run、fuser -m /userdata 逐 PID kill -9，再按 ac/usb online 选 reboot charge 或 poweroff。【确证】脚本原文与 numbers；【未知】唤醒/低电量分支实跑（X-06#4、E-80faafd749b8、E-0d983cb81c0d、E-7764e119b65b）
12. **WiFi/BT 管理脚本全部 root**：S40network（S01systeminit 调用）加载 rfkill/cfg80211/mac80211 与 bes2600.ko（dd /dev/mmcblk0p3 skip=20000 count=600 到 /data/cfg/bes2600_factory.txt；按电量/充电与 /data/cfg/bes2600_dpd_time 的 604800 s 阈值选 dpd/no_dpd）；bt_init.sh 按板型走 bes/rtl/rtk_hciattach 分支；recovery_wifi_bt/bes_recovery 经 mdev/udev；wifi_start.sh 接受 SSID/PWD 参数、用未转义 sed 写入 /tmp/wpa_supplicant.conf 并把口令 echo 到 stdout；reconnect_saved_bt.sh 按 sys_config bt_addr 回连；后两者在已扫面未见调用者。【确证】脚本原文；【未知】调用者（X-06#4、E-75ea1b11791d）
13. **OTA 没有 cron/init 定时脚本**：ota_mgr 由 ubus 动作驱动；启动期 ota.log 实测 1 次 register + 4 次 checkVersion（约 1 分钟内、明文 HTTP:80 到 iotapi.abupdate.com、无新版本 status 0）→ 自动检查确实发生，但发起 chk_ver 的 ubus 客户端未定位。shell 侧：check_ota_space 被 libyddal_adapter_core.so 串引用（check_ota_space / 路径 / cpCmd 前缀），空间不足时对 /userdata 宽口径 rm -rf 或对 /backup 删 *.img；check_ota_version 与 check_updata_result 无调用者，check_updata_result 还引用未定义变量 $ota_download_success，失败判定可重启进 recovery；check_ota_version 仍读旧的 /userdata/swap/swap.file（实际 /userdisk/swap，L1-04 已登记路径漂移）。【确证】+【未知】（X-06#4、X-06#5、E-a610b1a9c44b、E-e37d50ce8648）
14. **5 个 S99* 脚本是 S99-auto-reboot、S99_run_test_scripts、S99collect_panic、S99crond、S99input-event-daemon**（numbers l2_07_s99_hooks=2 只统计前两条测试钩子）。前两条在开机时分别 source/执行 /userdata/rockchip-test/power_lost_test.sh、auto_reboot.sh 与 /userdisk/skip_re/skip_login.sh；**这三个可写分区路径是持久化 root 执行槽**，而本机快照里的 power_lost_test.sh 已被项目期替换为 mitm/ssh/antishutdown 钩子（748 B，sha 0756a764…），skip_login.sh live 也是项目期钩子（433 B）→ 只登记、不计原厂面。S99collect_panic 无条件把 /tmp/mountall* 拷到 /userdisk/corefile；S99crond 写 2 行 crontab；S99input-event-daemon 按板型选配置、bind mount 并起 input-event-daemon -v。【确证】（X-06#4；脚本 sha12 ff627473ef7b / 684bec501879；L2-05、L2-07 E-7061d60edc08）
15. **工厂/复位钩子靠 HAL 串与固定脚本**：libyddal_adapter_core.so 含 “user click factory_reset / factory_and_clear” 串；factory_reset 删指定项（.testOptionsOn、两处 mockLogin、两处 env.json）并把 preferences.json 的 device_provisioned 置 false；factory_and_clear 在 /userdisk 做多轮 rm -rf（grep -v data 会过宽保留名字含 data 的目录）；factory_clear 写 --wipe_all 到 /userdata/recovery/command 并 reboot recovery。/etc/input-event-daemon*.conf 中 factory_reset 只出现在注释行（FN+VOLUMEUP = factory_reset_cfg），Orange 无活动按键映射。rockchip-test 为纯手动交互菜单（15 项，无调用者）。【确证】（X-06#4、X-06#5、E-3b047b0a08a7、E-4848c1809c23）
16. **登录 shell 环境自动化**：/etc/profile 统一 source /etc/profile.d/*.sh（7 个）：ADBD_SHELL=/bin/sh、ADB_TCP_PORT=5555、bootenv.sh 从 /proc/cmdline 取 serialno→SN / slot_suffix→SLOT 并跑 get_pcba_version 设 ALSA_LIB_*、gst.sh 一批 GST_*、lang/umask 022/xdg。每个控制台/adb/ssh 登录 shell 都会读 SN 并设置 ADB_* 环境（无凭据值）。【确证】（X-06#4、X-06#3）
17. **深度 II 的原因**：本桶完成了全量静态清单、sha256 锚点、调用面串扫与一次 live 只读权限/进程核对，但 aim 的自动化多数未被触发（panic 分支、ntp 轮询、休眠/唤醒、OTA 下载清理、udev 规则、测试钩子）；按 SPEC §2.1 取关键项最低值，收口为 II。【确证】本桶证据范围

## 1. 口径、证据与复现

> 本节的采集条件/证据索引表与 §2.1–§2.3 的计数/清单表，来源列即证据锚点；分析性断言均带【确证】/【推断】/【未知】。

### 1.1 三套记录

| 记录 | 条件 | 用途 |
|---|---|---|
| 静态 SNAP | rootfs_x（erofs 解包树，SNAP-2026-12-15）；与 inventory.json 同源 | 脚本原文、sha256、配置/规则、目录存在性、udev 规则、S99、profile.d、syslog.conf |
| 既有运行态转引 | 单次开机 ps/日志（L2-04 E-394a18162f72、L2-01 E-b596d2db6ca8） | 进程（crond/watch_ntpd/input-event-daemon/无 udevd）、crontab 2 行、mdev 运行痕迹 |
| 本桶 live 只读 | 2026-12-16 17:27:13 CST；RK3562_Orange_V0；up 9:18；只读命令 | mdev.conf 0666、/dev 节点 0666（live）、hotplug=/sbin/mdev、watchdog inactive、/tmp 标志、S99 列表 |

- 本桶未对设备写入、未启停服务、未改任何配置；/userdisk/antishutdown.sh 守卫未触碰。
- 本桶 live 与 L2-04 单次开机不是同一周期，只比“存在/权限/进程名”，不复用时间戳。【确证】

### 1.2 本桶证据

| 文件 | E 编号 | 内容 |
|---|---|---|
| 01_script_catalog.txt | E-d3352bcedee5 | shebang 脚本清单（scoped 234 个）+ 非 shebang 自动化工件表 |
| 02_automation_matrix.txt | E-133cbd347390 | 自动化矩阵 A–F 全文（触发→脚本→动作→权限→输入可控性→风险，逐行置信） |
| 03_rules_configs.txt | E-279c5c7eb32f | mdev.conf、udev 规则清单与项目规则、usbmount/network/profile.d/syslog.conf、cron 存在性、input-event 活动映射、live 状态 |
| 04_script_excerpts.txt | E-222ff189444a | 关键脚本原文摘录（S99、watch_ntpd、check_*、input-event-handle、power/sleep、S98usbdevice、bt_init、factory_*、save_sys_cfg 等） |
| 05_reference_scan.txt | E-31b432d0e21a | 脚本名调用者/引用面扫描（文本目录+选定库串） |
| 06_key_hashes_and_watchdog.txt | E-d088b774de9d | 关键文件 sha256 锚点；watchdog 串/符号；S01 mdev 行；adapter_core check_ota_space 串 |
| 07_live_probe.txt | E-04a5f9eacdba | live 只读探针输出（2026-12-16 17:27 CST） |
| README.md | E-1ea3508e8c60 | 说明、复现、局限 |
| scripts/*（13 个探针 + make_manifest.mjs） | X-06#9–#22 | 服务器只读探针 01–12、笔端只读探针、manifest 生成器 |

### 1.3 复现（cwd = ydpen-atlas；路径为相对路径/占位符）

    # 服务器 rootfs_x（只读；脚本 stdin 传入）
    Get-Content -Raw evidence/X-06/scripts/probe_server_01.sh | ssh -i <key> -p <server-port> <user>@<server> "sudo sh -s"
    # 02..12 同理（每个探针均只读，ROOT 优先取 ROOTFS_X，否则取 ydpen 家目录下的 ydpen/data/rootfs_x）
    # 笔端只读（另一个开机窗口）
    Get-Content -Raw evidence/X-06/scripts/probe_live_x06.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s"
    # 重建 manifest（E-<sha256[:12]>）
    node evidence/X-06/scripts/make_manifest.mjs

## 2. 清单口径与原厂/项目期边界

### 2.1 脚本数量（口径分列）

| 口径 | 值 | 方法 / 来源 |
|---|---:|---|
| 全树 shebang 脚本 | 268 | numbers.json l8_02_scripts_shebang（既有） |
| 本桶 scoped 扫描 | 234 | usr/bin、usr/sbin、etc、opt/unixbench、rockchip-test，find -type f -size -200k，首 2 字节 #!（未含 usr/lib/pm-utils 12 等）【确证】X-06#1 |
| ├ usr/bin | 146 | 同上；与 L8-02 §4.1 同值 |
| ├ usr/sbin | 3 | alsaconf、pm-powersave、i2c-stub-from-dump |
| ├ etc | 30 | init.d 22（20 S + rcS + rcK；ninfod.sh 无 #! 未计）+ 非 init 8（profile.d/bootenv.sh、usbmount 2、network 2、pulse 2、ssl 1） |
| ├ rockchip-test | 51 | 手动测试套件 |
| └ opt/unixbench | 4 | 基准测试 |

### 2.2 非 shebang 自动化工件

- /etc/mdev.conf（190 B，0666）、/etc/syslog.conf（315 B，0644）、/etc/profile（469 B）+ profile.d 7 个（0644）、/etc/udev/udev.conf（49 B，仅注释）、/usr/lib/udev/rules.d 30 个 + /etc/udev/rules.d 1 个（共 31 个 .rules）、/etc/usbmount/usbmount.conf 与 mount.d/umount.d 钩子、/etc/network/interfaces（仅 lo）+ if-pre-up.d/wait_iface + nfs_check、/etc/input-event-daemon*.conf 29 个、/etc/init.d/.usb_config（11 B，仅 usb_mtp_en）、/etc/debug.cfg（112 B）、/var/spool → ../tmp 软链。【确证】（X-06#1、#3）

### 2.3 项目期注入（只登记、不计原厂面）

| 项 | 证据 | 说明 |
|---|---|---|
| /userdisk/antishutdown.sh、antishutdown.enabled、antishutdown_off.sh、antishutdown.log | report/antishutdown.md；L0-09、L2-05 | 项目期防关机守卫：每 30 s touch /tmp/mp3playing，使 system_sleep_wakeup 的 MP3 门槛命中而永不睡/关机；项目结束须还原 |
| /userdata/rockchip-test/power_lost_test.sh（748 B，sha256 0756a764…） | L2-05 §…、L2-07 E-7061d60edc08、E-b28e65d12424 | 快照时已被替换为“小P 搜题代理自启钩子”：同一条 S99-auto-reboot source 行拉起 mitm_boot/mitm_watchdog/ssh_boot/antishutdown；原厂该位置本应是 rockchip-test/flash_test/power_lost_test.sh 的副本 |
| /userdisk/skip_re/skip_login.sh（433 B，live） | L2-07 E-b28e65d12424 | 项目期“备用层”钩子（mitm_boot、ssh_boot、antishutdown），由 S99_run_test_scripts 的后台执行槽拉起 |
| /userdisk/mitm_boot.sh、mitm_watchdog.sh、mitm_server.js、ssh/ssh_boot.sh、sshd、node | L2-04 E-394a18162f72、L2-05、L2-06 | 研究后装调试件，来自可写分区；不计原厂常驻进程 |
| live /tmp/mp3playing（0 B，root 0644） | X-06#7 E-04a5f9eacdba | 项目守卫正在生效的产物；原厂机制本身是 system_sleep_wakeup 的 MP3 门槛 |

- 说明：S99-auto-reboot / S99_run_test_scripts / S99collect_panic / S99crond / S99input-event-daemon 五个 init.d 脚本是**原厂文件**（sha256 见 X-06#4）；被它们引用的 /userdata、/userdisk 内容是项目/现场状态，二者分开计。【确证】

### 2.4 原厂脚本与 BSP/第三方脚本的区分

- 项目自研（Youdao 命名/板型判断/业务路径）：S99*、S49ntp→watch_ntpd.sh、check_user_space.sh、check_ota_*、check_updata_result、input-event-handle、system_power_off/sleep_wakeup/post_wakeup、safe_powerdown、len_onoff.sh、screen_onoff、freq_adj、en_swap.sh、S40network、S98usbdevice、bt_init.sh、wifi_start.sh、reconnect_saved_bt.sh、factory_reset/factory_clear/factory_and_clear、save_sys_cfg/load_sys_cfg、get_pcba_version、S99input-event-daemon、S99input-event-daemon 等。判据：脚本内出现板型表（RK3562_Orange_V0 等）、/oem/YoudaoDictPen、/userdata 业务路径、中文日志或“小P/词典笔”术语。【推断】基于内容特征，无 Git 历史
- BSP/第三方：busybox applet 链接（crond/crontab/syslogd/watchdog）、/usr/lib/pm-utils、/etc/network、/etc/usbmount、/usr/share/usbmount、rockchip-test、unixbench、perl 工具链、alsa 工具脚本等。【确证】路径与版权头/注释

## 3. 自动化总图

    [内核/热插拔] --uevent--> /sbin/mdev（S01写入 /proc/sys/kernel/hotplug；mdev -s 在 0.92 s）
        ├─ adb_mtp[0-9] --> usbdevice_action.sh --> S98usbdevice start/stop --> configfs(gadget) --> adbd(可选)/mtp-server
        ├─ input/event[0-9] --> input_rule.sh --> /dev/input/by-path/<name>（节点 0666）
        └─ bes2600 --> recovery_wifi_bt $ACTION --(ACTION!=change)--> 退出（no-op；udev 路径不生效）

    [定时]
        crond(busybox, root)
          ├─ */2 min --> check_user_space.sh --> df 阈值触发 rm_free/truncate（core/syslog/applog/CapData）
          └─ */1 min --> hwclock -w --> RTC
        watch_ntpd.sh（S49ntp，root）-- 480 s --> [无 ntpd 且(ping 0.pool.ntp.org 或 wlan0 无 IP)] --> ntpd -gq &
        syslogd -s 1200 -b 10 --> /userdata/syslog/messages(.0...9) + syslog.conf 6 路由（无 logrotate）

    [输入事件]
        input-event-daemon -v（S99 hook；root；配置 /data/cfg/input-event-daemon.conf bind 到 /etc）
          ├─ [Idle] 30s/60s/600s（出厂）或 570/600/1200 s（live）→ hal-screen / len_onoff.sh / freq_adj / system_sleep_wakeup
          ├─ reset → hal-screen reset; system_post_wakeup → 清 alarm / 杀 sleep 进程 / 恢复 WiFi-BT
          ├─ [Switches] RADIO:0 → ifconfig wlan0 down
          ├─ [Extend] gsensor → runGsorChger；[InputSh] lcdesd → runLcdEsd
          └─ reset_input-event（screen 状态文件触发）→ system_sleep_wakeup resume; send_event touch

    [S99 开机钩子]
        S99-auto-reboot（bash）── source /userdata/rockchip-test/{power_lost_test.sh, auto_reboot.sh}
        S99_run_test_scripts ── /userdisk/skip_re/skip_login.sh &
        S99collect_panic ── pstore panic 命中则拷 pstore；总是拷 /tmp/mountall* → /userdisk/corefile
        S99crond ── 写 2 行 crontab 并 crond &
        S99input-event-daemon ── 选模板→/data/cfg→bind→input-event-handle init→(runGsorChger)→input-event-daemon -v

    [OTA]
        ubus yd_ota_mgr.control（chk_ver 等；启动期实测 4 次 checkVersion）→ ota_mgr → ADUPS(HTTP:80)
        libyddal_adapter_core.so --shell模板--> check_ota_space <size> /userdisk（空间不足删 /userdata 或 /backup/*.img）
        system_sleep_wakeup / system_power_off --读 ota_shm_data[9]--> 阻止休眠/关机
        check_ota_version / check_updata_result（未见调用者；后者含未定义变量→可重启 recovery）

    [工厂/配置/测试]
        libyddal_adapter_core.so “user click factory_reset / factory_and_clear” → factory_reset / factory_and_clear
        factory_clear（直接调用）→ --wipe_all + reboot recovery
        save_sys_cfg/load_sys_cfg ← hal-base 串；sys_config.conf 被 input-event-handle / sleep / S40network 等消费
        remount_diskpart（debug.cfg remount_rw=1）→ 重挂 /、/oem rw
        /rockchip-test/rockchip_test.sh（手动 15 项）+ auto_aging_test/kill_test/reboot_test/wakeuptest/stressapptest（手动）

    [登录 shell / 网络钩子]
        /etc/profile → /etc/profile.d/*.sh（7）：ADBD_SHELL、ADB_TCP_PORT=5555、SN/SLOT、ALSA_LIB_*、GST_*、umask、XDG
        S40network --> /sbin/ifup -a --> if-pre-up.d/wait_iface、nfs_check（interfaces 仅 lo）

## 4. 触发→脚本→动作 全矩阵

> 列定义：**触发条件** 指内核/时间/文件/网络/调用方事件；**输入可控性** 指哪些输入来自可写面、网络或用户，并注明可信边界；**风险** 为防御性设计缺口（不含利用步骤）。逐行完整版与更多源码行号见 X-06#2（E-133cbd347390）。

### 4.1 A. 热插拔与设备节点（mdev）

| # | 触发条件 | 脚本 / 位置（sha12） | 动作 | 权限 | 输入可控性 | 风险（防御性分析与置信） |
|---|---|---|---|---|---|---|
| A1 | 内核 mdev 事件：节点名匹配 adb_mtp[0-9]（add/remove） | /etc/mdev.conf → usbdevice_action.sh（27e2aa0b70fd）→ S98usbdevice | add/空 → S98usbdevice start；remove → stop；ADB 等由 /tmp/.usb_config 决定 | root | $ACTION 来自内核；S98usbdevice 读 /tmp/.usb_config（/tmp 1777）或 /etc/init.d/.usb_config（默认仅 usb_mtp_en） | 【确证】规则与脚本；【推断】/tmp/.usb_config 世界可写 → 任何本地用户可加 usb_adb_en，下次设备事件以 root 启 adbd | 
| A2 | 输入设备 add：input/event[0-9] | mdev.conf(@) → input_rule.sh（32cc4829dab0） | 读 /sys/class/input/eventN/device/name（空格→-）→ ln -s /dev/input/by-path/<name>；规则 666 | root | 设备名由内核/硬件给出 | 【确证】规则；live /dev/input/event0..9 为 0666 → 【推断】任意本地用户可注入/读取输入事件（影响 root GUI/按键逻辑）；软链名路径穿越未验证 |
| A3 | bes2600 add/remove | mdev.conf(*) → recovery_wifi_bt（37cfd217aa82）；另有 udev 61-bes.rules（ACTION==change） | ACTION!=change → 写 kmsg 后 exit；ACTION==change 才 killall bes_recovery + start-stop-daemon 启动它 | root | $ACTION 来自 mdev/udev；计数文件 /userdata/syslog/recovery_wifi_bt.log | 【确证】dmesg 已见 add 被拒（name=bes2600 action=add do not match ×2，E-e196e9f29cec）；udevd 未运行 → change 路径不触发；bes_recovery 只是 WIFI/BT 重启（可用性） |
| A4 | udev 规则组（usbmount/61-usbdevice/61-partition-init/88-camera/99-permissions/90-pulseaudio） | 31 个 .rules（/usr/lib 30 + /etc 1） | 若 udevd 运行：usbmount 挂载/卸载 + 软链钩子；/usr/bin/usbdevice；by-name 软链；相机软链；权限；pulseaudio | root（若运行） | 设备属性/文件系统标签（插入介质可影响） | 【确证】ps 无 udevd、S10udev 不在 init.d 且无调用者 → 规则休眠；【推断】当前无影响；若启用，usbmount 钩子只做 sanitize 后的软链 |

### 4.2 B. 定时、时间与日志

| # | 触发条件 | 脚本 / 位置（sha12） | 动作 | 权限 | 输入可控性 | 风险（防御性分析与置信） |
|---|---|---|---|---|---|---|
| B1 | 开机 rcS → S99crond | S99crond（a1daf6cae717）→ busybox crontab/crond | mkdir /var/spool/cron/crontabs；向 /tmp/crontab_file 追加 2 行；crontab；crond & | root | 无外部输入；/var/spool → ../tmp（live） | 【确证】2 行 crontab live 一致；【推断】可预测 /tmp 路径 + 追加：若本地用户先于 root 预建可写文件/软链可带入额外任务（/tmp 为开机新 tmpfs，窗口约前 5 s，需已有非 root 代码执行）；live 文件 root 0644、crontab 0600 |
| B2 | cron 每 2 分钟 | check_user_space.sh（ffc6216a1411）→ rm_free.sh | df 看 userdata：>90%（Dictpen2.0 为 50%）→ 删旧 core、kernel_panic*、截断旧 applog、删 CapData；仍超 → all 清空 | root | df 输出、get_pcba_version、目录内容 | 【确证】原文；【推断】每 2 分钟周期性删/截断取证与用户日志；rm_free 截断被打开已删文件的 fd → 可破坏在写日志；路径/阈值硬编码 |
| B3 | cron 每 1 分钟 | /sbin/hwclock -w（busybox 链接） | 系统时钟写回 RTC | root | 系统时间 | 【确证】crontab 行；【推断】无漂移/合理性检查，NTP 步进或手动改时立即覆盖 RTC |
| B4 | S49ntp 常驻，每 480 s 一轮 | S49ntp → watch_ntpd.sh（5b90a0f3fa2c）→ /usr/sbin/ntpd（ELF） | 无 ntpd 且（ping 0.pool.ntp.org -c1 -W2 成功 或 wlan0 无 inet）→ ntpd -gq &（一次性） | root | 网络可达性、0.pool.ntp.org、wlan0 地址 | 【确证】原文+ps watch_ntpd；【未知】断网恢复；【推断】check_wlan0_ip 无 IP 时返回真 → 离线也会尝试校时；标准 NTP 无鉴权，非常驻 ntpd |
| B5 | syslogd 写入 | S22syslogd → syslogd -s 1200 -b 10 -O /userdata/syslog/messages + /etc/syslog.conf | >1200 KB 轮转、保留 10 份（messages.0–.9）；6 路由：cron→cron.log；local1→applog/UserAction.log；local2→applog/OfflineRM.log；local7→applog/YD_PEN_APP.log；user.alert/kern.alert→syslog/rk817_battery.log | root | 各进程写入量、用户操作触发的 local1/local7 | 【确证】参数与路由；无 logrotate；【推断】凭据/敏感信息可能随日志落 /userdata（0644 可读）；只按大小轮转、无总量上限 |
| B6 | 开机 rcS → S99collect_panic | S99collect_panic（1233546e0bbf） | pstore console-ramoops-0 含 Call trace 或 panic → cp /sys/fs/pstore/* 到 /userdata/syslog/kernel_panic_<ts>；总是 mkdir /userdisk/corefile + cp /tmp/mountall* | root | pstore（上次内核崩溃）、/tmp/mountall* | 【确证】脚本+快照 corefile/mountall.log；【未知】panic 分支未触发；【推断】转存到 0644 /userdata/syslog 可能含内核内存残留；无大小上限 |
| B7 | 开机 rcS → S99-auto-reboot（bash） | S99-auto-reboot（ff627473ef7b） | /userdata/rockchip-test/power_lost_test.sh 存在 → source 之（后台）；auto_reboot.sh 存在 → source 并带 reboot_total_cnt 参数 | root（source 继承 bash） | /userdata 可写分区脚本内容 | 【确证】原文+快照；【推断】可写分区 root 代码执行槽（高危）；当前文件是项目期钩子（sha 0756a764…）→ 不计原厂面 |
| B8 | 开机 rcS → S99_run_test_scripts | S99_run_test_scripts（684bec501879） | /userdisk/skip_re/skip_login.sh 存在 → 后台执行；否则 exit 0 | root | /userdisk 可写分区脚本 | 【确证】原文+L2-07；live 文件为项目期钩子（433 B）→ 不计原厂面；槽位本身可持久化 root 执行 |
| B9 | 调用者未定位（运维辅助） | check_stop_input_deamon_times.sh（471b34d0b512）、tar_syslog（1967ddd2815f）、start_logging（c5bec4b877ec） | ① /tmp/stop_input_event_daemon 超过 1200 s → 删标志并 restart/发 USR2 给 input-event-daemon；② 用 vendor_storage SN 打包 /data/syslog/* 到 /data/save_syslog_$SN.tar；③ 设 snd_soc_rk817 dbg_level=1 并以 -s 1200 -b 10 启 syslogd/klogd | root（若调用） | ① /tmp 标志（1777）；② SN 与日志内容；③ 无 | 【确证】脚本；【未知】调用者；【推断】①任意本地用户可创建标志；②文件名含 SN、日志可含隐私；③与 S22/S23 重复启日志可能双写 |

### 4.3 C. 输入事件驱动的省电、休眠与关机

| # | 触发条件 | 脚本 / 位置（sha12） | 动作 | 权限 | 输入可控性 | 风险（防御性分析与置信） |
|---|---|---|---|---|---|---|
| C1 | input-event-daemon 空闲计时（[Idle]） | /etc/input-event-daemon.conf（bind 自 /data/cfg/input-event-daemon.conf；模板 Orange）→ input-event-daemon(bin) | 30s: hal-screen down；60s: len_onoff.sh off; hal-screen off; freq_adj low；600s: system_sleep_wakeup；reset: hal-screen reset; system_post_wakeup；另 [Switches] RADIO:0→ifconfig wlan0 down；[Extend] gsensor→runGsorChger；[InputSh] lcdesd→runLcdEsd | root | 配置文件在 /userdata（root 0644，root 级 app/JS 可写）；bright_time 经 input-event-handle 改写；/tmp/.screen_state 为 exlisten | 【确证】出厂模板 + live 570/600/1200；【推断】配置值即 root 命令串 → 配置被改即命令注入；/tmp 可写文件可触发 exlisten 事件 |
| C2 | input-event-daemon reset（有输入/唤醒） | system_post_wakeup（032ed2718445） | 读 /tmp/wait_for_sleep_flag、rtc wakealarm、/tmp/sys_post_wakeup 防重入；清 alarm、杀 system_sleep_wakeup、按板型恢复 WiFi/BT | root | /tmp/sys_post_wakeup、/tmp/wait_for_sleep_flag | 【确证】脚本；【推断】/tmp/sys_post_wakeup 被预建时直接 already run 退出 → 唤醒后 WiFi/BT 未恢复；板型分支未实跑 |
| C3 | 空闲 600 s（出厂）/1200 s（live）→ system_sleep_wakeup | system_sleep_wakeup（80faafd749b8，719 行） | 去掉其它同名进程；五门槛：OTA 标志（ota_shm_data 偏移 9）、/tmp/mp3playing、充电中、通话、miniapp 下载；任一命中 → 每 60 s 轮询不睡；否则 dev_suspend → system_sleep（Orange: +10800 s wakealarm；echo mem > /sys/power/state；唤醒后按 RTC/电量处理） | root | ota_shm_data（0644，/userdata rw）、/tmp/mp3playing（1777）、电池 sysfs、sys_config.conf | 【确证】脚本+项目期证据；【推断】/tmp/mp3playing 可被任意本地用户 touch → 永不睡/关机（项目守卫正是如此）；OTA 单字节无格式/属主校验；ps 按名杀同名 → 并发互杀；【未知】低电量/RTC 实跑 |
| C4 | 部分板型 [Idle] 600 s → system_power_off | system_power_off（0d983cb81c0d，174 行） | 同五门槛；无阻塞 → poweroff（Hermes/Y06 等先等 10 s app RTC alarm，有则 mem，否则 poweroff）；有阻塞 → 60 s 轮询；恢复空闲时 SIGUSR1 复位 input-event-daemon 计时 | root | 同 C3 | 【确证】脚本；Orange 本机 conf 不指向它；【推断】同 C3 的 /tmp 与 OTA 标志信任问题 |
| C5 | HAL 调用（libydhal_base/libydhal_devices 串） | safe_powerdown（7764e119b65b） | 可 no-delay（默认 2 s）；dmesg 命中 is_first_power_on = 1 → 存 dmesg 到 /userdata/syslog/meter_reset_<ts>/；killall -9 guardian_run；fuser -m /userdata 逐 PID kill -9（除自身）；sync；AC/USB online → reboot charge，否则 poweroff | root | dmesg、power_supply sysfs、fuser 输出 | 【确证】脚本；【未知】调用条件；【推断】一次调用可致全部 guardian 服务与占用 /userdata 进程中断 |
| C6 | 手动/测试（pm-utils 钩子） | /usr/lib/pm-utils/sleep.d/03wifibt、pm-action、pm-powersave、pm-is-supported | pm-suspend 时 hciconfig hci0 down; ifconfig wlan0 down；resume 时 ifconfig wlan0 up; bt_init.sh &（kilall 拼写错误） | root（若运行） | pm-utils 配置 | 【确证】脚本+全树 grep 无自动调用（仅 rockchip-test 的 suspend_resume.sh 手动用 pm-suspend）；【推断】正常休眠直接写 /sys/power/state → 钩子休眠；kilall 拼写错误不生效 |

### 4.4 D. 网络、蓝牙与 USB

| # | 触发条件 | 脚本 / 位置（sha12） | 动作 | 权限 | 输入可控性 | 风险（防御性分析与置信） |
|---|---|---|---|---|---|---|
| D1 | S01systeminit 启动时后台调用 | S40network（f7d392bda643） | insmod rfkill/rfkill-rk/cfg80211/libarc4/mac80211；读电池 capacity/status；rm /data/cfg/bes2600_factory.txt；dd if=/dev/mmcblk0p3 skip=20000 count=600 → /data/cfg/bes2600_factory.txt；按电量/充电与 bes2600_dpd_time（604800 s）选 bes2600.ko 或 no_dpd=1；ifup -a | root | /data/cfg/bes2600_dpd_time（/userdata 可写）、电池 sysfs、mmcblk0p3 原始块 | 【确证】脚本；【未知】600 B 内容；【推断】把分区原始校准数据落盘 0644 → 校准数据暴露面；时间戳被改可切驱动加载参数（可用性） |
| D2 | 调用者未定位（参数 SSID/PWD） | wifi_start.sh（a738c47b5460） | cp /etc/wpa_supplicant.conf /tmp/；sed -i 替换 SSID/PASSWORD；killall wpa_supplicant；sleep 1；wpa_supplicant -B -i wlan0 -c /tmp/wpa_supplicant.conf | root（若经 console_run） | SSID/PWD 参数（UI/扫描/网络） | 【确证】脚本；【未知】调用者；【推断】echo 把 WiFi 口令打到 stdout（可能进日志）；SSID/PWD 未转义进 sed 替换串（/ 或 & 破坏/注入）；/tmp 可预测配置 |
| D3 | runBluez / system_post_wakeup / 03wifibt / recovery / bes_recovery 调用 | bt_init.sh（361e516879f9） | 按板型分发：bes 写 /dev/bes2600（BT_ON/BT_SLEEP/BT_WAKEUP/BT_OFF）并 hciattach -s 1500000 /dev/ttyS1 bes；rtl 写 rfkill、insmod hci_uart.ko、rtk_hciattach；结束 ubus send attach | root | /dev/bes2600（live 0666）、板型、/dev/ttyS1 | 【确证】脚本+live 权限；【推断】0666 控制节点 → 任何本地用户可发 BT/WiFi 控制命令（中断无线）；bt_init killall -9 hciattach |
| D4 | 调用者未定位 | reconnect_saved_bt.sh（7b1d6f7a5047） | sys_config 的 ble=client 且 bt_addr 非空 → sleep 12；rkbtsource scan；命中 bt_addr → rkbtsource connect | root（若调用） | sys_config.conf 的 ble/bt_addr（/userdata 可写 0644） | 【确证】脚本；【未知】调用者；【推断】配置被 root 级 app 改写可回连到指定 BT 设备（需广播配合） |
| D5 | JS setAdbEnable → youdao_set_adb → S98usbdevice restart；或 mdev adb_mtp 事件 | S98usbdevice（0aa48d4d975c）、usbconfig（9c06be89a79e） | 读 /tmp/.usb_config（无则复制 /etc/init.d/.usb_config）；按 usb_*_en 建 configfs：ffs.adb → functionfs(uid=2000,gid=2000) + start adbd；mtp → mtp-server；ums 可 dd/mkfs /userdata/ums_shared.img；uvc/uac/hid/rndis/acm；绑定 UDC；stop 写 none 到 UDC 并 kill adbd/mtp-server | root | /tmp/.usb_config（1777）、/etc/init.d/.usb_config（默认 usb_mtp_en）、ums_block 等参数 | 【确证】脚本；【推断】默认生产仅 MTP；/tmp/.usb_config 世界可写 → 任何本地用户可加 usb_adb_en，下次触发以 root 起 adbd；ADB 开启即 root shell（L8-04）；usbconfig 调用的 /etc/init.d/S98usbdevice 路径不存在 |
| D6 | 调用者未定位（ADB 辅助） | adbd_auth.sh（43b3ac9ced57）、sshd_sevice（024c04ad8a2b）、dropbear_service（248140e763de） | adbd_auth：/tmp/.adb_auth_verified 不存在 → 最多 3 次读口令与硬编码 MD5 比较，成功即 touch 标志；sshd_sevice：按板型起 dropbear 或 /usr/sbin/sshd，stop killall sshd | root（若调用） | /tmp/.adb_auth_verified（可伪造）、交互输入 | 【确证】脚本；【未知】实际调用；【推断】标志存在即放行；口令验证哈希属凭据材料（L8-03，已登记）；sshd_service 无开机调用，ADB 路径可能重启它 → root ssh |

### 4.5 E. OTA 自动检查与空间清理

| # | 触发条件 | 脚本 / 位置（sha12） | 动作 | 权限 | 输入可控性 | 风险（防御性分析与置信） |
|---|---|---|---|---|---|---|
| E1 | 启动后/业务经 ubus 发送 chk_ver 等动作 | runOtaMgr(guardian) → ota_mgr；实测启动日志 1×register + 4×checkVersion | chk_ver 线程取版本 → ADUPS register/checkVersion（明文 HTTP:80）；无新版本 status 0；有新版本写 ota_shm_data 并回 status 2 | root | 网络响应、/tmp/UpdateInfo、/Version、env CHK_URL | 【确证】E-a610b1a9c44b、E-e37d50ce8648；【未知】始发客户端；【推断】无 cron/init shell OTA 检查；自动性由上层 ubus 发起（启动期 4 次/约 1 分钟）；明文+MD5-only+无签名（X-02 R1/R2） |
| E2 | OTA 下载前 libyddal_adapter_core.so 调 check_ota_space | check_ota_space（d4dec1f3c313） | 参数 size/path；df 剩余 + du(/userdisk/update_ota.img*) 与 size+23 MiB 比较；不足且 path=/userdata → 删 /userdata 下除 DictPenData/cfg/bin/recovery/version_ota/update_ota.img 之外的全部条目 + CapData/*；path=/backup → remount rw、rm /backup/*.img、remount ro；其它 → 仅报失败 | root | size/path 参数（适配器）、df/du、目录内容 | 【确证】脚本+串引用；【未知】真实流程是否触发；【推断】宽口径 rm -rf（会删 applog/syslog/corefile 等）；仅精确等于 /userdata 或 /backup 才删，无来源/上限校验 |
| E3 | 调用者未定位（旧检查脚本） | check_ota_version（1db2c6919897）、check_updata_result（46951ac1bad3） | 前者：get_img_info 版本/空间检查（读旧 /userdata/swap/swap.file）；不足则 rm -rf 4 类目录并 ls /userdata/*.img 后 xargs rm -f（排除当前包）；写 /userdata/update_rst.txt。后者：失败则 rm /userdata/update_*.img、追加失败日志，条件含未定义变量 $ota_download_success → 可能 reboot recovery | root（若调用） | ota_package 路径、get_img_info、/userdata/update_rst.txt、version_ota | 【确证】脚本+L1-04；【未知】调用者；【推断】未加引号的 xargs rm + 通配风险；swap 路径漂移导致空间误判；未定义变量使失败即可重启 recovery |
| E4 | 空闲休眠/关机门槛读取 OTA 状态 | system_sleep_wakeup / system_power_off 的 check_ota_status | hexdump -s 9 -n 1 /data/cfg/ota_shm_data；非 0 → OTA_download=working → 阻止休眠/关机并 60 s 轮询 | root | /data/cfg/ota_shm_data（0644，/userdata rw） | 【确证】脚本+L8-04；【推断】单字节决定是否永不睡/关机，无属主/格式校验；任何能写 /userdata 的进程可设置（L8-04 UPD-4） |

### 4.6 F. S99 钩子、工厂/配置与登录环境

| # | 触发条件 | 脚本 / 位置（sha12） | 动作 | 权限 | 输入可控性 | 风险（防御性分析与置信） |
|---|---|---|---|---|---|---|
| F1 | 开机 rcS → S99input-event-daemon | S99input-event-daemon（d85093772603）→ get_pcba_version、input-event-handle、runGsorChger | 按 pcba 选 /etc/input-event-daemon_<board>.conf → cp /data/cfg/input-event-daemon.conf；建 gsensor 软链；bind mount 到 /etc；input-event-handle init；(按板型 runGsorChger)；input-event-daemon -v | root | get_pcba_version 来自 GPIO/ADC/DT；模板只读 | 【确证】脚本+L2-01/L0-09；【推断】配置权威副本放可写 /userdata 并 bind 到 /etc → root 命令表可被 root 级 app 改写；本机 Orange 分支实测生效 |
| F2 | S99 hook init；或 HAL/JS 调 input-event-handle set <秒>（libydhal_devices 串 set %d） | input-event-handle（1136b3415a98） | 读 sys_config bright_time 与配置中 hal-screen off 比较；不同则 down=sec-30、off=sec、sleep=sec+600（Y07 为 +3）；sed -i 改写 /tmp/input-event-daemon.conf → 写回 /etc（bind /data/cfg）；sys_config bright_time；SIGUSR1 通知 daemon | root | bright_time（sys_config.conf，可经 save_sys_cfg 写入；HAL 入口为整数） | 【确证】脚本+hal 串；【推断】未校验 shell 变量拼 sed c 命令与 expr 算术（非整数/换行/sed 特殊字符可致配置变形或注入；当前 HAL 为 %d）；阈值直接改变休眠时间 |
| F3 | 用户点击（adapter_core 串：user click factory_reset / factory_and_clear） | factory_reset（2ccd1bebf82b）、factory_and_clear（b04bee138bff） | reset：删 .testOptionsOn、两处 mockLogin、两处 env.json；sed preferences device_provisioned=false。and_clear：多轮 find+rm -rf 清 /userdisk/miniapp 与 secondary 目录（保留名字含 data/userdata 的）、清 pkg 下 data 内容、清 /userdisk 根下除 lost+found/uresource/miniapp/secondary 外的目录、再删 5 个文件；sed provisioned=false；sync；日志 /userdisk/factory_and_clear.log | root | 无参数；文件树/目录名（用户数据） | 【确证】脚本+串+L2-07；【推断】无二次确认；and_clear 的 grep -v data 过滤过宽（所有名字含 data 的目录被保留）；rm -rf 范围大；日志留在根保留 |
| F4 | 直接调用/工厂流程（无文本调用者） | factory_clear（68e115b50544） | rm -rf /userdisk/Favorite；echo -n --wipe_all > /userdata/recovery/command；sync；sleep 2；reboot recovery | root | 无 | 【确证】脚本；【未知】调用点；【推断】一键清 /userdisk 并进 recovery 全清，无确认 |
| F5 | 交互式 shell 手动 | /rockchip-test/rockchip_test.sh（菜单 15 项）+ auto_reboot.sh、power_lost_test.sh、flash_stress_test.sh、suspend_resume.sh 等 | reboot/dd 2 MiB 写、io -4 写寄存器、stressapptest 48h 等；auto_reboot 计数 /userdata/rockchip-test/reboot_cnt，满额或 off 时自删脚本与计数 | root | 菜单输入（需串口/调试 shell） | 【确证】L2-07 + E-2c0184aa475d；无 init/脚本调用者；多项依赖缺失二进制（glmark2/chromium/npu 路径）；自动重启测试为可写分区持久化循环 |
| F6 | 手动 | auto_aging_test.sh、kill_test.sh、reboot_test.sh、wakeuptest.sh、stressapptest_test.sh | 老化写 /rk/<ts>/ + send_event；kill_test 循环 killall -9 YoudaoDictPen；reboot_test 需 pass_key_info，OCR 命中后 reboot；wakeuptest +1800 wakealarm 循环；stressapptest DDR 48h | root | 参数/按键事件（本地） | 【确证】脚本原文；【未知】是否产线使用；【推断】可反复 reboot、kill 业务、写 /userdata 日志；reboot_test 无参不运行 |
| F7 | HAL/配置写入（hal-base 串引用） | save_sys_cfg（ab3aeef793f3）、load_sys_cfg（196b04b9aaab） | save：sys_config.conf 无则写 key=value，有同名键则 sed -i 替换整行，否则 append；sync；load：grep+awk 输出值 | root | cfg_item/cfg_value（来自调用方/业务配置） | 【确证】脚本+串+L8-02；【推断】cfg_value 未转义拼进 sed 替换串（/、&、反斜杠、换行可破坏/注入）；cfg_item 进正则；该配置被 input-event-handle、system_sleep_wakeup、S40network、reconnect_saved_bt 等 root 脚本消费 → 二次影响 |
| F8 | 调用者未定位 | remount_diskpart（02235eef6dd7） | 仅当 /data/cfg/debug.cfg 的 remount_rw=1 时，把 / 与 /oem remount 为 rw 或 ro | root（若调用） | /data/cfg/debug.cfg（/userdata 可写 0644；快照值 0） | 【确证】脚本+快照值 0；【推断】remount_rw=1 后只读根变可写 → /etc/mdev.conf(0666)、/etc/profile.d、/etc/init.d 等 root 执行面可被本地用户改写；0 文本调用者 |
| F9 | 登录 shell（rcS source；控制台 -/bin/login；adb/ssh shell） | /etc/profile → /etc/profile.d/*.sh（7 个） | adbd_shell：ADBD_SHELL=/bin/sh；adbd_tcp_port：ADB_TCP_PORT=5555；bootenv：从 /proc/cmdline 取 serialno→SN、slot_suffix→SLOT，并跑 get_pcba_version 设 ALSA_LIB_ADD_GAIN / IS_DMIC；gst.sh 一批 GST_*；lang/umask(022)/xdg | 登录 shell 用户（root shell 继承全部） | /proc/cmdline；profile.d 在只读根 | 【确证】原文；【推断】每个登录 shell 都执行 get_pcba_version（会 export GPIO 111/112）并读取 SN；SN/SLOT 暴露给 root shell 环境；无凭据值 |
| F10 | S40network start 末尾 /sbin/ifup -a | if-pre-up.d/wait_iface、nfs_check | ifup 对配置 iface 调钩子：IF_WAIT_DELAY 存在则等 /sys/class/net/$IFACE；nfs_check 在 NFS root 时跳过该 iface | root | /etc/network/interfaces（仅 lo）、环境变量 | 【确证】原文+interfaces；【推断】仅 lo 且 dhcpcd 用 -f 自管 → 未观测到实际触发 |

### 4.7 S99* 与自动化的关系补充

- 5 个 S99* 的执行顺序（rcS 字典序）：S99-auto-reboot → S99_run_test_scripts → S99collect_panic → S99crond → S99input-event-daemon；crond 实测约 5.31 s、input-event-daemon 约 5.55 s 启动。【确证】（E-f6672f6800a4、E-394a18162f72）
- S99-auto-reboot 的 stop 只 echo，不杀被 source 的后台进程；S99_run_test_scripts 的 stop 仅 killall skip_login.sh；rcS/rcK 不检查退出码（承 L2-01）。【确证】
- S99crond 的 start 用 >> 追加 /tmp/crontab_file；同一开机周期内重复 start 会累积重复行（首次开机 /tmp 为空无影响）。【推断】（L2-01 同结论）

## 5. 权限与身份

| 对象 | 事实 | 证据 / 置信 |
|---|---|---|
| init 之外脚本的权限位 | 本桶 scoped 234 个 shebang 脚本中：非 rockchip-test/opt 的厂商脚本绝大多数 0755 root:root；/etc/profile.d/*.sh、/etc/mdev.conf、/etc/syslog.conf、/etc/input-event-daemon*.conf、/etc/init.d/.usb_config 为 0644；/etc/mdev.conf 与 /dev 节点按规则 0666 | 【确证】X-06#1、#3、#7 |
| 执行身份 | 上述自动化无降权包装：crond、watch_ntpd、input-event-daemon、S40network、S99*、system_power_*、bt_init、factory_* 均以 root（uid 0）运行；仅 dhcpcd 代理为 uid 1001、dbus 为 1000（承 L2-06） | 【确证】E-394a18162f72、X-06#7 |
| root 进程比例 | 既有单次采样：172 个任务中 168 个 uid=0、CapEff/CapBnd=000001ffffffffff（numbers l2_06_tasks_uid0=168 等）；本桶 live 的 crond/watch_ntpd/input-event-daemon 均 root | 【确证】E-9262b1a16001、X-06#7 |
| 世界可写面 | 根文件系统常规世界可写仅 2 条：/etc/mdev.conf(0666)、/tmp(1777)（numbers l8_01_live_rootfs_world_writable=2）；/dev/shm 0777；/userdata 49 条、/userdisk 根 10 条（项目期工作文件）；/etc/usbmount、/etc/network、/etc/profile.d、/etc/syslog.conf 均 root 只读 | 【确证】E-4f371c88d552（L8-01） |
| 世界读/写设备节点 | mdev 三条规则把匹配节点设为 0666；live 实测 /dev/input/event0..9（10 个）与 /dev/bes2600 均 crw-rw-rw-；adb_mtp[0-9] 规则同为 0666（live 无该节点未验证） | 【确证】X-06#3、#7 |
| /tmp 标志面 | live 存在 /tmp/UpdateInfo（51 B 0644 root）、/tmp/crontab_file（106 B 0644 root）、/tmp/mp3playing（0 B 0644 root，项目期产物）；/tmp/.usb_config、/tmp/stop_input_event_daemon 不存在；/tmp 无 noexec（L8-04）→ 任何本地用户可创建新文件/标志 | 【确证】X-06#7；【推断】对 /tmp 标志消费者的影响 |
| 只读根上的 0666 文件 | /etc/mdev.conf 0666 但 erofs ro → 运行期普通用户不可改；remount_diskpart（需 debug.cfg remount_rw=1）或 root 重挂后才可写 | 【确证】E-4f371c88d552、X-06#4（remount_diskpart）；【推断】风险条件 |
| crontab 权限 | /var/spool/cron/crontabs/root 0600 root:root（106 B，2 行）；/var/spool → ../tmp | 【确证】X-06#7、E-b596d2db6ca8 |
| watchdog 控制文件 | /sys/class/misc/watchdog/control 为 --w------- root；state 文件只读 | 【确证】X-06#7 |

## 6. 状态机与失败分支（init 之外）

| 机制 | 正常路径 | 失败/边界处理 | 观测 / 置信 |
|---|---|---|---|
| mdev 热插拔 | /proc/sys/kernel/hotplug=/sbin/mdev；add/remove 事件按 mdev.conf 调脚本 | malformed/不匹配事件无动作；脚本 exit 不影响 mdev；ACTION!=change 时 recovery_wifi_bt 直接退出 | 【确证】live hotplug 与规则、dmesg add 被拒 |
| udev（未启用） | 若 udevd 启动：rules 触发 usbmount/usbdevice/by-name/相机/权限 | 无 udevd 进程 → 规则永不执行；/usr/bin/S10udev 可手工启动但无人调用 | 【确证】ps 0、无 init.d 条目 |
| crond | 写 2 行 → crontab → crond &；每 1/2 分钟执行 | 重复 start → /tmp/crontab_file 追加重复行；stop → killall -9 crond 并删 crontabs；cron 任务失败无重试/告警（输出到 /dev/null） | 【确证】脚本；【推断】重复 start |
| watch_ntpd.sh | while true：ps 计数 ntpd；条件命中 → ntpd -gq & → sleep 480 | ntpd 已在跑 → 只打印；条件不命中 → 只打印后睡；ntpd -gq 失败无重试（下轮 480 s）；S49 stop 先杀 ntpd 再杀 watch_ntpd | 【确证】脚本；【未知】实网失败分支 |
| check_user_space.sh | df 使用率 >阈值 → 一轮清理 → 复查 → 仍超则 all 清理 | 低于阈值 → 什么都不做；df 输出无 userdata 行 → 变量为空，数值比较报错退出（本机有 userdata）；rm_free 对不存在路径静默 | 【确证】脚本；【推断】注释 |
| syslogd 轮转 | 写入 /userdata/syslog/messages；>1200 KB → 轮转 0..9 | 写满/空间不足无保护（依赖 B2 清理）；kill -HUP 重载配置未证 | 【确证】参数与实测 10 份；【未知】reload |
| input-event-daemon | 监听得事件与 /tmp/.screen_state；[Idle] 计时到期执行命令；reset 执行 reset 命令 | 配置解析失败/命令失败未观测；输入的 SIGUSR1 触发重载（input-event-handle 用） | 【确证】模板+live 570/600/1200；【未知】失败分支 |
| system_sleep_wakeup | 五门槛全空 → dev_suspend → system_sleep：清 alarm、设 +10800 s（Orange）、echo mem → 唤醒后按 rtc/电量/板型决定 | 任一门槛命中 → while true sleep 60 轮询（永不睡直到全空）；RTC 写失败重试 5 次并记 /userdata/syslog/sleep.log；soc 过低 → safepowerdown 0；自身并发 → pkill | 【确证】脚本尾与休眠分支摘录；【未知】实跑 |
| system_power_off | 五门槛全空 → poweroff（部分板型先等 app alarm，可能 mem）；有阻塞 → 60 s 轮询；空闲恢复 → SIGUSR1 并退出 | 起手用 ps 按脚本名杀其它实例；充电中永不走 poweroff | 【确证】脚本；【未知】Orange 不走它 |
| S99-auto-reboot | 文件存在则 bash 后台 source | 文件不存在 → 什么都不做；auto_reboot.sh 缺失 → 该分支跳过；stop 不杀后台进程 | 【确证】脚本+快照只存在 power_lost_test.sh 分支 |
| S99_run_test_scripts | 文件存在则后台执行 skip_login.sh | 不存在 → exit 0；stop 仅 killall skip_login.sh | 【确证】 |
| S99collect_panic | pstore 命中 panic/Call trace → 拷 pstore；总是拷 /tmp/mountall* | 无 panic → 只做 corefile + mountall 拷贝；[ -f /userdisk/corefile ] 对目录恒假 → rm -rf 分支是死代码；cp 失败不影响退出 | 【确证】脚本（L2-01 同结论） |
| check_ota_space | size+23 MiB 与可用空间比较 | path=/userdata → 删除后复查；/backup → remount 删 img 后复查；其它/仍不足 → 打印 insufficient failed（不删） | 【确证】脚本；【未知】调用 |
| check_updata_result | 失败日志命中 → 删 update_*.img、写失败日志；条件满足 → reboot recovery | 未定义变量 $ota_download_success 使 “version_ota 缺失 或 diff pkg” 即触发恢复；无失败行 → 无动作 | 【确证】脚本；【未知】调用 |
| factory_and_clear | 多轮 find+rm -rf → sed provisioned=false → sync | find 结果为空 → 循环不跑；grep -v data 过宽保留；sed 目标不存在 → 报错但脚本继续（无 set -e） | 【确证】脚本；【推断】 |
| save_sys_cfg | 不存在→写；有键→sed 替换；无键→append；sync | cfg_value 为空/含特殊字符 → 破坏或注入行；无锁，并发写有竞态（未测） | 【确证】脚本；【推断】 |
| watchdog | U-Boot 启动；S01 于 0.9125 s 写 stop → sysfs state=inactive | 若 S01 在 stop 之前失败，仅 U-Boot 已启动的看门狗仍在（超时 20 s）；无用户态喂狗 | 【确证】dmesg+sysfs；【未知】复位未测试 |

## 7. 依赖、socket 与容器

| 依赖 | 使用方 | 事实 / 置信 |
|---|---|---|
| /proc/sys/kernel/hotplug → /sbin/mdev | 内核热插拔 → mdev.conf 三条规则 | live 值为 /sbin/mdev；S01 写入并 mdev -s【确证】 |
| /dev/input/by-path/*、/tmp/.screen_state | input-event-daemon；input_rule.sh；input-event-handle | live 下 event0..9 0666；/tmp 可写【确证】X-06#7 |
| /dev/bes2600（0666）、/dev/ttyS1 | bt_init.sh、bes_recovery、D3；S40network 加载 bes2600.ko | live 存在且 0666【确证】 |
| /dev/mmcblk0p3（原始块） | S40network 读 600 B 到 /data/cfg/bes2600_factory.txt | 静态脚本；内容未知【确证】脚本 |
| ubus socket（/var/run/ubus/ubus.sock 0666，S01→ubusd） | bt_init.sh 的 ubus send；L2-01 的 S21mountall；HAL 的 OTA 通路 | L2-04 E-6e62260d3749 记录 socket 0666【确证】 |
| /sys/kernel/config（configfs）、/dev/usb-ffs/adb 等 | S98usbdevice（mount configfs、functionfs uid=2000,gid=2000） | 静态脚本；未触发【确证】脚本 |
| /var/spool → ../tmp | crond/crontab | live 软链；crontab 落在 /tmp【确证】X-06#7 |
| /sys/class/misc/watchdog/control、/sys/class/watchdog/watchdog0 | S01systeminit、HAL（stop 串） | live state=inactive/timeout=20/nowayout=0【确证】 |
| /sys/power/state、/sys/class/rtc/rtc0/wakealarm | system_sleep_wakeup、wakeuptest | 静态脚本；未实跑休眠【确证】脚本 |
| socket/容器 | 本桶范围（非 init 脚本/规则/配置）内未发现容器运行时（docker/containerd/runc）启动点或镜像；仅 ubus/dbus/input-event-daemon 自用 socket（承 L2-04） | 【确证】本桶证据范围无容器；【未知】系统其它路径 |

## 8. 运行态与日志核对（转引 + 本桶 live）

- **进程（快照单次开机 ps，E-394a18162f72）**：/sbin/syslogd -n -s 1200 -b 10 -l 7 -O /userdata/syslog/messages；/sbin/klogd -n；dhcpcd(main+3 proxy)；/bin/sh /usr/bin/watch_ntpd.sh；/usr/sbin/dnsmasq；crond；input-event-daemon -v；watchdogd 内核线程。**无 udevd、无 atd、无 /usr/sbin/watchdog、无 logrotate、无 ntpd 常驻**。【确证】
- **进程（本桶 live 17:27 CST）**：watch_ntpd.sh（PID 1055）、crond（1285）、input-event-daemon -v（1414），均 root。无 udevd/atd/ntpd/ntpd-mgr。pid 与上一周期不同，属不同开机。【确证】X-06#7
- **crontab**：live crontab -l 恰 2 行： */2 * * * * /usr/bin/check_user_space.sh > /dev/null 2>&1；*/1 * * * * /sbin/hwclock -w > /dev/null 2>&1；/var/spool/cron/crontabs/root 0600 106 B。【确证】X-06#7、E-b596d2db6ca8
- **mdev**：live /etc/mdev.conf 为 -rw-rw-rw-（0666）190 B；/proc/sys/kernel/hotplug=/sbin/mdev；dmesg 1.106899/1.311238 见 bes2600 add 被 recovery_wifi_bt 拒绝（ACTION!=change）。【确证】X-06#7、E-e196e9f29cec
- **watchdog**：live 与快照 sysfs：state=inactive、timeout=20、nowayout=0、control --w------- root；dmesg 0.912553 control_store: 603: stop（S01systeminit:617）；S21mountall.sh:523 的同命令被注释。【确证】X-06#6、#7、E-766c50d73416
- **日志轮转实测**：messages + messages.0…9 共 10 份（numbers l1_05_syslog_messages_rotations=10）；cron.log + .0/.1；messages 等文件在 /userdata/syslog（0644 root）。【确证】E-4f6f63ad910e（承 L1-05）
- **/userdata/syslog/recovery_wifi_bt.log**：作为 recovery 次数计数文件，脚本读写它为整数文本（未读取其 live 内容）。【确证】脚本原文；【未知】当前计数
- **/tmp 标志（live）**：/tmp/UpdateInfo（51 B root 0644）、/tmp/crontab_file（106 B root 0644）、/tmp/mp3playing（0 B root 0644，项目期守卫产物）；/tmp/.usb_config、/tmp/stop_input_event_daemon 不存在。【确证】X-06#7

## 9. 单一事实源对账与 Proposal

### 9.1 与 numbers.json 一致之项

- l8_02_scripts_shebang=268（全树口径，本桶引用，未改）；本桶 scoped 234 为另一口径（见 Proposal）。
- l2_01_initd_s_scripts=20；l2_07_s99_hooks=2（仅两条测试钩子，与 5 个 S99* 不冲突，本卡明确区分）。
- l1_05_syslog_messages_rotations=10（与 syslogd -b 10 / messages.0–.9 一致）。
- l0_09_idle_thresholds_s="570/600/1200"（live；出厂 Orange 30/60/600 为既有 note）；l0_09_orange_sleep_wakealarm_s=10800。
- l1_04_swap_file_bytes=536870912（en_swap.sh 未改，本卡只引用）；l2_04_guardian_run_instances=14（HAL/kill 面引用）。
- l8_01_live_rootfs_world_writable=2（/etc/mdev.conf、/tmp；本桶 live 复核 mdev.conf 0666 一致）。
- l2_07_ota_shm_bytes=8192、x_02_ota_shm_pkg_status_offset=9（本卡引用 OTA 门槛偏移 9）。
- 未发现与既有键数值矛盾的项；未改动任何单一事实源文件。

### 9.2 Proposal（均未落盘到 numbers.json / glossary / conflicts）

Proposal: numbers.json 新增 x06_scripts_shebang_scoped=234 — source evidence/X-06/01_script_catalog.txt；method usr/bin、usr/sbin、etc、opt/unixbench、rockchip-test 五处 find -size -200k + 首 2 字节 #! 计数（与全树 l8_02_scripts_shebang=268 口径不同）。
Proposal: numbers.json 新增 x06_s99_initd_scripts=5 — source evidence/X-06/01_script_catalog.txt；method /etc/init.d/S99* 计数（l2_07_s99_hooks=2 仅指两条测试钩子）。
Proposal: numbers.json 新增 x06_mdev_conf_rules=3 — source evidence/X-06/03_rules_configs.txt；method /etc/mdev.conf 非注释行计数。
Proposal: numbers.json 新增 x06_udev_rules_files=31 — source evidence/X-06/03_rules_configs.txt；method /usr/lib/udev/rules.d（30）+ /etc/udev/rules.d（1）的 *.rules 计数（当前 udevd 未运行）。
Proposal: numbers.json 新增 x06_watch_ntpd_interval_s=480 — source evidence/X-06/04_script_excerpts.txt；method watch_ntpd.sh WATCH_SECONDS 直读。
Proposal: numbers.json 新增 x06_syslog_rotate_size_kib=1200 — source evidence/X-06/04_script_excerpts.txt；method S22syslogd 的 SYSLOGD_ARGS -s 1200（备份数 10 取既有 l1_05_syslog_messages_rotations）。
Proposal: numbers.json 新增 x06_check_user_space_cron_s=120 — source evidence/X-06/07_live_probe.txt；method crontab -l 的 */2 分钟两段。
Proposal: conflicts.md 新增一条（类型：机制/路径漂移，open）— /usr/bin/check_ota_version 第 39–41、66–68 行读 /userdata/swap/swap.file，而 en_swap.sh 与运行态 /proc/swaps 的 swap 在 /userdisk/swap/swap.file（承 L1-04 已登记观察；本桶复核脚本原文一致，是否需并入 L1-04 既有条由整合编辑裁定）。evidence: X-06#4、E-431214aff1d8。

## 10. 未解与覆盖说明（对应 front-matter unknowns）

1. **/userdisk、/userdata 内容未逐文件复核**：rootfs_x 为空目录；项目期判定引 L2-05/L2-07，未在本桶重做。
2. **S99 钩子的实际触发**：快照只有 /userdata/rockchip-test/power_lost_test.sh（且内容是项目期钩子）；auto_reboot.sh、skip_login.sh 在 rootfs 快照不可见，行为未运行观测。
3. **recovery_wifi_bt 的 change 路径**：mdev 的 add/remove 为 no-op；udev 61-bes 需 udevd，未运行；bes2600 驱动何时发出 change 未知。
4. **mdev.conf 0666 的实际可利用性**：只读根使其当前不可改；remount_rw=1 或 root 重挂后的影响未实验（不写设备）。
5. **at/atd、logrotate 缺失**：busybox applet 与盘上文件均 0；不排除其它命名服务，未全盘证明。
6. **watchdog**：feed_watchdog 调用方、是否会重新启动、实际复位均未知/未测。
7. **NTP**：480 s 轮询、断网/恢复、ntpd -gq 退出时序未实验。
8. **无调用者脚本**：wifi_start.sh、reconnect_saved_bt.sh、check_ota_version、check_updata_result、tar_syslog、start_logging、check_stop_input_deamon_times.sh、check_lost_found_dir.sh（后者为静态清点对象）在 rootfs 文本与已扫库串中 0 命中；可能由 miniapp JS 或人工调用。
9. **check_ota_space 实际触发**：只见 libyddal_adapter_core.so 串模板；真实 OTA 流程未触发。
10. **chk_ver 始发客户端**：启动期 4 次 checkVersion 的 ubus 请求方未定位。
11. **休眠/唤醒/关机分支**：未做静置或注入实验；低电量、RTC、Y07 等分支为静态。
12. **pm-utils、usbmount、ifup 钩子**：正常自动化未调用，属休眠代码。
13. **factory_reset 的按键入口**：活跃 [Keys] 无 factory_reset 映射（仅注释）；HAL/UI 调用点仅有 adapter_core 串证据。
14. **本桶无写入/无重放**：所有结论来自静态+只读 live；深度 II。

## 11. 防御性整改建议（只给方向，不含利用步骤）

1. **mdev 规则与节点权限**：把三条 mdev 规则的 666 收窄为 0600/0660 并限定属组；/etc/mdev.conf 改 0644；recovery_wifi_bt 的 ACTION 条件与 mdev 实际动作对齐（或在 mdev 路径直接不挂）。
2. **/etc/profile.d 与 ADB 环境**：移除 ADBD_SHELL/ADB_TCP_PORT 对全部登录 shell 的无条件导出，改由 adbd 服务显式配置；bootenv 的 SN 导出改为按需读取并避免写进 shell 环境。
3. **/tmp 状态文件**：/tmp/*.usb_config、/tmp/sys_post_wakeup、/tmp/mp3playing、/tmp/wait_for_sleep_flag、/tmp/stop_input_event_daemon、/tmp/crontab_file、/tmp/UpdateInfo 迁移到 root-only 目录（0700）并做属主/权限/内容校验；crontab 生成改用 mktemp + chmod 600。
4. **可写分区的 root 执行槽**：S99-auto-reboot / S99_run_test_scripts 改为固定只读路径或带签名校验；量产构建不要 source /userdata、/userdisk 下脚本。
5. **sed 拼接**：save_sys_cfg、wifi_start.sh、input-event-handle 对进入 sed/expr 的值做白名单/转义（整数校验、AWK 或 JSON 配置替代行编辑）。
6. **OTA shell 清理**：check_ota_space / check_ota_version 的 rm -rf 改为明确白名单与 dry-run 日志；修复 check_updata_result 未定义变量与 check_ota_version 的 swap 路径；check_ota_space 加参数校验。
7. **日志与敏感数据**：/userdata/syslog 与 applog 收紧为 0600；wifi_start.sh 不打印口令；tar_syslog 文件名去 SN；syslogd 总量上限与压缩归档。
8. **watchdog 策略**：明确是否启用硬件看门狗；如启用则由单一受管进程喂狗并记录；如不启用则移除 HAL 的 feed_watchdog 残留串/路径以减少误配。
9. **factory 清空**：factory_and_clear 的 find+grep -v 过滤改为白名单路径清单并加确认；factory_clear 的 --wipe_all 路径加二次校验；日志页避免留存敏感项。
10. **udev/pm-utils 残留**：量产镜像移除未用的 udev 规则、usbmount、pm-utils 与未调用脚本（或明确禁用），减少可被误启用的 root 钩子面。

## 12. 交叉引用

- L2-01 init体系与init.d脚本：24 项 init.d、S99 全文、rcS/rcK、bind mount 细节（E-2ede4d27d098、E-c51d9c4796c9、E-d935819986b2、E-b596d2db6ca8、E-cd4ebb14ab72）。
- L2-02 guardian_run守护模型 / L2-03 run星服务 / L2-04 常驻进程：14 个 guardian 实例、run* 入口（本卡只记其为调用方）、ps 来源（E-394a18162f72、E-f6672f6800a4）。
- L2-05 启动时序与自启：S99 钩子与项目期注入清单。
- L2-07 工厂测试调试模式：factory_*、/rockchip-test 15 项、S99 钩子条件（E-3b047b0a08a7、E-7061d60edc08、E-b28e65d12424、E-4848c1809c23）。
- L0-08 无线与蜂窝：S40network、bt_init、wifi_start、recovery_wifi_bt、61-bes 规则（E-75ea1b11791d、E-e196e9f29cec）。
- L0-09 电源与电池：input-event-daemon、system_power_off/sleep_wakeup/post_wakeup、safe_powerdown、input-event-handle（E-80faafd749b8、E-0d983cb81c0d、E-032ed2718445、E-7764e119b65b、E-1136b3415a98、E-23e61508525f）。
- L0-10 设备树与驱动映射：watchdog0 sysfs、misc 设备（E-766c50d73416、E-ef2b3df3bcaf）。
- L1-04 文件系统与挂载：en_swap.sh、swap 路径漂移（E-431214aff1d8、E-450635a13f1c）。
- L1-05 调试与日志接口：syslogd/klogd、start_logging、tar_syslog、adbd_auth、rockchip-test（E-4f6f63ad910e、E-333553a44e59、E-2c0184aa475d、E-9bb56432f999）。
- L8-01 权限模型审计 / L8-02 命令执行通道 / L8-04 攻击面矩阵 / L8-05 披露建议：世界可写面、save_sys_cfg 静态尖角、ADB 开启链、/tmp 标志（E-4f371c88d552、E-8a339af080ee、E-8be787067cbe）。
- X-02 OTA更新安装：ota_mgr 状态机、ADUPS 明文、check_ota_space 的父级调用面（E-e37d50ce8648、E-a610b1a9c44b）。
- X-01 用户数据与持久化：/userdata 文件（sys_config.conf、ota_shm_data、syslog）的 schema/权限面。
- C1 启动链到UI：S01systeminit 总装与 mdev/rcS 时序摘要。
- C4 更新与回滚：OTA 状态机与 shell 清理脚本摘要。
