---
id: L1-02
layer: L1
title: cmdline与内核模块
rubric: F
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 内核命令行逐项、/proc/modules 全表、模块加载路径与参数、内置 vs 模块、/proc/devices、权限与启动时序（记录态快照）
owner: w1
reviewer: ""
evidence: evidence/L1-02/manifest.json
unknowns:
  - "未做模块插入/卸载/重载动态实验，refcnt 与 rmmod 路径未实测；depth 按关键项最低值收口为 II"
  - "driver_async_probe= 三个驱动的异步 probe 效果未验证（只确认参数与驱动名存在、探针日志时间）"
  - "loglevel=8 的运行时 console_loglevel 未采集（快照无 /proc/sys/kernel/printk）"
  - "内置驱动清单由“磁盘无 .ko + dmesg 探针早于模块加载窗口”推断；boot_a.img 未找到 IKCONFIG，缺内核 .config"
  - "load_module.sh 引用但磁盘不存在的 17 个 .ko 其 insmod 失败输出未采集；sc7a20_i2c、snd-soc-aw883xx 是否编译进内核未知"
  - "各模块参数运行时取值未采集（无 /sys/module/*/parameters）；仅 bes2600 no_dpd=1 有日志确证"
  - "模块签名/强制校验（CONFIG_MODULE_SIG_FORCE）与 LSM 状态无快照数据"
  - "bootenv.sh 期望 cmdline 含 serialno=，本快照 cmdline 无该 token，SN 环境变量是否为空未验证"
updated_at: 2026-12-15
---

# L1-02 cmdline与内核模块

> 快照 SNAP-2026-12-15｜rubric F（系统/服务/安全）｜记录态快照；全部证据在 [manifest](../evidence/L1-02/manifest.json)。文内 `E-<sha256[:12]>` 为内容寻址证据 ID，`E-` 均可解析到 sha256 与相对路径文件。
> 置信标注：**【确证】** = 快照原文/二进制/脚本直接可见；**【推断】** = 由确证材料推导但未直接观测；**【未知】** = 本快照无数据。

## 0. 结论速览

1. **内核是 Linux 5.10.160 aarch64，#6 SMP，构建于 2026-04-16 19:42:14 CST**，板型 `Rockchip RK3562 ORANGE LP4 V10 Board`，4 核、1 GiB 内存（dmesg 报 1048576K，meminfo MemTotal 1016288 kB）。【确证】（E-7c51622f692d、E-df18be675707、E-95fdd0fd5138）
2. **`/proc/cmdline` 只有 8 个 token**（`cmdline.txt` 与 dmesg 第 35 行逐字一致）：`earlycon=uart8250,mmio32,0xff210000 console=ttyFIQ0 ro rootwait loglevel=8 driver_async_probe=sdhci-dwcmshc,dwmmc_rockchip,rockchip-drm androidboot.slot_suffix=_a root=/dev/mmcblk0p9`。逐项解释见 §3。【确证】（E-940e0188401d）
3. **`/proc/modules` 42 个模块全部 `Live`，与 rootfs `/system/lib/modules` 的 42 个 `.ko` 一一对应**（名字把 `-` 归一为 `_` 后集合相等）；42 个 `.ko` 的 sha256 在 `inventory.json` 与服务器解包文件全等；vermagic 全部为 `5.10.160 SMP mod_unload aarch64`，共 4,526,544 字节、mode 0644、root:root。全表见 §4。【确证】（E-7f4b6c20ff20、E-bf1a7bb438c9、E-617241723fd0、E-e0d666e9f395）
4. **模块由三段脚本显式 `insmod`，不走 modprobe**：① `S01systeminit` 开头并行装 `hynitron_touch/dw9714/gc05a2`（dmesg 0.92–0.93 s 探针）；② `S01systeminit → S40network start &` 装 rfkill/cfg80211/mac80211 栈与 `bes2600`（dmesg 1.01–1.09 s，**唯一带实参 `no_dpd=1`**）；③ `S40load_modules → /usr/bin/load_module.sh` 在 dmesg 4.4656 s「start load modules」到 4.8957 s「end load modules」批量 insmod 其余模块。rootfs 无 `/etc/modprobe.d`，`/usr/lib/modules`（=`/lib/modules`）为空。【确证】（E-64d338ed4d4b、E-f7d392bda643、E-aa1216e69d57、E-df18be675707、E-e0d666e9f395）
5. **`load_module.sh` 有陈旧条目**：57 条 `insmod`（56 个不同文件名），其中 39 个在盘、**17 个不在盘**（`rk817_battery/charger`、`video_rkcif/rkisp`、`rknpu`、`led_control`、`rockchip_saradc`、`tcpm/tcpci/husb320`、`rga3`、`snd-soc-*` 等）。这些驱动多数已在 dmesg 0.35–0.77 s 完成 probe（早于任何 insmod 窗口）→ 为内核内置，脚本条目是残留/惰性失败。【确证】（E-cc2e1a92ea1c）；【推断】（失败输出未采集、内置判定见 §6）。
6. **17 个模块暴露参数，.modinfo 共 63 条参数（56 条 `parm=` + 7 条仅 `parmtype=`），去重后 59 个参数名**；运行时只有 `bes2600 no_dpd=1` 有确证（dmesg 第 595 行）。`/sys/module/*/parameters` 未采集，其余运行时取值未知。详见 §7。【确证】（E-617241723fd0、E-f7d392bda643、E-df18be675707）
7. **`/proc/devices` 共 29 条字符主设备 + 4 条块主设备**；模块相关主号：216 `rfcomm`、245 `mpp_service`（rk_vcodec）、246 `usbmon`、247 `bes2600_chrdev`；253 `ttyFIQ` 属内置 fiq_debugger。全表见 §8。【确证】（E-c00f5befd079）

## 1. 采集条件、原料与方法

### 1.1 快照与原料

| 原料（相对仓库） | 本卡用途 | 副本/证据 |
|---|---|---|
| `fw_dump/meta/cmdline.txt` | /proc/cmdline 逐项 | 01_cmdline（E-940e0188401d） |
| `fw_dump/meta/modules.txt` | /proc/modules 全表 | 02_proc_modules（E-7f4b6c20ff20） |
| `fw_dump/meta/devices.txt` | /proc/devices 全表 | 03_proc_devices（E-c00f5befd079） |
| `fw_dump/meta/uname.txt`、`version.txt` | 内核版本/构建信息 | 04_uname_version（E-7c51622f692d） |
| `fw_dump/meta/dmesg.txt`（3574 行，207,694 B） | 启动时序、cmdline 回显、模块/内置探针 | 11_dmesg_excerpts（E-df18be675707） |
| `fw_dump/meta/mounts.txt`、`device_tree_ls.txt`、`meminfo.txt`、`df.txt` | ro 挂载、DT 顶层节点、内存/根盘 | 15_mounts_dt_mem_df（E-95fdd0fd5138） |
| `fw_dump/proc_partitions.txt`、`by_name.txt`、`SHA256SUMS` | 分区表、by-name 链接、哈希核对 | 01_cmdline / 12_analysis_summary |
| `inventory.json`（4035 文件 / 1114 链接） | /system/lib/modules 42 个 .ko 的 sha256 与 mode | 10_modules_table（E-bf1a7bb438c9） |
| 服务器解包树 rootfs_x（system_a.img erofs） | 脚本正文（load_module.sh、S40network、S01systeminit、bootenv.sh）、.ko 的 .modinfo | 05–09、13、14（E-64d338ed4d4b…E-2d8a36711d6e） |
| `evidence/pilot/atlas_sample/C_hw.txt`、`F_proc.txt` | 前期摄像头/进程试点交叉参考（未作为本卡主证） | 见 pilot manifest |
| `fw_dump/boot_a.img`（与 boot_b.img 同哈希）、`SHA256SUMS` | 内核镜像内在定位：Linux version 串与 IKCONFIG 缺失 | 16_bootimg_scan（E-02b157cdec95） |

### 1.2 方法与可复现性

- 【确证】`meta/` 快照文件与 `fw_dump/SHA256SUMS` 逐一对勾：cmdline/modules/devices/uname/version/dmesg/mounts/device_tree_ls/meminfo/df 全部 MATCH（`proc_partitions.txt` 无清单条目，单独记录）。校验输出见 `scripts/build_local_evidence.py` 运行日志与各文件头部。
- 【确证】服务器解包树只读提取：`cat/sed/grep/strings` 与自写 `scripts/ko_modinfo.py`（解析 ELF `.modinfo`）；未写设备、未改配置；`bootenv.sh` 等脚本可复现命令见 `scripts/collect_remote.sh`（E-1456429ee85e）。
- 【确证】未重跑设备热插拔/卸载实验；所有运行态均为 SNAP-2026-12-15 已记录的 `/proc` 与 dmesg 快照。

### 1.3 深度取舍（why II）

