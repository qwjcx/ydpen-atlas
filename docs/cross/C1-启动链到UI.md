---
id: C1
type: chapter
layer: cross
title: "启动链到 UI"
rubric: 跨层
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: "上电→U-Boot FIT/A-B→Linux 内核→erofs 根→BusyBox init→rcS→guardian_run/run*→miniapp→libfalcon/QuickJS→默认 app→主题/页面渲染上屏的跨层综述（W0–W9 卡片综合，静态 II）"
owner: w10
reviewer: ""
unknowns:
  - "U-Boot/ATF 无串口或持久日志：实际走 boot_fit 还是 boot_android、实际执行的 uboot_a/b 构建、ATF/TEE 版本均未直接观测"
  - "libfalcon 装载系统/应用 JSAPI 的 dlopen→dlsym→模块 init 无毫秒级日志；失败回退路径未知"
  - "开机首个可见 app 的 appid 未在 dmesg/ps 中记录；由 PrimaryStartup 符号与 PackageList 推定为桌面"
  - "themeName 的实际取值、存储来源与各 app 主题选择布尔式未反编译/未运行验证"
  - "Vue render 到 DRM 上屏的帧时序、首帧时间与 GPU 合成未运行验证"
  - "A/B 切槽与 recovery 回退、miniapp 崩溃守卫、guardian_run 故障恢复均未做故障注入"
updated_at: 2026-12-16
---

# C1 · 启动链到 UI（跨层综合章）

> 范围：从设备上电到小程序首屏的完整纵向链路。综合 W0–W9 的既有部件卡，不新增实验、不替代部件卡；每条关键主张回指卡片编号或可全局解析的 `E-<sha256[:12]>`。
> 深度：**II（静态综合）**。运行态证据是各桶已记录的只读快照/日志（2026-12-15 快照与随后只读复探），本章未做重启、切槽、故障注入或抓帧；凡跨卡推论均标【推断】，无证据处标【未知】。
> 时间口径：`printk` 轴（dmesg 行首 `[ t ]`）与 `tick` 轴（`/proc/<pid>/stat` starttime ÷ 100）相差约 0.279 s（dmesg 偏晚，C-022）；本章表格分列两轴，跨轴换算一律注明。

## 0. 一页速览

1. **活动槽是 _a，内核到用户态的可观测跨度约 0.64 s。** cmdline 含 `androidboot.slot_suffix=_a root=/dev/mmcblk0p9`（8 个 token）；erofs 根在 0.770671 s 挂载，0.784806 s 执行 `/sbin/init`；到 `bootComplete`（3.776003 s）的 printk 轴跨度为 3.627 s，但不含上电到内核首行 0.148659 s 之前的 BootROM/U-Boot 时间。【确证】（L1-01 E-e9f33f0d473b；L1-02 E-940e0188401d；L2-05 E-18e5907daf66）
2. **A/B 槽静态完整、回退只到字符串级。** boot_a 与 boot_b 逐字节相同、system_a 与 system_b 哈希相同，uboot_a 与 uboot_b 是两次不同构建；misc 的 32 B `AvbABData` 为 A 槽 priority=15/tries=3、B 槽 14/3、两槽 successful_boot=0，CRC 自洽。U-Boot `bootcmd` 的 `boot_fit → boot_android → 减 tries → reset | reboot_recovery` 仅由字符串/反汇编还原，本次实际路径未知。【确证】字节/哈希；【未知】实际执行分支（L1-01 E-4e498d68942e、E-9b962e6f78b7；L1-03 E-b805c80635ae、E-f6c3f2e1e6af、E-a8ec68bd35aa）
3. **用户态入口是 BusyBox init，不是 systemd。** `/etc/inittab` 10 条有效行（6 sysinit + 1 respawn + 3 shutdown），唯一 S 脚本调度器是 `rcS`；按 shell 通配字节序执行 **20 个 S 脚本**（2 个 `.sh` 子 shell source，18 个 `$i start`），不检查返回码、失败不中止。第一个 S 脚本 `S01DisableDebugUart` 即用 `devmem` 关闭调试 UART。【确证】（L2-01 E-c51d9c4796c9、E-cd4ebb14ab72；L1-05 E-82852737125c）
4. **应用启动嵌在 rcS 的第 2 个脚本里，rcS 与 app 启动交错。** `S01systeminit` 先起 ubusd（tick 0.65 s）、`guardian_run /usr/bin/runDictPen`（0.68 s）从而拉起 miniapp（0.76 s），随后原地轮询 `/tmp/MiniappCreateFinishFlag == Finish`（0.2 s/轮，上限约 18 s）；dmesg 在 1.999528 s 记录 `start miniapp over`，S01 才继续起 sysconfig-manager/SoundPlayer（tick 2.02 s）等，rcS 随后才跑到 S10/S20/S21 等后续脚本。【确证】（L2-05 E-3943acfa7123、E-ff4bce163d39；L2-01 E-f6672f6800a4）
5. **守护层只有 guardian_run，14 个实例 = 13 个 run* 壳 + ubusd。** 它是 `fork→execvp→wait→(条件 sleep 1)→execvp 自重载` 的无策略外壳，无退避、无上限；实际业务进程挂在 run* shell 之下（PPID=shell）。被管命令退出后约 1 s 重建；`runDictPen` 另有静态崩溃守卫：15 s 窗口内计数 >5 且 `SLOT != _r` 时 `update_engine --misc=clear; reboot`（未实测）。【确证】静态/ps（L2-02 E-87cbe10e2135、E-8670ca50a8d4；L2-03 E-c6f2321d74a6、E-805439e713c2）
6. **运行时栈：miniapp（6,032 B）→ libfalcon（10,559,696 B）→ libquickjs（952,192 B，QuickJS 2020-07-05）→ JSAPI/QuickJS 字节码。** libfalcon 以 DT_NEEDED 依赖 libquickjs（导入 90 个 QuickJS 符号，属外部依赖而非内嵌，C-025）；系统 JSAPI 由 `custom_init_jsapis` 装载（core 17 个模块 init、secondary 12 个模块 init + `SecondaryStartupReady`）；另注册 13 个 jq C 模块（fs/path/zip/sqlite3/util/http/storage/crypto/miniapp/wpa/network/net/process）。装载时刻无日志。【确证】结构；【未知】时序（L3-01 E-ae039abc78b4、E-98367f90284b；L3-02 E-e65d3c6a9708；L4-01 E-7664d9f0eac0；L4-02 E-e4202cda6291；L4-04 E-01f38f5a1ac5）
7. **默认可见 app 推定为「桌面」8080222437664451。** dmesg 应用里程碑依次为 `primaryStartup->startup`（1.934990 s）→ `startup==preload==start` → preload finish（3.655820 s）→ `startup==home==start`（3.658934 s）→ home finish（3.772368 s）→ `bootComplete`（3.776003 s）；libfalcon 有 `PrimaryStartup::{launchHomeApp,launchPreloadApp,…}` 与 `falcon::launchHome` 调用 `FalconStack::startApp`，primary PackageList 列「桌面」「查词翻译」两项。启动 appid 未入日志，故为【推断】（L4-05 E-502a78c3824d；L2-05 E-18e5907daf66；L6-08 E-aaad066e5266；L5-00 E-e5199295fe31）
8. **页面与主题：526 条页面路由、2,164 个 js.bin；主题入口为 JSGlobalProxy.themeName（下游有同名 YSettingManagerModule::themeName，调用边【推断】）。** 页面入口壳按 themeName 选择多套实现（如拍照朗读 detail/history 三套、历史记录 Apollo/DictPen 两套、听写四套）；选择布尔式未反编译。渲染为 Vue 2 `render` → JQuick → greenui/Skia 原生 View；miniapp 是 DRM master，持 2 个 480×960 AR24 帧缓冲（各 1,843,200 B），VOP 480x960p60 dclk 31,264,000 Hz，DSI 2 lane×420 Mbps，无 fbdev。`bootComplete` 时系统服务尚未全部就绪（syslogd tick 4.40 s，蓝牙栈 7.07–7.54 s）。【确证】静态/运行快照；【推断】渲染链与主题选路（L5-00 E-e5199295fe31、E-88deedde0de0、E-7d89efcc590e；L0-03 E-a4238caa1790、E-4a828b62e616；L2-05 E-ff4bce163d39）

## 1. 端到端流程图（ASCII）

```text
[上电/复位]  (上电→内核首行之前无日志；dmesg 从 0.148659 s 起)
   │  BootROM → U-Boot FIT：uboot_a/b = FIT@0x0 + 原样副本@0x200000；a/b 不同构建【确证】
   │  bootcmd：boot_fit ─fail→ boot_android ─fail→ dump_ab_data + boot_ab_decrease_tries
   │                                                    ├─成功→ reset
   │                                                    └─失败→ reboot_recovery
   │  misc@0x800 32B AvbABData：A prio15 tries3 succ0 / B prio14 tries3 succ0；CRC 自洽【确证】
   ▼
[Linux 5.10.160 aarch64  #6 SMP]  boot_a/b FIT = kernel 10,440,712 B + fdt 61,755 B（无 ramdisk）
   │  cmdline(8 tokens)：earlycon=uart8250,mmio32,0xff210000 console=ttyFIQ0 ro rootwait loglevel=8
   │                    driver_async_probe=sdhci-dwcmshc,dwmmc_rockchip,rockchip-drm
   │                    androidboot.slot_suffix=_a root=/dev/mmcblk0p9
   │  0.770671 s erofs root（p9，ro，nid 36） → 0.784806 s Run /sbin/init【确证】
   ▼
[PID 1 BusyBox init] /etc/inittab 10 条有效行
   │  sysinit：mount proc → mkdir /dev/pts,/dev/shm → mount -a → hostname → rcS
   │  mount -a：/userdata ext4 rw（p11，0.862871 s）【确证】
   ▼
[rcS：for S??*（20 个 S 脚本，字节序；不查返回码）]
   ├─ S01DisableDebugUart（0.900601 s kmsg）→ devmem 0xff080018=0x110000 关调试 UART【确证】
   ├─ S01systeminit（20,590 B）
   │    ├─ insmod touch/cam → ubusd guardian_run（tick 0.65）→ S40network &
   │    ├─ guardian_run /usr/bin/runDictPen（0.68）→ /bin/sh runDictPen → /usr/bin/miniapp（0.76）
   │    ├─ wait_miniapp_finish：等 /tmp/MiniappCreateFinishFlag == "Finish"（0.2 s×≤90 ≈18 s 超时）
   │    │    └─ miniapp：libfalcon → libquickjs（DT_NEEDED）→ dlopen jsapis/custom_init_jsapis
   │    │              → PrimaryStartup →（preload）→ Home app.js.bin → Vue render → 写 Finish
   │    ├─ dmesg 1.999528 s 见到 Finish（tick≈1.72）→ sleep 0.3 → runSysconfigMgr/runSoundPlayer（tick 2.02）
   │    └─ runCapFrame/3A/dbus/runWpas/runWifiMgr（tick 2.14–2.71）→ S01 返回
   ├─ S10async_commit.sh → S20blocklink（12 条 by-name）→ S20urandom
   ├─ S21mountall.sh：挂 /userdisk ext4 rw（p12，3.363835 s）+ ubus phase2 + /tmp/SecondaryStartupFlag
   ├─ S22-app-launcher（SoundRecord 4.40）/ S22syslogd（4.40）/ S23klogd（4.41）/ S23sysctl
   ├─ S40load_modules（42 ko；4.4656–4.8957 s）/ S41dhcpcd（4.88）/ S49ntp（4.93）
   ├─ S50launcher（6 个 guardian_run，4.94–5.04；en_swap → swap 512 MiB @5.161423 s）
   ├─ S80dnsmasq（5.13）/ S99crond（5.31）/ S99-auto-reboot / S99_run_test_scripts / S99collect_panic
   └─ S99input-event-daemon（前台 input-event-daemon -v，5.55）→ rcS 阻塞在此【确证】
   ▼
[miniapp 进程：root，DRM master，/dev/dri/card0]
   │  Vue 2.6.12 render → JQuick → greenui/Yoga/Skia 原生 View 树【推断】
   │  DRM：2× framebuffer AR24 480×960（pitch 1,920，各 1,843,200 B）；VOP 480x960p60，dclk 31,264,000 Hz；DSI 2×420 Mbps【确证】
   ▼
[上屏：dmesg show logo 1.337168 s → primaryStartup 1.923710 s → home finish 3.772368 s → bootComplete 3.776003 s（printk 轴）]
```

> 读图要点：`rcS` 循环在 `S01systeminit` 内被 `wait_miniapp_finish` 暂停，app 启动与 rcS 后续脚本是**交错**而非先后两段；`Finish` 早于 `bootComplete`（S01 恢复后其它服务与 miniapp 的 preload/home 并行推进）；`bootComplete` 又早于 S22/S50/蓝牙服务就绪。【确证】日志顺序（L2-05 E-18e5907daf66、E-ff4bce163d39）

## 2. 分阶段详解

### 2.1 上电 → U-Boot FIT / A-B → 内核

- **谁→谁 / 输入输出**：BootROM → `uboot_a`（活动槽 _a 推定）；U-Boot 解析 FIT，装载 ATF 与 U-Boot proper，再按 `bootcmd` 从 boot 分区 FIT 取 kernel+FDT 并生成 cmdline。U-Boot/ATF 无串口日志、dmesg 从内核 0.148659 s 起，实际分支【未知】。（L1-01 E-e9f33f0d473b、E-4e498d68942e）
- **双副本与 a/b 差异**：uboot_a/b 各 4 MiB，FIT@0x0（978,432 B）+ 逐字节同的第二份@0x200000；a 槽 U-Boot 2017.09-g113c9197c1、b 槽 gb31f912ff3，uboot 载荷 785,088 vs 784,976 B，全分区 1,210,976 B/418 簇不同。【确证】；a/b 谁是活动槽由 cmdline `_a` 推【推断】（L1-01 E-4e498d68942e；L1-03 E-32729620fcab）
- **ATF 位置**：uboot FIT 配置 `rk3562-evb` 的 firmware=atf-1、loadables=uboot,atf-2,atf-3、fdt；`trust_a` 4 MiB 中仅 10,623 个非零字节，形态为 Wi-Fi 射频校准文本（无 OP-TEE/BL32/TEE 串），`trust_b` 全零。**trust 分区不是 ATF、消费者未知**。（L1-01 E-2299e22f3d0c、E-9b962e6f78b7）
- **boot 槽**：boot_a==boot_b（sha256 6c77adc0f911…，33,554,432 B）；FIT = kernel 10,440,712 B@文件偏移 64,000（`ARMd`，#6 SMP 2026-04-16）+ fdt 61,755 B@2,048（model `Rockchip RK3562 ORANGE LP4 V10 Board`），无 ramdisk；分区内 FIT 之外全零。system_a==system_b（记录哈希 e8823beb7f1a…，2,684,354,560 B）；12 个分区镜像与 SHA256SUMS 全等。【确证】（L1-01 E-9b962e6f78b7、E-993d0d29252b；L1-03 E-32729620fcab）
- **A/B 元数据**：misc 仅 320 个非零字节。0x800 起 32 B `AvbABData`（magic `00 41 42 30`、version 1.0、A priority=15/tries=3/successful_boot=0、B 14/3/0、CRC32 自洽）；0x4000 起 bootloader/recovery 信息块 command/recovery/status 空、`needupdate=0`、`systemFlag=false`；0x100000 起 update info `version_a=version_b=4.8.7 status=0`。活体 `update_engine --misc=display` 读数与快照逐字节一致。【确证】（L1-03 E-b805c80635ae、E-f6c3f2e1e6af）
- **失败状态机**：`boot_fit` 失败 → `boot_android`；再失败 → `dump_ab_data; boot_ab_decrease_tries`（仅对 successful_boot==0 且 tries≠0 的当前槽减 1）；减 tries 成功则 `reset`，失败则 `reboot_recovery`。另有 recovery 触发串（recovery 按键/usb/命令、misc 0x4000 的 `boot-recovery`、`--factory_mode=whole` 或 `--factory_mode=small`）。均未启动实测。【确证】字符串/反汇编；【推断】行为（L1-01 E-4e498d68942e；L1-03 E-a8ec68bd35aa）
- **recovery 分区（非正常启动路径）**：独立 FIT：kernel 9,916,424 B（banner 5.10.160 #1 SMP 2024-07-30）+ gzip ramdisk 55,272,426 B（解压 131,407,360 B，newc cpio 2,376 条）+ RSCE resource 283,136 B；ramdisk 用户态为 4.8.3（2024-07-30），主 rootfs 为 4.8.7（2026-04-22），九项同位文件哈希不同（**C-021**）。【确证】（L1-03 E-9f4a867d5119、E-30d968b54b96）

### 2.2 内核接管 → erofs 根 → /sbin/init