- 【确证】本卡的关键项（cmdline 逐项、42 模块全表、加载时序、依赖、权限、/proc/devices）都有快照原文或静态 .ko 证据；但**模块生命周期状态切换（insmod→Live→rmmod）、参数运行时生效、driver_async_probe 并行效果**没有受控运行实验（只读快照约束），按 SPEC §2.1“卡级深度取关键项最低值”收口为 **II**。

## 2. 内核身份

| 项 | 值 | 依据 |
|---|---|---|
| kernel release | `5.10.160` | uname / version / dmesg L2（E-7c51622f692d） |
| uname | `Linux YoudaoDictionaryPen-<suffix> 5.10.160 #6 SMP Thu Apr 16 19:42:14 CST 2026 aarch64 GNU/Linux` | E-7c51622f692d（主机名后缀已遮） |
| 构建号/时间 | `#6 SMP`，Thu Apr 16 19:42:14 CST 2026 | E-7c51622f692d |
| 编译器 | aarch64-none-linux-gnu-gcc（GNU Toolchain for A-profile 10.3-2021.07）10.3.1 20210621；GNU ld 2.36.1.20210621 | E-7c51622f692d |
| 构建者/机 | `root@jenkins-2`（内核版本串固有字段） | E-7c51622f692d |
| 机器模型 | `Rockchip RK3562 ORANGE LP4 V10 Board`（DT model） | dmesg L3（E-df18be675707） |
| CPU | 4 核（CPU0–3，SMP 4 processors activated），aarch64 EL2 启动 | dmesg L31/L54–65（E-df18be675707） |
| 内存 | dmesg：`884064K/1048576K available`（5374K kernel code、1748K rwdata、1864K rodata、1152K init、420K bss、33440K reserved、131072K cma-reserved）；meminfo MemTotal 1016288 kB | dmesg L39；meminfo 前 16 行（E-95fdd0fd5138） |
| 根文件系统 | erofs，root inode nid 36，只读挂载于 179:9（`/dev/mmcblk0p9`）；df `/dev/root 2.2G 2.2G 0 100%` | dmesg L490–491、mounts、df（E-df18be675707、E-95fdd0fd5138） |

【确证】以上各字段均由快照原文直接读取；`5.10.160` 的 vermagic 在全部 42 个 .ko 中一致（E-617241723fd0）。

## 3. `/proc/cmdline` 逐项解释

原文（E-940e0188401d）：

```
earlycon=uart8250,mmio32,0xff210000 console=ttyFIQ0 ro rootwait loglevel=8 driver_async_probe=sdhci-dwcmshc,dwmmc_rockchip,rockchip-drm androidboot.slot_suffix=_a root=/dev/mmcblk0p9
```

- 【确证】共 8 个以空格分隔的 token；`fw_dump/meta/cmdline.txt` 的 sha256 = `2263f748c3963cba93e82ea4d1cc866ac23039c5bfd87f88b26b65a580a195fc`，与 SHA256SUMS 一致；dmesg 第 35 行 `[0.205045] Kernel command line: …` 后缀与之逐字相等（脚本核对 True）。

| # | token | 类型 | 内核语义（参数约定） | 本快照观测证据 | 置信 |
|---:|---|---|---|---|---|
| 1 | `earlycon=uart8250,mmio32,0xff210000` | 键值 | 早期控制台：8250 兼容 UART，MMIO32 寄存器基址 0xff210000；在设备驱动/真控制台就绪前输出启动日志 | dmesg L4 `earlycon: uart8250 at MMIO32 0x00000000ff210000 (options '')`；L5 `printk: bootconsole [uart8250] enabled`；L97 `bootconsole [uart8250] disabled`（真 console 接管后关闭）；DT 顶层有 `serial@ff210000` | 确证（日志）/ 推断（语义） |
| 2 | `console=ttyFIQ0` | 键值 | 指定内核 printk 输出控制台为 ttyFIQ0（Rockchip FIQ debugger tty） | dmesg L76 `Registered FIQ tty driver`；L93–95 fiq_debugger 探针（IRQ fiq/wakeup not found、NMI 安装失败）；L96 `printk: console [ttyFIQ0] enabled`；L98 `Registered fiq debugger ttyFIQ0`；`/proc/devices` 字符主号 253 `ttyFIQ`（E-c00f5befd079） | 确证 |
| 3 | `ro` | 标志 | 以只读方式挂载根文件系统 | dmesg L491 `VFS: Mounted root (erofs filesystem) readonly on device 179:9`；mounts.txt `/dev/mmcblk0p9 on / type erofs (ro,…)`；df `/` 100% 满 | 确证 |
| 4 | `rootwait` | 标志 | 根设备未就绪时无限等待（区别于 `rootdelay` 定长等待） | 时序：dwmmc 0.487 s → mmc0 控制器 0.521 s → mmcblk0 29.1 GiB 0.585 s → 分区 p1..p12 0.590 s → 根挂载 0.7707 s（E-df18be675707） | 推断（语义）/ 确证（时序） |
| 5 | `loglevel=8` | 键值 | 设置控制台 printk 级别阈值为 8（即 DEBUG 及以上都上控制台） | 仅见 dmesg L35 回显；快照未采 `/proc/sys/kernel/printk`，无法从日志区分哪些行走控制台 | 推断（语义）/ 未知（运行时值） |
| 6 | `driver_async_probe=sdhci-dwcmshc,dwmmc_rockchip,rockchip-drm` | 键值 | 列出允许异步 probe 的驱动名（Android/Rockchip 内核补丁约定），逗号分隔 3 个驱动 | dmesg 中三个驱动均在内核初始化早期出现：rockchip-drm L142；dwmmc_rockchip L265–268；mmc0 SDHCI(ff870000.mmc) L278，早于模块加载（≥0.92 s）；但“异步并行生效”无对照实验 | 确证（参数/驱动存在）/ 推断（异步效果） |
| 7 | `androidboot.slot_suffix=_a` | 键值 | bootloader 传入的 A/B 槽标识，`_a` 表示 A 槽 | `by_name.txt` 有 `system_a -> /dev/mmcblk0p9`、`system_b -> /dev/mmcblk0p10`、`boot_a -> p6`、`boot_b -> p7`；`/etc/profile.d/bootenv.sh` 读取 `/proc/cmdline` 并 `export SLOT`（正则以 `slot_suffix=` 截取）；root= 指向 p9 = system_a 与 `_a` 一致 | 确证（token/映射/用户态消费）/ 推断（内核不解析） |
| 8 | `root=/dev/mmcblk0p9` | 键值 | 根文件系统所在块设备：eMMC 第 9 分区 | dmesg L490 `erofs: (device mmcblk0p9): mounted with root inode @ nid 36`；L491 根设备 179:9；proc_partitions `179 9 2621440`（2,621,440 KiB = 2,684,354,560 B）；by-name `system_a -> /dev/mmcblk0p9`；mounts `/dev/mmcblk0p9 on / type erofs (ro,…)` | 确证 |

【确证】补充核对：cmdline 中**没有** `serialno=` token；而 `etc/profile.d/bootenv.sh` 第 1–4 行会 `export SN=$(expr "$STR" : ".*serialno=\(\S*\)")`（E-d5ee821d4e46）→ 本快照下 SN 环境变量大概率为空【推断】。同样，cmdline 未出现 `init=`，内核日志显示 `Run /sbin/init as init process`（dmesg L494）。

## 4. `/proc/modules` 全表（42 个模块）

【确证】表内 `size` 为内核 `modules.txt` 报告的模块核心大小（单位字节，不是 .ko 文件大小）；`refcnt` 为引用计数；`deps` 列为“使用该模块的持有者”（内核反向依赖列，末尾依原文保留/去掉逗号，`—` 表示 `-`）；`state` 全为 `Live`；`addr` 为模块基址。`.ko` 列与 `sha256[:12]` 来自 `inventory.json` / 服务器解包文件（两处哈希全等）。`modinfo depends` 为该模块自身声明的依赖（来自 `.modinfo`），与反向列互为印证。数据：E-bf1a7bb438c9、E-617241723fd0。