- **cmdline（8 token，逐字）**：`earlycon=uart8250,mmio32,0xff210000 console=ttyFIQ0 ro rootwait loglevel=8 driver_async_probe=sdhci-dwcmshc,dwmmc_rockchip,rockchip-drm androidboot.slot_suffix=_a root=/dev/mmcblk0p9`；0.205045 s 由内核原样回显。`ro` 与 `root=/dev/mmcblk0p9` 决定只读 erofs 根；`androidboot.slot_suffix=_a` 随后成为 run* 壳环境变量 `SLOT=_a`。【确证】（L1-02 E-940e0188401d、E-7f4b6c20ff20；L2-03 E-514659aea6ea）
- **内核身份**：Linux 5.10.160 aarch64，#6 SMP 2026-04-16；4 核；MemTotal 1,016,288 kB；root 挂载为 erofs ro（179:9，root inode nid 36）。dmesg 0.770671 s `erofs: (device mmcblk0p9): mounted with root inode`，0.784806 s `Run /sbin/init as init process`。【确证】（L1-02 E-df18be675707；L1-01 E-e9f33f0d473b）
- **显示先于 UI 就绪**：0.906738 s VOP2 原子使能 `480x960p60`、`dclk: 31264000`；1.071372 s DSI 链路带宽 `420 x 2 Mbps`；1.337168 s `[test_start_up_time] show logo start`。【确证】（L2-05 E-18e5907daf66；L0-03 E-4a828b62e616）
- **内核模块**：`/proc/modules` 42 个 Live，与 `/system/lib/modules` 42 个 `.ko` 一一对应（共 4,526,544 B）。三段 `insmod`：S01systeminit 并行装 hynitron_touch/dw9714/gc05a2（dmesg 0.92–0.93 s）；S40network 装 rfkill/cfg80211/mac80211/bes2600（1.01–1.09 s，唯一实参 `no_dpd=1`）；S40load_modules→load_module.sh 批量装其余（4.4656–4.8957 s）。load_module.sh 有 57 条 insmod，其中 17 个 `.ko` 不在盘（陈旧条目，失败输出未采集）；多数对应驱动已在 0.35–0.77 s 完成 probe，推断为内置。【确证】表/脚本；【推断】内置判定（L1-02 E-7f4b6c20ff20、E-df18be675707）
- **挂载契约**：`/etc/fstab` 根行仍写 `ext2 rw,noauto`，与运行态 erofs ro 不符（**C-010**，惰性条目，不得据此推断根挂载）；实际根由内核 cmdline 挂载。`/etc/fstab` 另有 `/userdata`（p11，pass=1）；dmesg 0.862871 s 显示 p11 ext4 挂载（时间【确证】），归因为 inittab 的 `mount -a`【推断】；`/data -> userdata` 是相对符号链接（**C-024**：inventory 未计该链接）。【确证】（L1-04 E-9b22c6927551、E-3af2c26ce9b1、E-0331053cc12e）

### 2.3 BusyBox init → rcS 的 20 个 S 脚本

- **PID 1**：`/usr/bin/busybox init`（`/sbin/init -> ../bin/busybox`）；`/etc/inittab` 10 条有效行：sysinit 6 条（`mount -t proc proc /proc`、mkdir /dev/pts、/dev/shm、`mount -a`、hostname、`/etc/init.d/rcS`）、respawn 1 条（`-/bin/login`）、shutdown 3 条（rcK、swapoff -a、umount -a -r）；guardian 与 ttyFIQ0 getty 行被注释（因此无串口登录 shell）。【确证】（L2-01 E-c51d9c4796c9；L1-05 E-82852737125c）
- **rcS 规则**：`source /etc/profile` 后 `for i in /etc/init.d/S??*`，`*.sh` 在子 shell 中 `set start; . $i`（仅 S10async_commit.sh、S21mountall.sh 两个），其余 18 个 `$i start`；不检查退出码。init.d 目录共 24 项 = 20 个 S 脚本 + rcS/rcK/ninfod.sh/.usb_config；24/24 哈希与 inventory 及二次开机复探一致。【确证】（L2-01 E-c51d9c4796c9、E-2ede4d27d098；L2-05 E-e20462ae63ab）
- **排序细节**：字节序下 `S01DisableDebugUart`（D=0x44）先于 `S01systeminit`（s=0x73）；`S22-app-launcher` 先于 `S22syslogd`；`S99-auto-reboot` < `S99_run_test_scripts` < `S99collect_panic` < `S99crond` < `S99input-event-daemon`。实测进程顺序与该顺序一致。【确证】（L2-05 E-e20462ae63ab、E-ff4bce163d39）
- **S01DisableDebugUart 是用户态第一个动作（0.900601 s）**：写 `/dev/kmsg`、`single_drm &`、`hwclock -t`、`devmem 0xff080018 32 0x110000`（注释 disabled debug uart i/o）。此前内核 console 链为 earlycon uart8250（0.157950 s）→ ttyFIQ0 enabled（0.358330 s）→ bootconsole 关闭（0.359132 s）。写后 UART 是否静默、寄存器位定义未验证。【确证】脚本/日志；【未知】效果（L1-05 E-82852737125c；L1-01 E-0f3b5c4ff473）
- **S01systeminit（20,590 B）是事实上的启动总装**：早期 insmod 3 个触摸/摄像头驱动、关 watchdog、`mdev -s`、按 `/etc/fstab` 补挂 `/userdata`；随后 `guardian_run ubusd`（脚本 641 行）→ `guardian_run /usr/bin/runDictPen`（578 行）→ `wait_miniapp_finish` → `sleep 0.3` → `guardian_run runSysconfigMgr`（582）与 `runSoundPlayer start`（584）→ `capture_frame_start` → `load_3A_server.sh` → `runDbus start` → `runWpas`/`runWifiMgr`。dmesg 检查点：0.962182 `S01systeminit start miniapp`、1.043290 `before miniapp`、1.999528 `start miniapp over`、2.412209 `start early app over`。【确证】（L2-05 E-3943acfa7123、E-18e5907daf66；L2-01 E-cd4ebb14ab72）
- **等待点契约**：`/tmp/MiniappCreateFinishFlag` 内容为 `Finish` 才退出循环；`MINIAPP_WAIT_DELAY=9000000` 每轮减 100000、`usleep 200000` → 最多 90 轮 ≈18 s；超时仅打印 `Waiting miniapp start timeout!` 并继续（未走到超时）。实测 miniapp tick 0.76 s → dmesg 见 Finish 1.999528 s（tick≈1.72）→ 约 0.96 s。【确证】脚本与日志；【推断】耗时（L2-05 E-3943acfa7123、E-c51d9c4796c9）
- **S20→S21→S50 的挂载硬依赖**：S20blocklink 建 `/dev/block/by-name` 12 条软链；S21mountall.sh 只读 `/etc/fstab_userdisk`，挂 `/userdisk` ext4 rw（p12，dmesg 3.363835 s），写 `/tmp/mountall.log`、`ubus send system_boot_phase2.status`、`touch /tmp/SecondaryStartupFlag`；S50launcher 调 `en_swap.sh`，5.161423 s 启用 `/userdisk/swap/swap.file`（512 MiB，活动 524,284 KiB；C-020 记 check_ota_version 仍读旧路径）。【确证】（L1-04 E-8e6dc89f6565、E-431214aff1d8、E-3af2c26ce9b1；L2-01 E-f6672f6800a4）
- **后续服务节奏（tick 轴）**：S22-app-launcher→SoundRecord 4.40 s、syslogd 4.40 s、klogd 4.41 s、dhcpcd 4.88 s（uid 1001）、watch_ntpd 4.93 s、S50launcher 六项 4.94–5.04 s、dnsmasq 5.13 s、crond 5.31 s、input-event-daemon 5.55 s、hciattach 7.07 s、bluetoothd 7.30 s、bt-manager 7.54 s。S01 返回后到 4.40 s 之间约 1.7 s 落在 S10/S20/S21 段（逐脚本耗时未剖分）。【确证】时序；【未知】细分（L2-05 E-ff4bce163d39；L2-04 E-f6672f6800a4）
- **rcS 末尾阻塞**：`S99input-event-daemon` 的 start 末尾前台执行 `input-event-daemon -v`，rcS 的 for 循环不再返回；当前它是最后一个脚本，排在其后的新脚本不会执行。非 guardian 守护（dbus、syslogd、klogd、dhcpcd、ntpd、dnsmasq、crond、input-event-daemon 等 10 类）崩溃后无 guardian 自动重启路径。【确证】脚本/ps；【推断】后果（L2-05 E-ead5beafac22；L2-02 E-8670ca50a8d4；L2-04 E-394a18162f72）
- **项目期钩子提示（非原厂基线）**：S99-auto-reboot 会 `source /userdata/rockchip-test/power_lost_test.sh`，S99_run_test_scripts 会执行 `/userdisk/skip_re/skip_login.sh`；快照内这两个文件已被替换为项目期钩子（原厂内容【未知】）。二次开机实测钩子进程在 tick 4.96–5.08 s 出现（antishutdown×2、mitm、sshd），说明可写分区上的 root 钩子在启动链尾部自动执行；量产评估须先还原。【确证】（L2-05 E-ead5beafac22、E-6c311d9c8ed0）

### 2.4 守护层：guardian_run → run* 壳 → miniapp

- **guardian_run 本体**：`/usr/bin/guardian_run` 10,016 B、sha256 ed0c397f…；ELF64 AArch64 ET_DYN，仅 libc，`.text` 704 B/176 条指令，6 条 rodata 串；CLI `guardian_run <cmd> [args…]`，`argc<=1` 打印 usage 后 `exit(0)`。流程：忽略 SIGPIPE → `fork()` → 子进程打印后 `execvp(argv[1], argv+1)` → 父 `wait(&status)` → 打印 wait status → 若非 ECHILD 则 `sleep(1)` 再 wait → 返回后打印成功串并 `execvp(argv[0], argv)` 自重载 → 回到 fork。无退避/上限/计数/清理；仅忽略 SIGPIPE，无 SIGTERM/SIGCHLD 处理器。【确证】反汇编（L2-02 E-87cbe10e2135、E-8670ca50a8d4）
- **14 实例 / 14 目标**：W0 ps 快照 14 行 guardian_run，argv 去重 14 个；其中 13 个是 run* 壳（runDictPen、runSysconfigMgr、runSoundPlayer start、runCapFrame、runWpas、runWifiMgr、runSoundRecord start、run_uevent_monitor、run_input_event_monitor、runBluez、runBlueAlsa、runBtMgr、runOtaMgr），第 14 个为 ubusd。全部 PPID=1、uid=0、CapEff 全能力。二次开机复探仍为 14 个、二进制哈希一致（PID 换新）。【确证】（L2-02 E-8670ca50a8d4、E-7dbc0c3fc325；L2-03 E-c6f2321d74a6）
- **run* 壳模型**：13 个壳均为「先 `killall -9` 同名业务进程（11/13）→ 前台 fork+exec 业务 → shell wait → 收尾」；业务进程 PPID=壳（如 159→162→222），壳不 exec 替换自身。环境继承 `/etc/profile → bootenv.sh`：`SLOT=_a` 来自 cmdline、`LC_ALL` 等；`runDictPen` 的 LD_LIBRARY_PATH 追加 `/oem/YoudaoDictPen/output/libs`、`/etc/miniapp/jsapis`、`/etc/miniapp/messageknife`，cwd=`/oem/YoudaoDictPen/output`。【确证】（L2-03 E-c6f2321d74a6、E-805439e713c2、E-514659aea6ea）
- **miniapp 的拉起链**：`S01systeminit:578 → guardian_run /usr/bin/runDictPen（tick 0.68）→ /bin/sh /usr/bin/runDictPen（1907 B）→ switchPartition → echo before miniapp → /usr/bin/miniapp > /userdata/applog/DictPen_<ts>.log 2>&1（tick 0.76）`；miniapp 是壳的子进程（PPID=162），实测 75 个 fd、user root，映射大量 `/oem`、`/etc/miniapp`、`/usr/lib` 库与 app 库。【确证】（L2-03 E-805439e713c2、E-c6f2321d74a6；L2-04 E-394a18162f72）
- **崩溃处理（静态）**：miniapp 退出 → 脚本收尾（日志/计数）→ shell 退出 → guardian_run 约 1 s 后自重载并重新拉起；`runDictPen` 在 15 s 窗口内 `app_crash_count>5` 且 `SLOT != _r` 时执行 `update_engine --misc=clear; reboot`。`guardian_run` 被 killall 只杀壳、不杀子进程（脚本另行 killall）。均未做故障注入。【确证】脚本/反汇编；【未知】实测（L2-03 E-805439e713c2；L2-02 E-87cbe10e2135；L1-03 E-30d968b54b96）

### 2.5 运行时：miniapp → libfalcon → libquickjs / JSAPI 注册

- **二进制与依赖**：`/usr/bin/miniapp` 6,032 B，只做入口（DT_NEEDED libfalcon.so）；`libfalcon.so` 10,559,696 B（sha256 96f5b1f9…；构建串 2026-04-22 16:45；`.dynsym` 有名 19,828、已定义 18,820），DT_NEEDED 含 `libquickjs.so`（导入 90 个 QuickJS 符号）、`libJQuickBase.so`（100,248 B）、`libjsapi_proxy.so`（657,304 B）。**QuickJS 是外部动态依赖而非内嵌**（C-025）。【确证】（L3-01 E-ae039abc78b4、E-98367f90284b；L3-02 E-e65d3c6a9708；L3-03 E-fabfcf50227e）
- **QuickJS 引擎**：`libquickjs.so` 952,192 B、sha256 17629d24…；自称 Bellard QuickJS 2020-07-05；`.dynsym` 已定义导出 401、未定义 78；`BC_VERSION=1`、BIGNUM 关闭；`JS_ReadObject` 只校验首字节版本 1，后接 leb128 原子数+原子串表+对象区（未见签名/校验和，属安全观察）。`QJS_CompileScript` 拼 `(function CompiledFunc(...) {...})` 后走 eval；`QJS_ImportModule` 走 `JS_SetModuleLoaderFunc` 存于 rt+0x138 的 loader。5 个框架 `.js.bin` 抽查对象区首字节为 BC_TAG_MODULE（0x0f）。【确证】静态（L3-02 E-e65d3c6a9708、E-f590b7139960、E-1f957f40c26a）
- **libfalcon 启动与 JSAPI 装载（静态链）**：`JQuick::__load_custom_jsapis(path)` 的字符串含 `/etc/miniapp/jsapis`、`/oem/secondary/etc/miniapp/jsapis/`、`libjsapi_`、`custom_init_jsapis`（`dlsym in custom_init_jsapis`）→ 推断为 dlopen `.so` 后 dlsym 调用。core：`custom_init_jsapis → custom_init_jsapi_core → BL 17 个模块 init`（wifi/lte/tel/bluetooth/brightness/volume/buttonEvent/systemInfo/global/sound_player/headSetInfo/logmanager/gsensor/userCenterCommon/str_utils/httpbridge，最后 headCamera），注册 16 个 JS*Proxy 类（另有 JHeadSetInfoProxy 不计入 16）/493 成员（297 同步 + 3 异步 + 152 信号 + 28 生命周期 + 13 其它；JS 可调 JQ 回调 300）。secondary：`custom_init_jsapis` 依次 `custom_init_jsapi_core`（UND）+ 12 个模块 init + `YDALAPI::YStartupModule::Instance()`，随后发 `SecondaryStartupReady` 并操作 `/tmp/SecondaryStartupReady`；10 类/122 成员（口径）。【确证】符号/字符串；【推断】dlopen（L4-01 E-bece98cbd990、E-7664d9f0eac0；L4-02 E-e4202cda6291、E-855f361c6db4）
- **13 个 jq C 模块**：`register_jq_jsapi`@0x75e3e0 向 `registerCModuleLoader(name, wrapper)` 注册 fs/path/zip/sqlite3/util/http/storage/crypto/miniapp/wpa/network/net/process（process 最后）；加载链 `falcon::JSModuleLoader::qjs_module_loader` → `falcon::loadQJSModule`（定义于 libjsapi_proxy.so）→ 各 wrapper → `JS_NewCModule` + 导出 `default`。jq 分量口径存在 C-038（69 vs 68/67）。【确证】静态（L4-04 E-c6c904da340e、E-01f38f5a1ac5、E-d9c109c2d051）
- **每 app 自带 JSAPI 的动态装载（运行证据，非开机时刻）**：38 个已安装 app 中 34 个带 `libjsapi_*.so`（共 65 个 .so，含 libbusiness）。设备日志 2026-12-16 02:07:36 记录 `dynamic_load_jsapi …8001671616562847…` 与 `…parentcontrol_module_init_jsapis`，且 `/proc/222/maps` 有 12 行命中 parentcontrol 两个 `.so`；证明 app JSAPI 库在运行时按 app 动态装载。开机阶段各 `.so` 的具体装载顺序/耗时无日志。【确证】日志；【未知】开机时序（L5-11 E-a598e09e69d2；L5-00 E-e5199295fe31）
- **向下的平台层（仅作栈底交代）**：16 个 `libyddal_*.so` + 5 个 `libydhal_*.so` 共 21 库、8,102,088 B；四命名空间 `YDALBASEAPI → YADAPTERAPI → YDALAPI` 与 `YDALCOMMONAPI`；底部 5 个 `libydhal_*` 提供 C ABI（devices 165、base 23、comm 28、logging 3、ota 19 导出）；ubus 经 `libyddal_base_ipc → libydubus_sender/center → libubus` 两层垫片。JS 调用（如 `JSGlobalProxy.themeName`）落到 `YDALAPI::YSettingManagerModule` 等模块再下行 HAL/守护进程。runtime 调用参数/返回值未验证。【确证】静态（L3-03 E-fabfcf50227e、E-32fa81a0e588、E-e46a531ebbd7、E-8092422b0e8f；L4-01）

### 2.6 默认 app 与页面栈（startApp → launchPage）