| # | 模块（/proc/modules 名） | size(B) | refcnt | holders（deps 列） | state | address | .ko 文件 / sha256[:12] | .modinfo depends | parm 条目数 |
|---:|---|---:|---:|---|---|---|---|---|---:|
| 1 | `fake_keys` | 16384 | 0 | — | Live | `0xffffffc000974000` | `fake_keys.ko` / `8abc96fb83c2` | — | 0 |
| 2 | `gs_da267` | 28672 | 0 | — | Live | `0xffffffc00094f000` | `gs-da267.ko` / `0ac2682e248c` | — | 0 |
| 3 | `dio4480` | 16384 | 0 | — | Live | `0xffffffc0008bb000` | `dio4480.ko` / `d17dff02f1c6` | — | 0 |
| 4 | `rk_vcodec` | 110592 | 0 | — | Live | `0xffffffc000958000` | `rk_vcodec.ko` / `a8b406585835` | — | 1 |
| 5 | `hci_uart` | 20480 | 1 | — | Live | `0xffffffc000902000` | `hci_uart.ko` / `ff15185196b8` | bluetooth | 0 |
| 6 | `usb_device_notify` | 16384 | 0 | — | Live | `0xffffffc0008d8000` | `usb_device_notify.ko` / `fad10e6e2e5c` | — | 0 |
| 7 | `xhci_plat_hcd` | 16384 | 0 | — | Live | `0xffffffc00087c000` | `xhci-plat-hcd.ko` / `538d279c5f0a` | usbcore,xhci-hcd | 0 |
| 8 | `xhci_hcd` | 122880 | 1 | xhci_plat_hcd | Live | `0xffffffc000930000` | `xhci-hcd.ko` / `9b8ba5acd4d8` | usbcore | 2 |
| 9 | `uvcvideo` | 86016 | 0 | — | Live | `0xffffffc00091a000` | `uvcvideo.ko` / `f7170eac8f9c` | usbcore | 6 |
| 10 | `usbmon` | 28672 | 0 | — | Live | `0xffffffc0008b3000` | `usbmon.ko` / `f732301da2ce` | usbcore | 0 |
| 11 | `usbhid` | 24576 | 0 | — | Live | `0xffffffc00090e000` | `usbhid.ko` / `60509c342ef5` | usbcore | 5 |
| 12 | `dwc3_of_simple` | 16384 | 0 | — | Live | `0xffffffc000909000` | `dwc3-of-simple.ko` / `e47c3253cb5d` | — | 0 |
| 13 | `dwc3` | 81920 | 0 | — | Live | `0xffffffc0008ed000` | `dwc3.ko` / `f8f29367c989` | udc-core,roles | 0 |
| 14 | `gspca_main` | 24576 | 0 | — | Live | `0xffffffc0008e1000` | `gspca_main.ko` / `043f03eb1d06` | usbcore | 1 |
| 15 | `usb_f_uvc` | 61440 | 0 | — | Live | `0xffffffc0008c8000` | `usb_f_uvc.ko` / `f456cb829029` | libcomposite,udc-core | 1 |
| 16 | `usb_f_mtp` | 24576 | 0 | — | Live | `0xffffffc000863000` | `usb_f_mtp.ko` / `08e60bfc182d` | udc-core,libcomposite | 0 |
| 17 | `snd_usb_audio` | 200704 | 0 | — | Live | `0xffffffc000881000` | `snd-usb-audio.ko` / `bdce457ae7da` | snd-usbmidi-lib,usbcore,snd-hwdep | 12 |
| 18 | `snd_usbmidi_lib` | 24576 | 1 | snd_usb_audio | Live | `0xffffffc000875000` | `snd-usbmidi-lib.ko` / `b196f9dee71e` | snd-rawmidi,usbcore | 0 |
| 19 | `snd_seq_midi` | 16384 | 0 | — | Live | `0xffffffc000699000` | `snd-seq-midi.ko` / `7e3acf446dca` | snd-seq-midi-event,snd-rawmidi | 2 |
| 20 | `snd_seq_midi_event` | 16384 | 1 | snd_seq_midi | Live | `0xffffffc000870000` | `snd-seq-midi-event.ko` / `c3660558b36d` | — | 0 |
| 21 | `snd_rawmidi` | 28672 | 2 | snd_usbmidi_lib, snd_seq_midi | Live | `0xffffffc00085b000` | `snd-rawmidi.ko` / `2398e7792779` | — | 0 |
| 22 | `snd_hwdep` | 16384 | 1 | snd_usb_audio | Live | `0xffffffc000840000` | `snd-hwdep.ko` / `69b68f362688` | — | 0 |
| 23 | `tcpc_husb320_cc` | 32768 | 0 | — | Live | `0xffffffc000852000` | `tcpc_husb320_cc.ko` / `18138ae9b688` | tcpci_core_cc | 0 |
| 24 | `tcpci_core_cc` | 45056 | 1 | tcpc_husb320_cc | Live | `0xffffffc0007a6000` | `tcpci_core_cc.ko` / `94336e971604` | — | 0 |
| 25 | `roles` | 16384 | 1 | dwc3 | Live | `0xffffffc00083b000` | `roles.ko` / `a9eb0e431dd5` | — | 0 |
| 26 | `typec_displayport` | 16384 | 0 | — | Live | `0xffffffc00086b000` | `typec_displayport.ko` / `c1bc2eecc5ba` | typec | 0 |
| 27 | `usb_f_fs` | 32768 | 0 | — | Live | `0xffffffc000832000` | `usb_f_fs.ko` / `18c4c2f1b933` | udc-core,libcomposite | 0 |
| 28 | `libcomposite` | 40960 | 3 | usb_f_uvc, usb_f_mtp, usb_f_fs | Live | `0xffffffc000847000` | `libcomposite.ko` / `2c9bfcdd58df` | udc-core | 0 |
| 29 | `udc_core` | 20480 | 5 | dwc3, usb_f_uvc, usb_f_mtp, usb_f_fs, libcomposite | Live | `0xffffffc0007a0000` | `udc-core.ko` / `bddd1062b1c1` | — | 0 |
| 30 | `usbcore` | 176128 | 8 | xhci_plat_hcd, xhci_hcd, uvcvideo, usbmon, usbhid, gspca_main, snd_usb_audio, snd_usbmidi_lib | Live | `0xffffffc000806000` | `usbcore.ko` / `0cc44663f90f` | — | 10 |
| 31 | `rfcomm` | 40960 | 2 | — | Live | `0xffffffc0006f7000` | `rfcomm.ko` / `b56924dd2bc1` | bluetooth | 3 |
| 32 | `bluetooth` | 327680 | 27 | hci_uart, rfcomm | Live | `0xffffffc0007b5000` | `bluetooth.ko` / `8d779e12b100` | rfkill | 3 |
| 33 | `typec` | 32768 | 1 | typec_displayport | Live | `0xffffffc000703000` | `typec.ko` / `d28256abdd96` | — | 0 |
| 34 | `bes2600` | 229376 | 0 | — | Live | `0xffffffc000767000` | `bes2600.ko` / `4e276e2bec09` | mac80211,rfkill-rk,cfg80211 | 0 |
| 35 | `mac80211` | 348160 | 1 | bes2600 | Live | `0xffffffc000711000` | `mac80211.ko` / `e26132a7a016` | cfg80211,libarc4 | 6 |
| 36 | `libarc4` | 16384 | 1 | mac80211 | Live | `0xffffffc00070c000` | `libarc4.ko` / `2fb351b2b1e5` | — | 0 |
| 37 | `cfg80211` | 258048 | 2 | bes2600, mac80211 | Live | `0xffffffc0006b7000` | `cfg80211.ko` / `b8a74e40412e` | rfkill | 3 |
| 38 | `rfkill_rk` | 28672 | 1 | bes2600 | Live | `0xffffffc0006aa000` | `rfkill-rk.ko` / `46f0709a0b68` | rfkill | 0 |
| 39 | `rfkill` | 20480 | 5 | bluetooth, cfg80211, rfkill_rk | Live | `0xffffffc00069f000` | `rfkill.ko` / `883cb5655066` | — | 1 |
| 40 | `hynitron_touch` | 233472 | 0 | — | Live | `0xffffffc00065f000` | `hynitron_touch.ko` / `d59456e96ba9` | — | 0 |
| 41 | `dw9714` | 20480 | 2 | — | Live | `0xffffffc000655000` | `dw9714.ko` / `32b8fcd82372` | — | 0 |
| 42 | `gc05a2` | 32768 | 2 | — | Live | `0xffffffc000648000` | `gc05a2.ko` / `30d96a0b820e` | — | 0 |

### 4.1 集合与依赖核对