- **默认 app 的线索**：libfalcon 含 `PrimaryStartup`（18 个已定义符号：launchHomeApp/launchGuideApp/launchOcrPreviewApp/launchPreloadApp 等）与 `falcon::launchHome`；反向调用者表显示 `falcon::launchHome`、`PrimaryStartup::{launchHomeApp,launchOcrPreviewApp,launchGuideApp,launchPreloadApp}` 均调用 `FalconStack::startApp`。dmesg 里程碑顺序为 `primaryStartup->initial`（1.923710 s）→ `startup`（1.934990 s）→ `startup==preload==start`（1.937672 s）→ preload finish（3.655820 s）→ `startup==home==start`（3.658934 s）→ home finish（3.772368 s）→ `bootComplete`（3.776003 s）。`etc/miniapp/resources/local_packages.json`（primary）列「桌面 8080222437664451」「查词翻译 8080252464522508」，appid 常量表映射 8080222437664451→Home。**因此“开机默认可见 app = 桌面”是强推断，不是日志确证**；启动 appid 未入 dmesg/ps。【推断】（L4-05 E-502a78c3824d；L2-05 E-18e5907daf66；L6-08 E-aaad066e5266；L5-00 E-e5199295fe31）
- **注意 `Finish` ≠ `bootComplete`**：S01 在 dmesg 1.999528 s（tick≈1.72）已见 `/tmp/MiniappCreateFinishFlag=Finish` 并继续起后续服务；miniapp 的 preload/home 到 tick≈3.50（printk 3.776003）才 `bootComplete`。`Finish` 更像“miniapp 已创建、可供早期服务依赖”，其写入者由 L2-04 记录为 miniapp。【确证】两处日志值；【推断】语义（L2-05 E-18e5907daf66；L2-04 卡片）
- **app 启动链（静态，native→JS）**：`FalconStack::startApp(appId,pageName,options)`（w5=1）或 `startAppNotShowPage`（w5=0）→ `startAppInternal`（0x2e0a20，4,368 B）→ 已有/新建 FalconApp（setAppPath/setDataDir/setProps）→ `FalconApp::start` → `FalconJSBridge::createApp`（bind + Handler::run 异步）→ `onCreateApp`：装 `$workspace/$dataDir/$appid/$_appInfo/$falcon/$getTopApp`，初始化 JSTimerExtend/JSApi/JSNavigator/JSModuleLoader/JSCanvas，`evalJSModule(app.js)`（JS_ReadObject/JS_Eval）→ `JS_Call $falcon.launchApp(...)`；失败串 `eval $falcon.launchApp fail`。`startAppInternal` 同时（若显示位）调 `FalconApp::launchPage`。【确证】静态（L4-05 E-459b85016bac、E-f6db00ad0da7；L3-01 E-02abb4d9fb7d、E-2c5a68413f95）
- **页面装载链**：`FalconApp::launchPage`（0x327720，5,528 B）→ 比较页名 `index`、读 `launchMode`（`multi-instance`）、构造含两个 appid 的集合（语义未证）→ `FalconJSBridge::createPage`（bind + Handler::run 异步）→ `onCreatePage` → `$falcon.loadPage`；失败串 `eval $falcon.loadPage fail!`。页面栈为 `std::vector<FalconPage*>`；`popPage` 在 ≥2 页时弹栈、≤1 页走关闭/退出；`handleBackPress` 对 index 页交页面处理，其它页按 supportBack 弹栈或页内处理，最终异步投递 JS `backpressed`（`notCloseApp` 可阻止关应用）。【确证】静态（L4-05 E-459b85016bac；L3-01 E-2c5a68413f95；L5-00）
- **页面/导航规模**：38 个已安装 app 目录、2,164 个 `.js.bin`（55,066,059 B，11,573 条 require 边，悬空 0）；37 个有 `app.js.bin`、36 个有 pages 数组、共 **526 条页面路由**；`falcon://{appid}/{pageName|serviceName}` 为跨应用导航文法，`__NAVIGATOR` 5 个方法（navToApp/navToPage/closePageById/closePageByName/closeApp），`$falcon.navTo` 为 JS 统一入口；35 个 app/264 个模块出现 `falcon://`。页面路由仅在运行时按 pages 配置装载，静态 require 图中入口页入度为 0（拍照朗读样本）。【确证·词法/静态】（L5-00 E-e5199295fe31、E-88deedde0de0、E-69604cd443a9、E-7d89efcc590e；L4-05 E-502a78c3824d）
- **生命周期钩子**：App 级原子 onLaunch/onShow/onHide/onDestroy/onError/beforeVueInstantiate/onNewOptions；Page 级 onLoad/onShow/onHide/onUnload/onNewOptions；native→JS 命令 launchApp/loadPage/unloadPage/showApp/hideApp/showPage/hidePage/destroyApp/newPageOptions。36/37 个 app.js.bin 同时含 onLaunch/onShow/onHide/onDestroy；命令到钩子的实际触发顺序与同步性未运行验证。【确证】原子；【未知】时序（L5-00 E-c664ec1f27eb；L4-05 E-f6db00ad0da7）

### 2.7 主题分派 → Vue 渲染 → DRM 上屏

- **主题取值交接**：`themeName` 是 `JSGlobalProxy` 的 JQ 回调方法（`_ZN13JSGlobalProxy9themeNameER22JQFunctionCallbackInfo`）；下游 `libyddal_business_core.so` 导出同名 `YDALAPI::YSettingManagerModule::themeName()`。二者是否直接调用未做逐条反汇编确认（同名映射，【推断】）；38 个 app 的 29 个模块词法命中 `themeName`。取值本身（什么字符串、存在何处、如何随 SKU 变化）未测。【确证】符号；【推断】调用边；【未知】取值/存储（L4-01 E-bece98cbd990；L3-03；L5-00 E-ad6c6bb510d0）
- **主题→页面实现**：39 个 `theme-*` 原子分布在 35 个 app；入口壳 `pages/<x>.js.bin` 静态 require 多套实现并按 `themeName` 选择，例如拍照朗读 detail/history 各三套（基础/Y03/Y06）、历史记录非 Apollo→DictPenIndex 与 Apollo 系→ApolloIndex、听写 index 四套（apollo/Y06/Y03Y07/默认）、下拉菜单三套（横屏/高屏/常规）。这些是原子共现得到的**推断**，选择布尔式未反编译（字节码未反编译）。【推断】（L5-00 E-e5199295fe31、E-7d89efcc590e；L5-24/L5-38/L5-15/L5-31 卡片）
- **Vue 渲染**：框架字节码版本串 `START JS FRAMEWORK 0.0.32, Build 2021-10-28 16:11. (Vue: 2.6.12)`；1,434 个模块含 `render`+`staticRenderFns`，1,434 个含 `__file`，3,256 个 `data-v-*` 作用域哈希；内联样式/`style`/`lessPaths`/`theme` 原子。推断链：页面入口模块 → 组件树 → Vue render 生成 vnode → JQuick/falcon 操作 greenui/Yoga/Skia 原生 View 树并套 `_scopeId` 样式；页面切换由 FalconPageAnimator（launchPage/popPage，缺省 fade）驱动。nvue 合同为 12 元素/53 元素方法/24 事件/73 样式键/148 具名色（`falcon_jsapi=261` 的 jq 分量见 C-038）。【确证】静态数字；【推断】渲染链（L5-00 E-e5199295fe31、E-7d89efcc590e；L4-03；L4-05）
- **上屏硬件**：本机无 fbdev（`/dev/fb*`、`/proc/fb` 不存在），显示走 DRM：`/dev/dri/card0` 属 display-subsystem（rockchip-drm 3.0.0），card1 属 NPU。debugfs `dri/0/clients`：`miniapp 222 0 y y 0`（DRM master）；`framebuffer[127]`（refcount=2）与 `framebuffer[125]`（refcount=1）均由 miniapp 申请，格式 AR24、480×960、pitch 1,920、obj 1,843,200 B、modifier 0、imported=no。VOP 输出 480x960p60、dclk 31,264,000 Hz；DSI 2 lane×420 Mbps；connector card0-DSI-1 enabled。**谁在什么时候呈现第一帧、帧率与合成方式未测**。【确证】节点；【未知】帧时序（L0-03 E-a4238caa1790、E-4a828b62e616、E-c209420d81e0）
- **UI 就绪 ≠ 系统就绪**：dmesg `bootComplete` 3.776003 s（tick≈3.50）发生在 S22-app-launcher/syslogd（tick 4.40）、S50launcher（4.94–5.04）、dnsmasq（5.13）、crond（5.31）、input-event-daemon（5.55）之前，更早于蓝牙栈（7.07–7.54）。期间 app 已可交互但日志、蓝牙、网络等依赖可能未就绪；`bootComplete` 被 L2-05 解释为 miniapp 首页完成。【确证】时间值；【推断】语义（L2-05 E-18e5907daf66、E-ff4bce163d39）

### 2.8 已知时间线（毫秒级，两轴分列）

| printk 轴 t (s) | tick 轴 t (s) | 事件 | 负责层 | 证据/置信 |
|---:|---:|---|---|---|
| 0.148659 | — | dmesg 首行 `Booting Linux…`（此前无日志） | 内核 | 【确证】L2-05 E-18e5907daf66 |
| 0.205045 | — | 回显 8-token cmdline（slot=_a，root=mmcblk0p9） | 内核 | 【确证】L1-02 E-940e0188401d |
| 0.770671 | — | erofs 根挂载（mmcblk0p9，ro，nid 36） | 内核/VFS | 【确证】L1-01 E-e9f33f0d473b |
| 0.784806 | — | `Run /sbin/init as init process` | 内核→BusyBox | 【确证】L2-05 E-18e5907daf66 |
| 0.862871 | — | `/userdata` ext4 rw 挂载（p11） | inittab mount -a | 【确证】L1-04 E-3af2c26ce9b1 |
| 0.900601 | — | `S01 run=================`（S01DisableDebugUart kmsg） | rcS | 【确证】L2-05 E-18e5907daf66 |
| 0.906738 | — | VOP2 使能 480x960p60，dclk 31,264,000 Hz | 内核 DRM | 【确证】L2-05 E-18e5907daf66 |
| 0.962182 | — | `S01systeminit start miniapp` | rcS/S01 | 【确证】L2-05 E-18e5907daf66 |
| 1.043290 | — | `before miniapp`（runDictPen kmsg） | runDictPen | 【确证】L2-05 E-18e5907daf66 |
| — | 0.65 / 0.68 / 0.76 | guardian_run ubusd / guardian_run runDictPen / `/usr/bin/miniapp` | 守护层 | 【确证】L2-05 E-ff4bce163d39 |
| 1.071372 | — | DSI 链路 `420 x 2 Mbps` | 内核 DRM | 【确证】L2-05 E-18e5907daf66 |
| 1.337168 | — | `show logo start` | miniapp/启动器 | 【确证】L2-05 E-18e5907daf66 |
| 1.923710 | — | `primaryStartup->initial` | libfalcon PrimaryStartup | 【确证】L2-05 E-18e5907daf66 |
| 1.934990 | — | `primaryStartup->startup` | 同上 | 【确证】L2-05 E-18e5907daf66 |
| 1.937672 | — | `startup==preload==start` | 同上 | 【确证】L2-05 E-18e5907daf66 |
| 1.999528 | ≈1.72 | `S01systeminit start miniapp over`（见到 Finish） | S01 | 【确证】日志；tick 为换算【推断】L2-05 E-c12a94792a1e |
| 2.412209 | — | `S01systeminit start early app over` | S01 | 【确证】L2-05 E-18e5907daf66 |
| — | 2.02 / 2.14 / 2.21–2.23 / 2.51 / 2.71 | runSysconfigMgr+runSoundPlayer / runCapFrame / 3A 与 dbus / runWpas+runWifiMgr / wpa_supplicant / wifi-manager | rcS 后续 | 【确证】L2-05 E-ff4bce163d39 |
| 3.363835 | — | `/userdisk` ext4 rw 挂载（p12） | S21mountall.sh | 【确证】L1-04 E-3af2c26ce9b1 |
| 3.655820 | — | `startup==preload==finish` | libfalcon | 【确证】L2-05 E-18e5907daf66 |
| 3.658934 | — | `startup==home==start` | libfalcon | 【确证】L2-05 E-18e5907daf66 |
| 3.772368 | — | `startup==home==finish` | libfalcon | 【确证】L2-05 E-18e5907daf66 |
| 3.776003 | ≈3.50 | `[test_start_up_time] bootComplete`（miniapp 首页完成） | UI | 【确证】日志；tick 换算【推断】L2-05 E-18e5907daf66 |
| — | 4.40 / 4.41 / 4.88 / 4.93 | SoundRecord+syslogd / klogd / dhcpcd / watch_ntpd | rcS S22–S49 | 【确证】L2-05 E-ff4bce163d39 |
| — | 4.94–5.04 | S50launcher 六项（uevent monitor、input monitor、Bluez、BlueAlsa、BtMgr、OtaMgr） | S50 | 【确证】L2-05 E-ff4bce163d39 |
| 5.161423 | — | 启用 swap（/userdisk/swap/swap.file，512 MiB，活动 524,284 KiB） | S50launcher/en_swap | 【确证】L1-04 E-3af2c26ce9b1、E-431214aff1d8 |
| — | 5.13 / 5.31 / 5.55 | dnsmasq / crond / input-event-daemon -v（前台阻塞 rcS） | S80/S99 | 【确证】L2-05 E-ff4bce163d39 |
| — | 7.07 / 7.30 / 7.54 | hciattach / bluetoothd / bt-manager | runBluez/runBtMgr | 【确证】L2-05 E-ff4bce163d39 |

> 轴差：4 组同位事件的 Δ=0.2722–0.2833 s（均值 0.279302 s，dmesg 偏晚；L2-05 E-c12a94792a1e；C-022）。上表 `≈` 值均为 dmesg − 0.28 s 的【推断】换算。

## 3. 关键交接一览

| # | 交接 | 上游 → 下游 | 契约/输入 | 观测点与数字 | 失败/回退 | 置信·证据 |
|---|---|---|---|---|---|---|
| H1 | 引导→内核 | U-Boot FIT → Linux | boot_a FIT（kernel+FDT）+ cmdline | `androidboot.slot_suffix=_a root=/dev/mmcblk0p9`；8 token | boot_fit→boot_android→减 tries→reset/recovery | 【确证】静态；实际分支【未知】（L1-01 E-4e498d68942e；L1-02 E-940e0188401d） |
| H2 | 内核→init | 内核 → BusyBox init | root erofs ro（p9）+ `/etc/inittab` | 0.770671 s 挂根；0.784806 s 起 init | fstab 根行过期（C-010）；无 overlay | 【确证】（L1-01 E-e9f33f0d473b；L1-04 E-9b22c6927551） |
| H3 | init→脚本 | inittab → rcS | `mount -a` 先挂 /userdata，再 rcS | /userdata p11 0.862871 s；20 个 S 脚本 | rcS 不查返回码；S99 前台阻塞 | 【确证】（L1-04 E-3af2c26ce9b1；L2-01 E-c51d9c4796c9） |
| H4 | 脚本→守护 | S01systeminit → guardian_run → run* | argv 契约 `guardian_run <cmd>` | 14 实例；miniapp tick 0.76 s | 约 1 s 自重载；无退避/上限 | 【确证】静态/ps（L2-02 E-87cbe10e2135；L2-03 E-c6f2321d74a6） |
| H5 | 服务→挂载 | S20blocklink → S21mountall → S50launcher | `/dev/block/by-name` 12 链；`/etc/fstab_userdisk` | /userdisk 3.363835 s；swap 5.161423 s | 硬依赖；S20 未跑则 S21 无 by-name | 【确证】（L1-04 E-8e6dc89f6565、E-431214aff1d8） |
| H6 | miniapp 就绪信号 | miniapp → S01systeminit | `/tmp/MiniappCreateFinishFlag` 内容 `Finish` | 0.76 s 起，tick≈1.72 见 Finish | 0.2 s×90≈18 s 超时后继续 | 【确证】脚本/日志（L2-05 E-3943acfa7123） |
| H7 | 运行时装载 | miniapp → libfalcon → libquickjs/JSAPI | DT_NEEDED + dlopen/dlsym `custom_init_jsapis` | 10,559,696 / 952,192 B；13 jq 模块；core 17+secondary 12 模块 init | 失败回退【未知】 | 【确证】静态；dlopen【推断】（L3-01；L3-02；L4-01 E-7664d9f0eac0） |
| H8 | JSAPI 注册 | libfalcon → core/secondary/app .so | 模块名 → JS*Proxy → C 模块 `default` 导出 | 16 类/493；10 类/122；app 运行期动态装载有日志 | 无权限门/回退未证 | 【确证】静态+日志（L4-01；L4-02 E-e4202cda6291；L5-11 E-a598e09e69d2） |
| H9 | 应用启动 | PrimaryStartup → FalconStack → FalconApp | appid/pageName/options；app.js.bin | preload start 1.9377→finish 3.6558；home 3.6589→3.7724 | `eval $falcon.launchApp fail`（后续动作未知） | 【确证】静态；appid【推断】（L4-05 E-502a78c3824d） |
| H10 | 页面路由 | FalconApp::launchPage → JSBridge | 页名 index/launchMode/multi-instance；`$falcon.loadPage` | 526 条页面路由/36 app；2,164 js.bin | `eval $falcon.loadPage fail!`；行为【未知】 | 【确证】静态（L4-05 E-459b85016bac；L5-00 E-88deedde0de0） |
| H11 | 主题选择 | JSGlobalProxy.themeName → YDALAPI → app JS | 主题字符串 → 多套实现 | 39 个 theme-* / 35 app；29 模块用 themeName | 未命中主题的默认分支仅样本可见 | 【确证】符号/原子；选择式【推断】/【未知】 |
| H12 | 渲染上屏 | Vue render → JQuick → greenui/Skia → DRM | 组件树/样式 → 帧缓冲 → VOP/DSI | 2× AR24 480×960；VOP dclk 31,264,000 Hz；DSI 2×420 Mbps | 首帧/合成失败路径【未知】 | 【确证】节点；渲染链【推断】（L0-03 E-a4238caa1790） |