- 【确证】`/proc/modules` 名字集合（42）与 `/system/lib/modules/*.ko`（42，`-`→`_`、去 `.ko`）相等，无缺失、无多余；42 个 .ko 的 sha256 在 `inventory.json` 与服务器解包文件逐一对勾一致（E-cc2e1a92ea1c）。
- 【确证】`/system/lib/modules` 共 4,526,544 字节、全部 mode 0644；`/lib -> usr/lib`，`/usr/lib/modules` 为空目录，`/vendor -> system` 符号链接，无 `/etc/modprobe.d`（E-e0d666e9f395、E-95fdd0fd5138…见 12 §1）。
- 【确证】`/proc/modules` 的 deps 列与 `.modinfo depends` 互证（节选）：`xhci_hcd` 被 `xhci_plat_hcd` 持有，而 xhci-plat-hcd.ko depends=`usbcore,xhci-hcd`；`udc_core` 被 `dwc3, usb_f_uvc, usb_f_mtp, usb_f_fs, libcomposite` 5 项持有（refcnt 5）；`libcomposite` 被 3 个 usb_f_* 持有（refcnt 3）；`usbcore` 被 8 项持有（refcnt 8）；`bluetooth` refcnt 27 但持有者只列 `hci_uart,rfcomm`（refcnt 还包含非模块引用/打开计数，如 socket）→ 不能把 refcnt 直接当持有者数【推断】；`cfg80211` 持有者 `bes2600,mac80211`，与 mac80211.ko depends=`cfg80211,libarc4`、bes2600.ko depends=`mac80211,rfkill-rk,cfg80211` 一致（E-bf1a7bb438c9、E-617241723fd0）。
- 【确证】个别模块 `refcnt>0` 但 deps 列为 `-`：`hci_uart`(1)、`dw9714`(2)、`gc05a2`(2)。说明存在非模块形态的引用（如内核/驱动内部引用）；其具体引用方本快照无 `/sys/module/*/hold` 数据，【未知】。
- 【推断】模块类型分布（按 .modinfo description 归类）：USB/Type-C 20、音频 6、蓝牙/WiFi 9、摄像头/影像 3（rk_vcodec/dw9714/gc05a2）、触摸/输入/传感器 3（hynitron_touch/fake_keys/gs_da267）、Type-C 模拟音频开关 1（dio4480），合计 42。

## 5. 模块从哪里被加载（时序与脚本）

### 5.1 三个加载入口

| 阶段 | 触发者 | 目标脚本 | 加载的模块 | 依据 |
|---|---|---|---|---|
| A 早期 insmod | `/etc/init.d/S01systeminit` start（606–650 行） | 直接 `insmod`（cd /system/lib/modules） | `hynitron_touch.ko &`、`dw9714.ko &`、`gc05a2.ko &`（行 612–614，后台并行） | E-aa1216e69d57、dmesg L507–527 |
| B WiFi 栈 | `S01systeminit` 行 645–646 → `/usr/bin/S40network start &` | `/usr/bin/S40network` start | `rfkill.ko`、`rfkill-rk.ko`、`cfg80211.ko`、`libarc4.ko`、`mac80211.ko`，随后按电量/DPD 时间戳走 `insmod_bes2600_dpd` 或 `insmod_bes2600_no_dpd` | E-f7d392bda643、dmesg L547–604 |
| C 批量 | `/etc/init.d/S40load_modules` start → `/usr/bin/load_module.sh` | `/usr/bin/load_module.sh` | 57 条 insmod（56 个不同文件名；其中 39 个在盘，17 个不在盘），并重复 insmod `typec.ko` 及 B 阶段已加载的 rfkill/cfg80211/mac80211 等 | E-64d338ed4d4b、E-cc2e1a92ea1c、dmesg L800–918 |

### 5.2 阶段 A：早期三模块（dmesg 0.92–0.93 s）

- 【确证】`S01systeminit` 在 start 开头执行 `insmod hynitron_touch.ko &`、`insmod dw9714.ko &`、`insmod gc05a2.ko &`（E-aa1216e69d57）。dmesg 在 0.92–0.93 s 出现对应探针：`dw9714 2-000c: probing...`（L507）、`gc05a2 2-0037: driver version: 00.01.01`（L513）、`[HYN]hynitron_driver_init: Enter`（L527）。
- 【确证】三者均在最终 `/proc/modules` 中（第 40–42 行，Live）。【推断】S40load_modules 的 `load_module.sh` 第 5 行再次 `insmod hynitron_touch.ko` 时因已加载而失败（不影响最终状态）。

### 5.3 阶段 B：S40network 与 bes2600 `no_dpd=1`（1.01–1.09 s）

- 【确证】`S40network start` 开头连续 `insmod`：`/system/lib/modules/{rfkill.ko, rfkill-rk.ko, cfg80211.ko, libarc4.ko, mac80211.ko}`。dmesg 对应时序：`[BT_RFKILL]/[WLAN_RFKILL]` 初始化 L547–561（0.9899–0.9972 s，wifi_chip_type = bes2600）→ cfg80211 载入 regulatory 证书 L562–565（1.0108 s，regulatory.db 加载失败 -2）→ 无线栈继续到 `time_duration:302600` L594 → `insmod bes2600.ko with no_dpd=1` L595（1.0771 s）→ `Driver: bes2600.ko version :bes2600_0.3.4_2025.0102` L598（1.0912 s）→ `bes2600_chrdev_init done` L603、`bes2600_sdio_on enter` L604。
- 【确证】`time_duration:302600`（秒，约 3.50 天）< 604800（7 天）→ 脚本走 `else` 分支 `insmod_bes2600_no_dpd`：先 `echo insmod bes2600.ko with no_dpd=1 > /dev/kmsg`（即 L595），再执行 `insmod /vendor/lib/modules/bes2600.ko no_dpd=1 &`。`/vendor` 是指向 `system` 的符号链接（E-e0d666e9f395）→ 实际落到 `/system/lib/modules/bes2600.ko`【推断：路径解析】。
- 【确证】`no_dpd=1` 是本快照唯一有日志确证的模块加载实参；bes2600.ko 的 `.modinfo` 只给出 `parmtype=no_dpd:int`、`parmtype=fw_type:int`（无对应 `parm=` 说明串），确认 `no_dpd` 为 int 型参数。

### 5.4 阶段 C：S40load_modules 窗口（4.4656–4.8957 s，历时 0.430 s）

| dmesg 原行 | 时间 (s) | 事件（节选） | 对应模块/驱动 | 置信 |
|---:|---:|---|---|---|
| L800 | 4.465624 | `start load modules---`（load_module.sh 首行 echo 到 /dev/kmsg） | 窗口开始 | 确证 |
| L801–806 | 4.524530 | `Bluetooth: Core ver 2.22` / `NET: Registered protocol family 31` 等 | bluetooth.ko（4.52 s 才加载，证明与 B 阶段时序分离） | 确证 |
| L807–809 | 4.533967 | `Bluetooth: RFCOMM TTY layer initialized` / `RFCOMM ver 1.11` | rfcomm.ko | 确证 |
| L810–812 | 4.561814 | `usbcore: registered new interface driver usbfs/hub`、`registered new device driver usb` | usbcore.ko | 确证 |
| L813–846 | 4.608753–4.730540 | `tcpc_class_init (2.0.15_G)`、`husb320 0-0021: … device id=0x10 … probe successfully` | tcpc_husb320_cc.ko / tcpci_core_cc.ko / usbcore 栈 | 确证 |
| L847 | 4.763880 | `usbcore: registered new interface driver snd-usb-audio` | snd-usb-audio.ko | 确证 |
| L848 | 4.776357 | `gspca_main: v2.14.0 registered` | gspca_main.ko | 确证 |
| L849–850 | 4.799016 | `usbcore: registered new interface driver usbhid` / `usbhid: USB HID core driver` | usbhid.ko | 确证 |
| L851–852 | 4.808148 | `usbcore: registered new interface driver uvcvideo` / `USB Video Class driver (1.1.1)` | uvcvideo.ko | 确证 |
| L853 | 4.821237 | `youdao,usb_device_notify adb_mtp_notify: usb_device_notify_probe` | usb_device_notify.ko | 确证 |
| L854–855 | 4.825684 | `Bluetooth: HCI UART driver ver 2.3` / `protocol H4 registered` | hci_uart.ko | 确证 |
| L856–876 | 4.830852–4.837738 | `mpp_service mpp-srv: probe start … probe success`（mpp_jpgdec/mpp_rkvdec2 子设备） | rk_vcodec.ko（含 `mpp_service` 字符串与 `mpp_dev_debug` 参数；`/proc/devices` 245 mpp_service） | 确证（日志+字符串）/ 推断（归属） |
| L877–916 | 4.870371–4.890466 | `[MIR3DA] mir3da_dev_init … Found Gsensor MIR3DA ! … thzy end mir3da_probe`、input `gsensor_wakeup/gsensor_xyz/gsensor_orient` | gs-da267.ko（含 mir3da_dev_* 符号；load_module.sh 中位于 fake_keys 之前） | 确证（日志+符号）/ 推断（归属） |
| L917 | 4.894770 | `input: fake-keys as /devices/virtual/input/input9` | fake_keys.ko | 确证 |
| L918 | 4.895653 | `end load modules---` | 窗口结束 | 确证 |

- 【推断】部分模块加载时无独立 printk（如 typec、roles、typec_displayport、usbmon、usb_f_*、snd-* 子模块等），单条 dmesg 无法逐一配时；其 `Live` 状态由 `/proc/modules` 快照确证。
- 【推断】B 阶段已加载的 rfkill/rfkill-rk/cfg80211/libarc4/mac80211 在 load_module.sh 中被再次 insmod（脚本第 11–17 行）→ 因模块已在内核中，后续 insmod 失败（dmesg 无重复注册日志，cfg80211 仅在 1.01 s 打印一次）；`typec.ko` 在 load_module.sh 中出现两次（第 9、25 行）同理。

### 5.5 `load_module.sh` 静态审计：57 条 insmod、17 个缺失 .ko

- 【确证】脚本共 57 条 `insmod` 语句，涉及 56 个不同文件名；`/system/lib/modules` 在盘 42 个 .ko。两者对勾：脚本引用的 56 个名字中 **39 个在盘、17 个不在盘**；在盘未被脚本提及的 3 个是 `bes2600.ko`、`dw9714.ko`、`gc05a2.ko`（分别由 S40network / S01systeminit 加载）。
- 【确证】17 个缺失 .ko（脚本引用了但磁盘不存在）：`husb320.ko, led_control.ko, rga3.ko, rk817_battery.ko, rk817_charger.ko, rk_fiq_debugger.ko, rknpu.ko, rockchip_saradc.ko, sc7a20_i2c.ko, snd-soc-aw883xx.ko, snd-soc-rockchip-multicodecs.ko, snd-soc-rockchip-sai.ko, tcpci.ko, tcpci_husb311.ko, tcpm.ko, video_rkcif.ko, video_rkisp.ko`（E-cc2e1a92ea1c §2）。
- 【推断】脚本顺序 insmod 这些缺失文件时，insmod 会以“文件不存在”失败并向 stderr 报错；dmesg 只收内核日志，快照未见这些 stderr（脚本由 init 非交互执行）。它们的存在不改变最终模块集合（`/proc/modules` 42 个全在盘）。
- 【推断】缺失清单中的 `rk817_battery/rk817_charger/rk_fiq_debugger/video_rkcif/video_rkisp/rknpu/led_control/rga3/rockchip_saradc/snd-soc-rockchip-*` 多数已在 dmesg 早期（<0.8 s）出现探针 → 已编译进内核镜像；而 `sc7a20_i2c.ko`、`snd-soc-aw883xx.ko` 在 dmesg 中无命中，`tcpci/tcpm/husb320` 等被 in-tree 的 `tcpc_husb320_cc/tcpci_core_cc` 组合替代，实际能力【未知】。

### 5.6 其它脚本中的模块引用（静态，未在本快照证实执行）

- 【确证】`usr/bin/npu_init`：`insmod /lib/modules/rknpu.ko`（该路径为空目录，文件不在盘）；`rmmod /lib/modules/rknpu.ko`。
- 【确证】`usr/bin/bt_init.sh`：尝试 `insmod /usr/lib/modules/hci_uart.ko`、`/usr/bin/hci_uart.ko`、`/system/lib/modules/hci_uart.ko`（前两处不在盘，第三处存在；且 `rmmod hci_uart`）。
- 【确证】`usr/bin/runBluez`：`insmod /lib/modules/rfcomm.ko`、`/lib/modules/skwbt.ko` 与 `/system/lib/modules/rfcomm.ko`、`skwbt.ko`（skwbt.ko 不在盘）。
- 【确证】`usr/bin/system_post_wakeup`：多处 `insmod 8723ds.ko`（不在盘；本机 wifi 为 bes2600）。
- 以上均来自 E-2d8a36711d6e；它们在本次快照是否被调用【未知】，且不影响 `/proc/modules` 的最终 42 项。

## 6. 内置 vs 模块

### 6.1 判定规则

- 【确证】“模块”= 出现在 `/proc/modules`（且 `.ko` 在 `/system/lib/modules`）的 42 项；其余驱动均为内核镜像内置或未加载。
- 【推断】判定内置的两条互证：① 该驱动在 dmesg 的探针/注册行发生在最早的 insmod（0.92 s）之前；② 磁盘无同名 `.ko`、`/proc/modules` 无同名模块（且 `load_module.sh` 即便写了该名字也因无文件无法加载）。
- 【确证】内核 `.config` 不可得：`boot_a.img`（33,554,432 B，sha256 `6c77adc0f911…`，与 boot_b.img 相同）中 `Linux version 5.10` 串在偏移 5569346 找到（版本串与 dmesg L2 一致），但搜索 `IKCFG_ST` 命中 0、`CONFIG_MODULES` 命中 0、gzip 魔数命中 0 → 镜像未内嵌压缩配置（E-02b157cdec95、E-7b95e06d7855），无法给出 `=y` 的配置级证明；`/proc/config.gz` 也不在快照。

### 6.2 内置驱动证据表（dmesg 早于模块加载窗口）

| 驱动/子系统 | dmesg 证据（原行） | 时间 (s) | 磁盘 .ko | 判定 |
|---|---|---:|---|---|
| fiq_debugger（ttyFIQ0） | L76 Registered FIQ tty driver；L93–98 fiq_debugger 探针 + `console [ttyFIQ0] enabled` | 0.304–0.359 | 无（load_module.sh 写 rk_fiq_debugger.ko，但无此文件） | 内置【推断】 |
| rockchip-drm / dw-mipi-dsi / panel_simple | L142–143 bound ff400000.vop、dsi probe -517；L331 panel_simple_probe；L593 DSI 带宽 | 0.420 / 0.701 / 1.071 | 无 | 内置【推断】 |
| sdhci + sdhci-pltfm（ff870000.mmc） | L259–262 sdhci 驱动注册；L278 mmc0 SDHCI controller on ff870000.mmc using ADMA | 0.485–0.521 | 无（cmdline 异步列表含 sdhci-dwcmshc） | 内置【推断】 |
| dwmmc_rockchip（ff890000.mmc） | L265–268 IDMAC/Version 270a/irq 46 | 0.487–0.488 | 无（cmdline 异步列表含 dwmmc_rockchip） | 内置【推断】 |
| rk817-codec / rk817-charger / rk817-battery | L269 DMA mask；L338 rk817-charger；L344 rk817-battery probe | 0.493 / 0.705 / 0.715 | 无（脚本写 rk817_battery/charger.ko） | 内置【推断】 |
| rkcif（video_rkcif） | L181–183 `rkcif driver version: v00.02.00` | 0.474 | 无（脚本写 video_rkcif.ko） | 内置【推断】 |
| rkisp（video_rkisp） | L239–241 `rkisp_hw ff3f0000.isp` probe | 0.479 | 无（脚本写 video_rkisp.ko） | 内置【推断】 |
| rga2（rga3.ko 缺失） | L305–307 `rga: rga2 hardware loaded successfully, hw_version:3.6.92812` | 0.677 | 无（脚本写 rga3.ko） | 内置【推断】 |
| RKNPU | L471–473 `RKNPU ff300000.npu` iommu mode | 0.763 | 无（脚本写 rknpu.ko） | 内置【推断】 |
| led_control | L341–343 `led_control_probe() …`、input led_control | 0.714 | 无（脚本写 led_control.ko） | 内置【推断】 |
| SAI / rk817 声卡 | L489 ALSA `#0: ff800000.sai-rk817-hifi` | 0.769 | 无（脚本写 snd-soc-rockchip-sai.ko） | 内置【推断】 |
| watchdog / mmc rpmb / gpio / pinctrl / clocks | L503 watchdog stop；L284 `mmcblk0rpmb … chardev (248:0)`；L87–92 gpio/pinctrl；L503 前后 | 0.3–0.9 | 无 | 内置【推断】 |

- 【确证】以上各行的 dmesg 文本均在 E-df18be675707 可查（原文行号）。
- 【确证】`/proc/devices` 中 `226 drm`、`253 ttyFIQ`、`245 mpp_service`、`248 rpmb` 与上表对应；`245 mpp_service` 则由 rk_vcodec.ko 在 4.83 s 注册（模块，不是内置）。

## 7. 模块参数（`.modinfo` 全表 + 运行时）

### 7.1 统计与口径

- 【确证】42 个 `.ko` 全部含 `.modinfo`；`vermagic=5.10.160 SMP mod_unload aarch64` 42/42 一致；`intree=Y` 出现在可见块中（除 bes2600 两段 license/description 重复外无异常）。
- 【确证】17 个模块暴露参数：14 个带 `parm=` 说明条目（共 56 条），另 3 个只有 `parmtype=`（bes2600：no_dpd:int、fw_type:int；gs-da267：dbg_level:int；usb_f_mtp：mtp_tx_reqs:uint、mtp_tx_req_len:uint、mtp_rx_req_len:uint）；usbcore 另有 parmtype-only `nousb:bool`。因此参数条目合计 56+7=63，去重参数名 59。
- 【确证】参数计数来源：E-617241723fd0（`scripts/ko_modinfo.py` 解析 ELF `.modinfo`）；汇总 E-cc2e1a92ea1c §3。

### 7.2 参数全表（63 条：56 条 parm= + 7 条 parmtype-only）