## 4. 失败分支与回退

| 触发 | 机制（日志/脚本/反汇编） | 回退结果 | 实跑？ | 依据 |
|---|---|---|---|---|
| U-Boot `boot_fit` 失败 | bootcmd 转 `boot_android ${devtype} ${devnum}` | 走 Android boot flow（再失败进入减 tries） | 否【未知】 | L1-01 E-4e498d68942e |
| 两条引导路径都失败 | `dump_ab_data; boot_ab_decrease_tries`；仅当当前槽 successful_boot==0 且 tries≠0 才减 1 | 成功→`reset` 重启；失败→`reboot_recovery` | 否【未知】 | L1-03 E-a8ec68bd35aa |
| 进入 recovery | 按键/recovery 命令串，或 misc 0x4000 的 `boot-recovery`/`--rk_fwupdate`/`--factory_mode=whole` 或 `--factory_mode=small` | 启动独立 recovery.img（旧 4.8.3 用户态，C-021） | 否【未知】 | L1-03 E-9f4a867d5119、E-a8ec68bd35aa |
| miniapp 未写 Finish 或启动慢 | S01 `wait_miniapp_finish`：200 ms×最多 90 轮 ≈18 s，超时打印 `Waiting miniapp start timeout!` 后继续 | 后续服务仍会拉起，但整体推迟约 18 s（推断） | 否【未知】 | L2-05 E-3943acfa7123 |
| miniapp 退出/崩溃 | runDictPen shell 收尾退出 → guardian_run wait→sleep(1)→execvp 自重载→fork | 约 1 s 后新 shell+新 miniapp | 否【未知】；errno 残留时可能跳过 sleep(1) | L2-02 E-87cbe10e2135；L2-03 E-805439e713c2 |
| miniapp 短时间内反复崩溃 | runDictPen：15 s 窗口 `app_crash_count>5` 且 `SLOT != _r` → `update_engine --misc=clear; reboot` | 清 misc 后重启（recovery ramdisk 内同一段被注释） | 否【未知】 | L1-03 E-30d968b54b96；L2-03 E-805439e713c2 |
| run* 壳的 `killall -9` | 每个壳启动前先杀同名业务进程；S22 stop 分支 `killall guardian_run` 会连别的 guardian 一起杀 | 只影响脚本内声明的进程；后果未故障注入 | 否【未知】 | L2-03 E-805439e713c2；L2-02 |
| JS `$falcon.launchApp`/`loadPage` 失败 | libfalcon 有错误日志串 `eval $falcon.launchApp fail`、`eval $falcon.loadPage fail!` | 未见重试/降级字符串 → 回退策略【未知】 | 否【未知】 | L3-01 E-98367f90284b；L4-05 |
| 系统 JSAPI `.so` 装载/注册失败 | 仅有 loader 串与 dlsym 报错串；未见跳过或二次尝试逻辑 | 回退策略【未知】 | 否【未知】 | L4-01 E-7664d9f0eac0；L4-02 E-e4202cda6291 |
| 内置/陈旧 `.ko` 条目 | load_module.sh 57 条 insmod 中 17 个 `.ko` 不在盘；对应驱动多在 0.35–0.77 s 已 probe | 推断为失败但无日志；内核内置驱动继续可用 | 失败输出未采集【未知】 | L1-02 E-7f4b6c20ff20、E-df18be675707 |
| 无 guardian 的守护进程退出 | dbus、syslogd/klogd、dhcpcd、ntpd、dnsmasq、crond、input-event-daemon 等 10 类无 guardian 监管 | 无自动重启路径（静态推断）；input-event-daemon 退出还会使 rcS 返回/结束 | 否【未知】 | L2-02 E-8670ca50a8d4；L2-05 E-ead5beafac22 |

## 5. 未解问题（≥6）

1. 【未知】**U-Boot 实际路径**：本次究竟走 `boot_fit` 还是 `boot_android`、由 `uboot_a` 还是 `uboot_b` 执行、ATF/OP-TEE 版本为何；无串口日志，且用户态第一个脚本即关闭调试 UART。（L1-01；L1-05）
2. 【未知】**A/B 成功标记**：快照与活体两槽 `successful_boot` 都为 0、tries 都为 3；谁在何时把槽标记成功、启动成功后是否还走 boot_android，均无观测。recovery 真实触发与回退未实跑。（L1-03）
3. 【未知】**时间轴偏差机制**：printk 时间戳比 starttime tick 慢约 0.279 s 的根因（printk 时钟基准 vs boottime）未查内核源；任何毫秒级 SLO 需在两轴间换算并留误差。（L2-05；C-022）
4. 【未知】**libfalcon 装载 JSAPI 的时刻与顺序**：`__load_custom_jsapis` 的 dlopen/dlsym、core 17 个 init、secondary 12 个 init、13 个 jq 模块的注册顺序只有静态链；缺 ms 级日志，失败回退策略未知。（L4-01；L4-02；L4-04）
5. 【未知】**开机首个 app 的 appid 与 PrimaryStartup 分支**：dmesg 只有 preload/home 里程碑；「桌面 8080222437664451」是由调用者符号、PackageList 与 appid 常量表推断的，需一次带 appid 的启动日志确认；launchGuide/launchOcrPreview 的触发条件未证。（L4-05；L5-00）
6. 【未知】**`themeName` 的取值来源**：`JSGlobalProxy.themeName → YDALAPI::YSettingManagerModule::themeName()` 已定位符号，但该值的存储位置（sysconfig/SKU/配置）与开机取值未测；主题选择的 HTML 式布尔条件未反编译。（L4-01；L3-03；L5-00）
7. 【未知】**应用/页面钩子时序**：launchApp→onLaunch→onShow→onLoad 等钩子的真实顺序、同步/异步边界未验证；`eval $falcon.launchApp fail` 之后的行为未知。（L5-00；L4-05）
8. 【未知】**Finish 标志的写入者与时机**：L2-04 将写入者记为 miniapp，但未取得写入瞬间日志；S01 的 18 s 超时与后续服务延迟未做受控实验；该标志只查内容不查属主，属 /tmp 安全观察（L8-04）。（L2-04；L2-05；L8-04）
9. 【未知】**首帧与帧时序**：Vue render→JQuick→greenui/Skia→DRM 的链路为静态推断；`show logo start`、`home finish`、`bootComplete` 与真正首帧上屏的对应、GPU 合成、帧率、native View 树均未抓帧验证。（L5-00；L0-03）
10. 【未知】**故障注入空白**：guardian_run 恢复间隔、errno 残留 ECHILD 快路径、miniapp 崩溃计数守卫（>5 次/15 s）、无 guardian 守护不重启，全部只到静态/单次只读观测。（L2-02；L2-03）
11. 【未知】**app 自带的 JSAPI/business `.so` 装载时机**：运行日志证明 parentcontrol 在 02:07:36 被动态装载，但开机时哪个 app 的 `.so` 先装载、是否每个 app 首次使用时装载未测。（L5-11；L5-00）
12. 【未知】**项目期钩子对启动链的污染**：S99 两个钩子（`/userdata/rockchip-test/power_lost_test.sh`、`/userdisk/skip_re/skip_login.sh`）已被项目期内容覆盖并每次开机以 root 执行；原厂内容与原始时序影响未知，评估原厂启动链前须还原。另 `/etc/hosts`、CA 证书包的 bind 在快照中不存在、live 才见，建立者未知。（L2-05；L1-04）
13. 【未知】**日志与可观测性边界**：dmesg 缓冲在活体上会被覆盖/轮转，用户态只有 `/userdata/applog/YD_PEN_APP.log`（local7）与 zlog 文件；libfalcon 的 `[PMS]` 与启动日志是否落盘、在哪个文件，未逐项确认。

## 6. 与冲突台账 / 数字口径的回指