| 模块（.ko） | 参数名 | 类型（parmtype） | .modinfo 说明 |
|---|---|---|---|
| `bes2600` | `no_dpd` | int | （.modinfo 仅见 parmtype） |,| `bes2600` | `fw_type` | int | （.modinfo 仅见 parmtype） |,| `bluetooth` | `enable_ecred` | bool | Enable enhanced credit flow control mode |,| `bluetooth` | `disable_ertm` | bool | Disable enhanced retransmission mode |,| `bluetooth` | `disable_esco` | bool | Disable eSCO connection creation |,| `cfg80211` | `cfg80211_disable_40mhz_24ghz` | bool | Disable 40MHz support in the 2.4GHz band |,| `cfg80211` | `ieee80211_regdom` | charp | IEEE 802.11 regulatory domain code |,| `cfg80211` | `bss_entries_limit` | int | limit to number of scan BSS entries (per wiphy, default 1000) |,| `gs-da267` | `dbg_level` | int | （.modinfo 仅见 parmtype） |,| `gspca_main` | `debug` | int | 1:probe 2:config 3:stream 4:frame 5:packet 6:usbi 7:usbo |,| `mac80211` | `ieee80211_default_rc_algo` | charp | Default rate control algorithm for mac80211 to use |,| `mac80211` | `probe_wait_ms` | int | Maximum time(ms) to wait for probe response before disconnecting (reason 4). |,| `mac80211` | `beacon_loss_count` | int | Number of beacon intervals before we decide beacon was lost. |,| `mac80211` | `max_probe_tries` | int | Maximum probe tries before disconnecting (reason 4). |,| `mac80211` | `max_nullfunc_tries` | int | Maximum nullfunc tx tries before disconnecting (reason 4). |,| `mac80211` | `minstrel_vht_only` | bool | Use only VHT rates when VHT is supported by sta. |,| `rfcomm` | `l2cap_ertm` | bool | Use L2CAP ERTM mode for connection |,| `rfcomm` | `channel_mtu` | int | Default MTU for the RFCOMM channel |,| `rfcomm` | `disable_cfc` | bool | Disable credit based flow control |,| `rfkill` | `default_state` | uint | Default initial state for all radio types, 0 = radio off |,| `rk_vcodec` | `mpp_dev_debug` | uint | bit switch for mpp debug information |,| `snd-seq-midi` | `input_buffer_size` | int | Input buffer size in bytes. |,| `snd-seq-midi` | `output_buffer_size` | int | Output buffer size in bytes. |,| `snd-usb-audio` | `skip_validation` | bool | Skip unit descriptor validation (default: no). |,| `snd-usb-audio` | `use_vmalloc` | bool | Use vmalloc for PCM intermediate buffers (default: yes). |,| `snd-usb-audio` | `delayed_register` | array of charp | Quirk for delayed registration, given by id:iface, e.g. 0123abcd:4. |,| `snd-usb-audio` | `quirk_alias` | array of charp | Quirk aliases, e.g. 0123abcd:5678beef. |,| `snd-usb-audio` | `autoclock` | bool | Enable auto-clock selection for UAC2 devices (default: yes). |,| `snd-usb-audio` | `ignore_ctl_error` | bool | Ignore errors from USB controller for mixer interfaces. |,| `snd-usb-audio` | `device_setup` | array of int | Specific device setup (if needed). |,| `snd-usb-audio` | `pid` | array of int | Product ID for the USB audio device. |,| `snd-usb-audio` | `vid` | array of int | Vendor ID for the USB audio device. |,| `snd-usb-audio` | `enable` | array of bool | Enable USB audio adapter. |,| `snd-usb-audio` | `id` | array of charp | ID string for the USB audio adapter. |,| `snd-usb-audio` | `index` | array of int | Index value for the USB audio adapter. |,| `usb_f_mtp` | `mtp_tx_reqs` | uint | （.modinfo 仅见 parmtype） |,| `usb_f_mtp` | `mtp_tx_req_len` | uint | （.modinfo 仅见 parmtype） |,| `usb_f_mtp` | `mtp_rx_req_len` | uint | （.modinfo 仅见 parmtype） |,| `usb_f_uvc` | `trace` | uint | Trace level bitmask |,| `usbcore` | `autosuspend` | int | default autosuspend delay |,| `usbcore` | `use_both_schemes` | bool | try the other device initialization scheme if the first one fails |,| `usbcore` | `old_scheme_first` | bool | start with the old device initialization scheme |,| `usbcore` | `initial_descriptor_timeout` | int | initial 64-byte descriptor request timeout in milliseconds (default 5000 - 5.0 seconds) |,| `usbcore` | `blinkenlights` | bool | true to cycle leds on hubs |,| `usbcore` | `authorized_default` | int | Default USB device authorization: 0 is not authorized, 1 is authorized, 2 is authorized for internal devices, -1 is authorized except for wireless USB (default, old behaviour) |,| `usbcore` | `usbfs_memory_mb` | uint | maximum MB allowed for usbfs buffers (0 = no limit) |,| `usbcore` | `usbfs_snoop_max` | uint | maximum number of bytes to print while snooping |,| `usbcore` | `usbfs_snoop` | bool | true to log all usbfs traffic |,| `usbcore` | `quirks` | — | Add/modify USB quirks by specifying quirks=vendorID:productID:quirks |,| `usbcore` | `nousb` | bool | （.modinfo 仅见 parmtype） |,| `usbhid` | `quirks` | array of charp | Add/modify USB HID quirks by specifying  quirks=vendorID:productID:quirks where vendorID, productID, and quirks are all in 0x-prefixed hex |,| `usbhid` | `ignoreled` | uint | Autosuspend with active leds |,| `usbhid` | `kbpoll` | uint | Polling interval of keyboards |,| `usbhid` | `jspoll` | uint | Polling interval of joysticks |,| `usbhid` | `mousepoll` | uint | Polling interval of mice |,| `uvcvideo` | `timeout` | uint | Streaming control requests timeout |,| `uvcvideo` | `trace` | uint | Trace level bitmask |,| `uvcvideo` | `quirks` | uint | Forced device quirks |,| `uvcvideo` | `nodrop` | uint | Don't drop incomplete frames |,| `uvcvideo` | `hwtimestamps` | uint | Use hardware timestamps |,| `uvcvideo` | `clock` | — | Video buffers timestamp clock |,| `xhci-hcd` | `quirks` | ullong | Bit flags for quirks to be enabled as default |,| `xhci-hcd` | `link_quirk` | int | Don't clear the chain bit on a link TRB |

【确证】表中“类型”取自同模块 `.modinfo` 的 `parmtype=<名>:<类型>`；无对应 parmtype 时标 `—`（原始 `.modinfo` 未给出）。
### 7.3 运行时传参证据

- 【确证】`bes2600 no_dpd=1`：S40network `insmod_bes2600_no_dpd()` 执行 `insmod /vendor/lib/modules/bes2600.ko no_dpd=1 &`；dmesg L595（1.077095 s）由该函数 `echo … > /dev/kmsg` 打出 `insmod bes2600.ko with no_dpd=1`；L594 打出 `time_duration:302600`（分支判据）。`/vendor` → `system`（E-e0d666e9f395）。
- 【推断】bes2600 有 `fw_type`（int）参数，但本快照无任何 `fw_type=` 传参日志。
- 【未知】其余 58 个参数名的运行时取值均未采集（快照无 `/sys/module/*/parameters`）；不能假定默认值就是实际值。

## 8. `/proc/devices`（meta/devices.txt 全表）

【确证】原文见 E-c00f5befd079：字符设备 29 行（25 个不同主号）、块设备 4 行（4 个主号）。`/proc/devices` 只列已注册主号，不列次设备号/节点权限。

### 8.1 Character devices（29 行）

| major | 名称 | 备注（依据本卡其它证据的归属） |
|---:|---|---|
| 1 | `mem` | 内存字符设备 |
| 4 | `/dev/vc/0` | 虚拟终端 / 串口（vc/0、tty、ttyS 共用主号 4） |
| 4 | `tty` | 虚拟终端 / 串口（vc/0、tty、ttyS 共用主号 4） |
| 4 | `ttyS` | 虚拟终端 / 串口（vc/0、tty、ttyS 共用主号 4） |
| 5 | `/dev/tty` | tty / console / ptmx（共用主号 5） |
| 5 | `/dev/console` | tty / console / ptmx（共用主号 5） |
| 5 | `/dev/ptmx` | tty / console / ptmx（共用主号 5） |
| 7 | `vcs` | vcs 虚拟控制台 |
| 10 | `misc` | misc 杂项 |
| 13 | `input` | input 输入子系统 |
| 81 | `video4linux` | video4linux |
| 89 | `i2c` | i2c |
| 116 | `alsa` | alsa 声卡 |
| 128 | `ptm` | ptm |
| 136 | `pts` | pts |
| 180 | `usb` | usb |
| 189 | `usb_device` | usb_device |
| 216 | `rfcomm` | rfcomm.ko（Bluetooth RFCOMM TTY） |
| 226 | `drm` | drm（rockchip-drm） |
| 245 | `mpp_service` | mpp_service（rk_vcodec.ko 注册；dmesg L856） |
| 246 | `usbmon` | usbmon.ko |
| 247 | `bes2600_chrdev` | bes2600_chrdev（bes2600.ko；dmesg L603） |
| 248 | `rpmb` | rpmb（dmesg L284：mmcblk0rpmb chardev 248:0） |
| 249 | `watchdog` | watchdog |
| 250 | `iio` | iio |
| 251 | `media` | media |
| 252 | `rtc` | rtc |
| 253 | `ttyFIQ` | ttyFIQ（fiq_debugger；dmesg L96/L98） |
| 254 | `gpiochip` | gpiochip |

### 8.2 Block devices（4 行）

| major | 名称 |
|---:|---|
| 1 | `ramdisk` |
| 7 | `loop` |
| 179 | `mmc` |
| 259 | `blkext` |

- 【确证】block `179 mmc` 对应 `/proc/partitions` 的 `mmcblk0` 与 p1–p12；`259 blkext` 覆盖扩展块设备号段（p10–p12 为主号 179）；`1 ramdisk` 即 dmesg L144 `brd: module loaded`；`7 loop` 对应 dmesg L145 `loop: module loaded`。
- 【确证】与模块直接绑定的字符主号：216 `rfcomm`（rfcomm.ko，Live）、246 `usbmon`（usbmon.ko，Live）、247 `bes2600_chrdev`（bes2600.ko，Live，dmesg L603 `bes2600_chrdev_init done`）、245 `mpp_service`（rk_vcodec.ko，Live，dmesg L856–876）。253 `ttyFIQ` 为内置 fiq_debugger（§6）。

## 9. 权限、身份与安全边界（rubric F）

- 【确证】模块文件权限：`/system/lib/modules/*.ko` 在 `inventory.json` 中全部 `0o644`；服务器 `ls -l` 显示属主 root:root（42 个 .ko，无 setuid/可执行位）。
- 【确证】模块加载由 `/etc/init.d/S01systeminit`、`S40load_modules → /usr/bin/load_module.sh`、`/usr/bin/S40network` 以根身份执行（init 为 PID 1 root；脚本无 `su`/降权；`insmod` 需要 CAP_SYS_MODULE）。
- 【确证】根文件系统 `/` 为 erofs 只读（cmdline `ro`；dmesg L491；mounts `ro,relatime,user_xattr,acl,cache_strategy=readaround`）；可写分区 `/userdata`（p11 ext4，/dev/mmcblk0p11 247M 用 68%）、`/userdisk`（p12 ext4，24G 用 60%）不含任何 .ko。→ 模块二进制位于只读 system 分区，不能在运行期被普通写入替换。【确证】（E-95fdd0fd5138）+【推断】（替换需 remount/刷分区，属写操作，本快照未验证）。
- 【确证】加载机制为脚本内显式 `insmod`（绝对/相对路径），rootfs 无 `/etc/modprobe.d`、无 modules.dep/alias 索引（`/usr/lib/modules` 为空目录）；不存在 modprobe 的自动依赖解析与 blacklist。
- 【确证】`/proc/modules` 42 项 state 全 Live；未加载模块为 0（在盘 .ko 集合 == 已加载集合，42==42）。
- 【未知】`CONFIG_MODULE_SIG`/`CONFIG_MODULE_SIG_FORCE`、LSM（SELinux/AppArmor 等）、`/proc/sys/kernel/modules_disabled`、`/proc/sys/kernel/kptr_restrict`、模块地址随机化（KASLR）均未采集（meta 无对应文件）。
- 【确证】`androidboot.slot_suffix=_a` 被 `/etc/profile.d/bootenv.sh` 读取为 `SLOT` 环境变量；同一脚本还会从 `serialno=` 提取 `SN`（本快照 cmdline 无 serialno=，见 §3）。E-d5ee821d4e46。

## 10. 启动 / 模块生命周期时序（状态机视角）

| 阶段 | t (s) | 事件 | 依据 | 置信 |
|---|---:|---|---|---|
| S0 内核自举（内置） | 0.148–0.770 | 版本打印 L2 → earlycon L4 → cmdline L35 → fiq/ttyFIQ0 L96 → 内置驱动 probe（drm/sdhci/dwmmc/rk817/rkcif/rkisp/rga/RKNPU…）→ mmc 枚举 → erofs 根只读挂载 L490–491 | E-df18be675707 | 确证 |
| S1 进入用户态 | 0.784806 | `Run /sbin/init as init process`（L494）；随后 rcS 依次执行 S?? 脚本 | dmesg L494；init 顺序见 L2-04 卡（`evidence/L2-04/03_initd.txt`） | 确证 |
| S2 早期模块 | ~0.92–0.93（探针 L507/513/527） | S01systeminit 行 612–614 后台 `insmod` hynitron_touch / dw9714 / gc05a2 | E-aa1216e69d57、E-df18be675707 | 确证 |
| S3 WiFi 模块 | 0.9899–1.0927 | S40network：rfkill/rfkill-rk/cfg80211/libarc4/mac80211 → bes2600（no_dpd=1）→ chrdev/sdio_on | E-f7d392bda643、dmesg L547–604 | 确证 |
| S4 批量模块 | 4.4656–4.8957 | S40load_modules → load_module.sh：bluetooth/rfcomm/usbcore/tcpc/snd-usb/uvc/gspca/hid/device_notify/hci_uart/rk_vcodec/gs-da267/fake_keys 等 → end load modules | E-64d338ed4d4b、dmesg L800–918 | 确证 |
| S5 快照时刻（uptime≈22 min） | — | `/proc/modules` 42 项全部 Live，与在盘 42 个 .ko 集合相等；`/proc/devices` 29+4 主号 | E-7f4b6c20ff20、E-c00f5befd079 | 确证 |

- 【推断】状态机：`未加载 → insmod（root，读只读分区 .ko）→ Live`；本快照未观测到任何 `rmmod`/卸载事件（dmesg 无 remove/unload 行，`/proc/modules` 无 unloading 状态）。静态脚本里存在卸载分支：S40network stop `rmmod bes2600`、npu_init `rmmod rknpu.ko`、bt_init.sh `rmmod hci_uart`（E-2d8a36711d6e）——这些分支未在快照执行，动态验证归入 unknowns。
- 【推断】多次加载尝试：B 阶段（~1 s）与 C 阶段（4.46 s）对 rfkill/cfg80211/libarc4/mac80211 的重复 insmod，以及 `typec.ko` 在 load_module.sh 中出现两次，均以“已加载”失败收场；最终状态只有一份模块实例（`/proc/modules` 唯一名）。

## 11. 复现命令

```sh
# 本地（离线；需 ../fw_dump 与 inventory.json 同工作区）
python3 evidence/L1-02/scripts/build_local_evidence.py
python3 evidence/L1-02/scripts/build_manifest.py
python3 evidence/L1-02/scripts/probe_boot.py > evidence/L1-02/16_bootimg_scan.txt
python3 evidence/L1-02/scripts/redact_check.py

# 服务器解包树只读提取 .modinfo（脚本见 scripts/ko_modinfo.py）
Get-Content -Raw evidence/L1-02/scripts/ko_modinfo.py | ssh -i <key> -p <port> <user>@<host> "sudo python3 - <rootfs>/system/lib/modules"

# 设备只读复核（本卡未重跑；写占位符，不写真实 IP/凭据）
ssh -i <key> -p 2222 root@<pen-ip> "cat /proc/cmdline; echo; cat /proc/modules; cat /proc/devices; dmesg"
```

- 【确证】上述本地命令本次实际执行退出码 0（`scripts/build_local_evidence.py` 输出 42/42 集合相等、17 缺失、56 parm）；服务器提取以 `scripts/ko_modinfo.py` 实际跑出 42 段（E-617241723fd0）。

## 12. 数字口径与 Proposal

### 12.1 本卡数字口径（均在本卡内引用，待整合编辑收录到 numbers.json）

| 指标（建议 key） | 值 | 来源/方法 | 证据 |
|---|---:|---|---|
| l1_02_cmdline_tokens | 8 | cmdline.txt 按空白切分计数 | E-940e0188401d |
| l1_02_loaded_modules | 42 | `wc -l` meta/modules.txt | E-7f4b6c20ff20 |
| l1_02_ko_files | 42 | inventory.json `system/lib/modules/*.ko` 计数 | E-bf1a7bb438c9 |
| l1_02_ko_total_bytes | 4526544 | inventory.json 42 个 .ko 的 s 求和 | E-cc2e1a92ea1c |
| l1_02_load_module_insmod_lines | 57 | load_module.sh 中 `insmod ` 开头行计数（去重名 56） | E-cc2e1a92ea1c |
| l1_02_load_module_missing_ko | 17 | 56 个引用名 − 39 个在盘名 | E-cc2e1a92ea1c |
| l1_02_param_entries | 63 | .modinfo：56 条 parm= + 7 条仅 parmtype= | E-617241723fd0 |
| l1_02_param_unique_names | 59 | 63 条按参数名去重 | E-617241723fd0 |
| l1_02_char_majors_lines | 29 | meta/devices.txt 字符设备行数（25 个不同主号） | E-c00f5befd079 |
| l1_02_block_majors_lines | 4 | meta/devices.txt 块设备行数 | E-c00f5befd079 |