- **C-010（已登记）**：`/etc/fstab` 根行 ext2 rw,noauto 过期；运行态 erofs ro 由内核 cmdline 决定，根挂载不得据 fstab 推断。【确证】（L1-04 E-9b22c6927551）
- **C-022（已登记）**：printk 与 tick 轴差 ~0.279 s；本章跨轴值均标【推断】并写换算。【确证】（L2-05 E-c12a94792a1e）
- **C-020（已登记）**：`check_ota_version` 仍读 `/userdata/swap/swap.file`，实际 swap 在 `/userdisk/swap/swap.file`（512 MiB）。【确证】（L1-04 E-431214aff1d8）
- **C-021（已登记）**：recovery 用户态 4.8.3 与主 rootfs 4.8.7 不一致；恢复模式是第二套旧二进制。【确证】（L1-03 E-9f4a867d5119）
- **C-024（已登记）**：inventory 未计 `/data -> userdata`（顶层目录软链）；启动链以 live/tar 为准。【确证】（L1-04 E-047e3cd5ad6e）
- **C-025（已登记）**：libfalcon 的 QuickJS 是 DT_NEEDED 外部依赖（导入 90 符号），不是内嵌包装；本章采用 C-025 口径。【确证】（L3-01；L3-02）
- **C-038 / C-040（已登记）**：`falcon_jsapi=261` 的 jq 分量为 69 vs 68/67 的口径差；`falcon_events=24` 为白名单口径。本章只引总数值，不把 69/24 当完整集合。【确证】（L4-04；L4-03）
- **数字对账**：本章引用的 1750 键口径值逐项复读一致（cmdline 8、modules 42、init.d S 脚本 20、inittab 10、guardian 14/10,016 B、miniapp 0.76 s、miniapp over 1.999528 s、bootComplete 3.776003 s、offset 0.279 s、bt-manager 7.54 s、apps 38、js.bin 2,164、pages 526、有 pages 的 app 36、JSAPI 16/493 与 10/122、falcon 19,828、QuickJS 导出 401、预设 amr 39）。【确证】；本章不新增数字键，故无 Proposal。

## 7. 引用桶列表

| 桶 | 卡片（相对路径） | 本章使用的内容 | 代表 E-ID |
|---|---|---|---|
| L0-03 | [L0-03 显示与触摸](../L0-03-显示与触摸.md) | DRM/面板/帧缓冲/背光、miniapp 为 DRM master | E-a4238caa1790、E-4a828b62e616、E-c209420d81e0 |
| L1-01 | [L1-01 引导链](../L1-01-引导链.md) | 分区、FIT、bootcmd、init/rcS 入口、cmdline 回显 | E-e9f33f0d473b、E-78ec8d85c285、E-993d0d29252b、E-4e498d68942e、E-9b962e6f78b7、E-2299e22f3d0c、E-0f3b5c4ff473 |
| L1-02 | [L1-02 cmdline与内核模块](../L1-02-cmdline与内核模块.md) | 8-token cmdline、42 模块、三段 insmod、/proc/devices | E-940e0188401d、E-7f4b6c20ff20、E-df18be675707 |
| L1-03 | [L1-03 A-B与recovery](../L1-03-A-B与recovery.md) | AvbABData、A/B 一致性、recovery.img、bootcmd 回退 | E-32729620fcab、E-9f4a867d5119、E-b805c80635ae、E-f6c3f2e1e6af、E-a8ec68bd35aa、E-30d968b54b96 |
| L1-04 | [L1-04 文件系统与挂载](../L1-04-文件系统与挂载.md) | fstab、mount -a、by-name、/userdisk、swap、bind | E-0331053cc12e、E-3af2c26ce9b1、E-9b22c6927551、E-8e6dc89f6565、E-431214aff1d8、E-047e3cd5ad6e |
| L1-05 | [L1-05 调试与日志接口](../L1-05-调试与日志接口.md) | 调试 UART 关闭、console 链、syslogd/klogd、zlog、miniapp-dbg | E-82852737125c、E-4f6f63ad910e |
| L2-01 | [L2-01 init体系与init.d脚本](../L2-01-init体系与init.d脚本.md) | inittab、rcS、S01systeminit 启动总装、24 项清单 | E-c51d9c4796c9、E-2ede4d27d098、E-cd4ebb14ab72 |
| L2-02 | [L2-02 guardian_run守护模型](../L2-02-guardian_run守护模型.md) | guardian_run 反汇编、14 实例、无 guardian 清单 | E-87cbe10e2135、E-8670ca50a8d4、E-7dbc0c3fc325 |
| L2-03 | [L2-03 run*服务](../L2-03-run星服务.md) | run* 壳模型、runDictPen、LD_LIBRARY_PATH、崩溃守卫 | E-c6f2321d74a6、E-805439e713c2、E-514659aea6ea |
| L2-04 | [L2-04 常驻进程](../L2-04-常驻进程.md) | 14 个 guardian_run 实测、PID 链、权限与端口 | E-394a18162f72、E-f6672f6800a4 |
| L2-05 | [L2-05 启动时序与自启](../L2-05-启动时序与自启.md) | dmesg/tick 时间线、里程碑、轴差、S99 钩子 | E-18e5907daf66、E-ff4bce163d39、E-c12a94792a1e、E-3943acfa7123、E-e20462ae63ab、E-ead5beafac22 |
| L3-01 | [L3-01 libfalcon](../L3-01-libfalcon.md) | 10.5 MB 运行时、导出数、startApp/launchPage 链 | E-ae039abc78b4、E-98367f90284b、E-02abb4d9fb7d、E-2c5a68413f95 |
| L3-02 | [L3-02 libquickjs](../L3-02-libquickjs.md) | QuickJS 2020-07-05、BC_VERSION=1、加载/字节码格式 | E-e65d3c6a9708、E-f590b7139960、E-1f957f40c26a |
| L3-03 | [L3-03 libyddal平台层](../L3-03-libyddal平台层.md) | 16+5 库、四命名空间、HAL C ABI、ubus 垫片 | E-fabfcf50227e、E-32fa81a0e588、E-e46a531ebbd7、E-8092422b0e8f |
| L4-01 | [L4-01 JSAPI_core](../L4-01-JSAPI_core.md) | core 16 类/493、17 模块 init、themeName 方法 | E-bece98cbd990、E-7664d9f0eac0、E-8b9fcd748b7e |
| L4-02 | [L4-02 JSAPI_secondary](../L4-02-JSAPI_secondary.md) | secondary 10 类/122、12 模块 init、SecondaryStartupReady | E-e4202cda6291、E-855f361c6db4、E-71cdb147eefa |
| L4-03 | [L4-03 falcon_API事件样式](../L4-03-falcon_API事件样式.md) | 12 元素/24 事件/73 样式键/148 色的渲染合同 | （数字口径引用，详见该卡 §0） |
| L4-04 | [L4-04 jq模块](../L4-04-jq模块.md) | 13 个 jq C 模块、加载链、crypto/fs 口径（C-038） | E-c6c904da340e、E-01f38f5a1ac5、E-d9c109c2d051 |
| L4-05 | [L4-05 页面栈与路由](../L4-05-页面栈与路由.md) | startApp/createApp/launchPage、PrimaryStartup、页面栈、falcon:// | E-459b85016bac、E-502a78c3824d、E-f6db00ad0da7、E-83384a83ca7f |
| L4-06 | [L4-06 amr_manifest_cert](../L4-06-amr_manifest_cert.md) | .amr 8 键 manifest、cert MD5 清单、PMS 安装链 | E-ccef52efc8c1、E-20fb3d072e6e |
| L5-00 | [L5-00 应用通用框架](../L5-00-应用通用框架.md) | 38 app/2,164 js.bin/526 页面、生命周期、主题分支、渲染链 | E-e5199295fe31、E-91e08a9f67cf、E-88deedde0de0、E-69604cd443a9、E-c664ec1f27eb、E-7d89efcc590e、E-ad6c6bb510d0 |
| L5-11 | [L5-11 家长管控](../L5-11-家长管控.md) | 运行期 app JSAPI 动态装载日志与 /proc/222/maps | E-a598e09e69d2 |
| L5-15 / L5-24 / L5-31 / L5-38 | 听写 / 拍照朗读 / 下拉菜单 / 历史记录 | 按 themeName 选实现模块的样本 | （详见各卡 §2/§3） |
| L6-08 | [L6-08 configs与推理调用链](../L6-08-configs与推理调用链.md) | local_packages primary 两项（桌面/查词翻译） | E-aaad066e5266 |
| L8-04 | [L8-04 攻击面矩阵](../L8-04-攻击面矩阵.md) | `/tmp` 就绪标志只查存在性/内容的安全回指（LOC-5） | E-d782b3b4171d |

> 说明：本章引用的各源桶 manifest 均可由 `evidence/<桶>/manifest.json` 解析（含 4 个主题选路样本桶与 L8-04 安全回指，共 28 桶）；`E-…` 为内容寻址 ID（sha256 前 12 位）。L5-15/L5-24/L5-31/L5-38 仅作主题选路样本引用，具体 E-ID 见各卡。