### 12.2 Proposal（不改 numbers.json / glossary.md / conflicts.md）

- Proposal: number l1_02_cmdline_tokens = 8; source=evidence/L1-02/01_cmdline.txt; method=cmdline.txt 空白切分; snapshot=SNAP-2026-12-15
- Proposal: number l1_02_loaded_modules = 42; source=evidence/L1-02/02_proc_modules.txt; method=wc -l meta/modules.txt; snapshot=SNAP-2026-12-15
- Proposal: number l1_02_ko_files = 42; source=evidence/L1-02/10_modules_table.tsv; method=inventory.json system/lib/modules/*.ko 计数; snapshot=SNAP-2026-12-15
- Proposal: number l1_02_ko_total_bytes = 4526544; source=evidence/L1-02/12_analysis_summary.txt; method=inventory.json sum(s); snapshot=SNAP-2026-12-15
- Proposal: number l1_02_load_module_insmod_lines = 57; source=evidence/L1-02/12_analysis_summary.txt; method=load_module.sh insmod 行计数; snapshot=SNAP-2026-12-15
- Proposal: number l1_02_load_module_missing_ko = 17; source=evidence/L1-02/12_analysis_summary.txt; method=引用名集合−在盘集合; snapshot=SNAP-2026-12-15
- Proposal: number l1_02_param_entries = 63; source=evidence/L1-02/09_ko_modinfo.txt; method=56 parm= + 7 parmtype-only; snapshot=SNAP-2026-12-15
- Proposal: number l1_02_param_unique_names = 59; source=evidence/L1-02/09_ko_modinfo.txt; method=参数名去重; snapshot=SNAP-2026-12-15
- Proposal: number l1_02_char_majors_lines = 29; source=evidence/L1-02/03_proc_devices.txt; method=字符设备行计数; snapshot=SNAP-2026-12-15
- Proposal: number l1_02_block_majors_lines = 4; source=evidence/L1-02/03_proc_devices.txt; method=块设备行计数; snapshot=SNAP-2026-12-15
- Proposal: term driver_async_probe（内核 cmdline 参数：按驱动名列表允许异步 probe）；建议入 glossary.md

- 【确证】与现有 `numbers.json` 无值冲突（该文件当前没有 L1-02 或 cmdline/modules 相关条目）；本卡未修改 numbers.json / coverage.json / glossary.md / conflicts.md / SPEC.md。

## 13. Unknowns（与 front-matter 一致）

1. 【未知】模块插入/卸载/重载动态实验未做：`rmmod`（S40network stop、npu_init、bt_init.sh）与 refcnt 变化未实测 → depth 收口 II。
2. 【未知】`driver_async_probe=` 三个驱动的异步 probe 效果未验证；仅确认参数、驱动名及各自探针行。
3. 【未知】`loglevel=8` 的运行时 console_loglevel 未采集（快照无 `/proc/sys/kernel/printk`）。
4. 【未知】缺内核 `.config`（boot_a.img 未找到 IKCFG_ST）；内置驱动清单由 dmesg 探针时间 + 磁盘无 .ko 推断。
5. 【未知】load_module.sh 引用的 17 个缺失 .ko 的 insmod 失败输出未采集；`sc7a20_i2c`、`snd-soc-aw883xx` 是否编译进内核无 dmesg 证据。
6. 【未知】除 bes2600 `no_dpd=1` 外，其余参数运行时取值未采集（无 `/sys/module/*/parameters`）。
7. 【未知】模块签名/强制校验与 LSM 状态无快照数据。
8. 【未知】`bootenv.sh` 期望 cmdline 含 `serialno=`，本快照 cmdline 无该 token，SN 环境变量实际是否为空未验证。

## 14. 证据索引（E-* ↔ 文件）

| 证据 ID | 路径 | sha256[:12] | 说明 |
|---|---|---|---|
| `E-b57cd6e8b329` | `evidence/L1-02/EVIDENCE.md` | `b57cd6e8b329` | 本桶证据说明：采集条件、文件清单、复现命令、脱敏与局限 |
| `E-940e0188401d` | `evidence/L1-02/01_cmdline.txt` | `940e0188401d` | cmdline.txt 原文 + 8 token 拆分 + dmesg L35 等值核对 + 分区/by-name + bootenv.sh 消费点 |
| `E-7f4b6c20ff20` | `evidence/L1-02/02_proc_modules.txt` | `7f4b6c20ff20` | /proc/modules 原文（42 行，编号） |
| `E-c00f5befd079` | `evidence/L1-02/03_proc_devices.txt` | `c00f5befd079` | /proc/devices 原文（29 字符主设备 + 4 块主号） |
| `E-7c51622f692d` | `evidence/L1-02/04_uname_version.txt` | `7c51622f692d` | uname -a、/proc/version、dmesg L2/L3；主机名后缀遮为 <suffix> |
| `E-64d338ed4d4b` | `evidence/L1-02/05_load_module.sh.txt` | `64d338ed4d4b` | /usr/bin/load_module.sh 原文（S40load_modules 调用） |
| `E-f7d392bda643` | `evidence/L1-02/06_s40network.txt` | `f7d392bda643` | /usr/bin/S40network 原文（wifi 模块加载与 no_dpd 分支） |
| `E-aa1216e69d57` | `evidence/L1-02/07_s01systeminit_excerpt.txt` | `aa1216e69d57` | /etc/init.d/S01systeminit 606-650 行（early insmod hynitron_touch/dw9714/gc05a2） |
| `E-d5ee821d4e46` | `evidence/L1-02/08_bootenv_sh.txt` | `d5ee821d4e46` | /etc/profile.d/bootenv.sh 原文（从 /proc/cmdline 取 slot_suffix） |
| `E-617241723fd0` | `evidence/L1-02/09_ko_modinfo.txt` | `617241723fd0` | 42 个 .ko 的 size/sha256/.modinfo 全量（ko_modinfo.py 在服务器解包树只读解析） |
| `E-bf1a7bb438c9` | `evidence/L1-02/10_modules_table.tsv` | `bf1a7bb438c9` | /proc/modules × .ko × inventory 全表（42 行） |
| `E-df18be675707` | `evidence/L1-02/11_dmesg_excerpts.txt` | `df18be675707` | dmesg 原文摘录（保留原行号；SoC serial 遮为 <soc-serial>） |
| `E-cc2e1a92ea1c` | `evidence/L1-02/12_analysis_summary.txt` | `cc2e1a92ea1c` | 派生统计：模块集合对勾、load_module.sh 缺失 .ko、参数计数、dmesg 时间线、内置驱动探针行 |
| `E-e0d666e9f395` | `evidence/L1-02/13_rootfs_paths.txt` | `e0d666e9f395` | rootfs 路径：lib->usr/lib、vendor->system、usr/lib/modules 空；get_pcba_version 脚本片段 |
| `E-2d8a36711d6e` | `evidence/L1-02/14_insmod_grep.txt` | `2d8a36711d6e` | rootfs 脚本 insmod/rmmod/modprobe 引用摘录（根相对路径） |
| `E-95fdd0fd5138` | `evidence/L1-02/15_mounts_dt_mem_df.txt` | `95fdd0fd5138` | mounts/设备树顶层/meminfo/df 快照摘录（支撑 ro、serial@ff210000、内存与根文件系统占用） |
| `E-02b157cdec95` | `evidence/L1-02/16_bootimg_scan.txt` | `02b157cdec95` | boot_a.img 扫描输出：sha256、Linux version 5.10 偏移 5569346、IKCFG_ST 无命中 |
| `E-7b95e06d7855` | `evidence/L1-02/scripts/probe_boot.py` | `7b95e06d7855` | boot_a.img 只读扫描脚本 |
| `E-1ef4cd2e44a1` | `evidence/L1-02/scripts/ko_modinfo.py` | `1ef4cd2e44a1` | 远端只读解析 .ko .modinfo 的 Python 脚本 |
| `E-cbc6b77c9323` | `evidence/L1-02/scripts/build_local_evidence.py` | `cbc6b77c9323` | 本地离线生成 01-04、09-12 的脚本 |
| `E-1456429ee85e` | `evidence/L1-02/scripts/collect_remote.sh` | `1456429ee85e` | 远端采集命令（占位符化） |
| `E-1c47134b3ced` | `evidence/L1-02/scripts/build_manifest.py` | `1c47134b3ced` | 生成 manifest.json 的脚本 |
| `E-faf74cf26874` | `evidence/L1-02/scripts/redact_check.py` | `faf74cf26874` | L1-02 输出脱敏扫描脚本 |
| （manifest 自身） | `evidence/L1-02/manifest.json` | — | 本表全部条目的 id/sha256/bytes/说明 |

