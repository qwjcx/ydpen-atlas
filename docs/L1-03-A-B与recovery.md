---
id: L1-03
layer: L1
title: A/B与recovery
rubric: F
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: A/B 槽位与镜像一致性、recovery.img（FIT+ramdisk+resource）、misc.img 的 A/B 元数据与状态机、update_engine/ota_mgr/ota_download 更新流程、recovery 模式入口（快照静态 + 只读运行窗口）
owner: w2
reviewer: ""
evidence: evidence/L1-03/manifest.json
unknowns:
  - "未做重启、切槽、故障注入实验：boot_fit/boot_android 失败→tries 递减→reboot_recovery 的回退路径只由 U-Boot 字符串/反汇编推导，未运行观测"
  - "recovery 启动时内核 cmdline 是否带 androidboot.slot_suffix、取值是否为 _r 未知（U-Boot 未见 slot_suffix=_r 字面量；switchPartition.sh 同时接受 _r 与空串）"
  - "快照与活体 misc 的 slot A/B successful_boot 均为 0 且 tries 均为 3；全 rootfs 脚本未发现 --misc=now 调用者，who/when 把槽标记为成功及 boot_fit 成功后是否再走 boot_android 未证实"
  - "update_engine 的 --misc=init/now/check/clear/other/other_clear 逐项字段写入语义未逐条实跑；ota_download 的 other/init/other_clear/update_version 调用顺序仅由字符串存在性重建"
  - "recovery ramdisk 为 4.8.3（2024-07-30），主 rootfs 为 4.8.7（2026-04-22）；recovery 内 ota_mgr/ota_download 的完整行为与主系统是否一致未知"
  - "misc 0x820..0x9ff 的 256 个非零字节（含 misc/_b/U-Boot 串）来源与语义未知，推测为同 512B 块内未初始化数据"
  - "无 OTA 包与 ota_mgr 运行日志时间序列；云端 checkVersion/download/install 成功路径与失败分支未运行观测"
  - "recovery FIT 的 sha256,rsa2048 签名校验是否强制执行（AVB/secure boot 状态）未知"
  - "trust_a/b 用途沿用 L1-01 为未知（trust_a 为 Wi-Fi 校准文本，trust_b 全零）"
updated_at: 2026-12-15
---

# L1-03 A/B与recovery

> 快照：SNAP-2026-12-15。范围：A/B 槽位与镜像一致性、recovery.img 结构、misc.img 的 A/B/更新信息块、U-Boot 与 update_engine 侧状态机、ota_mgr/ota_download 更新流程、recovery 模式入口。
> 文内证据短别名（`E-<sha256[:12]>`）均可由 [manifest](../evidence/L1-03/manifest.json) 解析；跨桶引用 L1-01（引导链）与 L2-04（常驻进程）的 E 编号。
> 置信标注约定：**【确证】** = 本快照原始字节/哈希/字符串/反汇编或记录条件下的只读运行输出直接支持；**【推断】** = 由直接证据推导但未直接观测；**【未知】** = 本桶未确认。深度按 SPEC §2 收口为 **II**：A/B 回退、切槽、recovery 启动均未实跑，达不到 III。

## 0. 结论速览

1. **活动槽是 _a，运行根是 system_a（mmcblk0p9，erofs ro）。** 快照与活体 /proc/cmdline 均为 `... androidboot.slot_suffix=_a root=/dev/mmcblk0p9`；快照 dmesg 0.205045 s 打印同一条命令行，0.770671 s 以 `device mmcblk0p9` 挂载 erofs 根，0.784806 s 执行 `Run /sbin/init`；活体 /proc/mounts 为 `/dev/root / erofs ro`、by-name `system_a -> /dev/mmcblk0p9`。【确证】（E-f6c3f2e1e6af、E-fb54aba5e4b2；L1-01 E-e9f33f0d473b）
2. **12 个快照镜像全量重算 sha256 全部与 SHA256SUMS 一致；boot_a==boot_b，system_a==system_b，uboot_a≠uboot_b。** boot 两槽同为 `6c77adc0f911…`（33,554,432 B）；system 两槽同为 `e8823beb7f1a…`（2,684,354,560 B）；uboot_a `5a4dacbdf8aa…` vs uboot_b `1f53e1dc2895…`；trust_a `a0dedc6d2a41…` vs trust_b `bb9f8df61474…`（trust_b 为 4 MiB 全零）。【确证】（E-32729620fcab）
3. **uboot 双槽不是同一构建。** uboot_a/b 的 FIT 内 uboot 载荷 785,088 vs 784,976 B（sha256 a0476404… vs dbc2dcec…），全分区 1,210,976 字节不同、418 个差异簇；版本串 `U-Boot 2017.09-g113c9197c1` vs `2017.09-gb31f912ff3`（L1-01）；每个分区又各为「FIT + 0x200000 处原样副本」的双副本布局（L1-01）。【确证】（E-32729620fcab；L1-01 E-4e498d68942e）
4. **recovery.img 是独立 FIT：kernel + fdt + gzip ramdisk + RSCE resource，内嵌 hash 全部自洽。** kernel 9,916,424 B @文件偏移 64,000（ARM64 Image，banner `5.10.160 … #1 SMP Tue Jul 30 18:32:27 CST 2024`，与 boot 的 #6 2026-04-16 不同）；fdt 61,467 B @2,048（model `Rockchip RK3562 ORANGE LP4 V10 Board`）；ramdisk 55,272,426 B @9,980,928（首 8 字节 `1f8b080000000000`）；resource 283,136 B @65,253,376（magic `RSCE`）。4 个 payload 的 sha256 与 FIT `hash` 节点逐一相等；conf 下有 `algo=sha256,rsa2048` 签名节点（是否强制校验【未知】）。【确证】（E-9f4a867d5119、E-32729620fcab）
5. **recovery ramdisk 是一套完整但更旧的用户态（4.8.3），与主 rootfs（4.8.7）不同构建。** gzip 解压 131,407,360 B，newc cpio 共 2,376 条目（普通文件 1,297、目录 196、符号链接 882、字符设备 1；uid/gid 2,374/2,376 条目为 0/0，非 0 仅 2 个目录：run/dbus=1000/1000、var/www=33/33）：`/init` → `/sbin/init`（inittab）→ rcS → `S50_recovery`。`S50_recovery` 停看门狗、清理 /userdata 部分目录，用 guardian_run 启动 ubusd/uevent/wpas/wifi/ota_mgr，并在 `RK3562_Orange_V0` 分支启动 runDictPen；`S40network` 在 `update_engine --misc=display` 或 /userdata/recovery/command 含 wipe_all 时跳过 wifi。ramdisk /Version=`4.8.3`（2024-07-30），主 rootfs /Version=`4.8.7`（2026-04-22）；update_engine、ota_mgr、ota_download、runOtaMgr、runDictPen、switchPartition、switchPartition.sh、recovery_other_system、libydhal_ota.so 九项哈希均不同；ramdisk 独有 `/usr/bin/force_go_back_system_a`（清 misc → `update_engine --misc=init` → reboot），主 rootfs 无此文件。【确证】（E-9f4a867d5119、E-30d968b54b96、E-f6c3f2e1e6af）
6. **resource 是 RSCE 容器：11 个 ENTR 条目 + 两份 FDT。** 条目：rk-kernel.dtb、rk3562-orange-v20#_saradc_ch2=570.dtb、battery_2..5.bmp、battery_fail.bmp、logo.bmp、logo_kernel.bmp、battery_0.bmp、battery_1.bmp；resource+0x1800 与 +0x10a00 的 FDT（各 61,467 B）与 recovery FIT 的 fdt 逐字节相同（sha256 1c61094b…）。【确证】（E-9f4a867d5119）
7. **misc.img 仅 320 个非零字节，三块结构各带校验。** ①0x800 起 32 B 为 AvbABData：magic `00 41 42 30`（"\0AB0"）、version 1.0、slot A priority=15/tries=3/successful_boot=0、slot B priority=14/tries=3/successful_boot=0、reserved2[12] 全零、offset 0x1c 的 crc32 以 BE 存 `0x1ae58d3e`，与 zlib.crc32(前 28 B) 相等；②0x4000 起 0x440 B 为 bootloader/recovery 信息块，仅 0x4344..0x4348=`false`（systemFlag）；③0x100000 起 0x200 B 为 update info 块：`INF\0version_a=4.8.7 version_b=4.8.7 status=0`，crc32@0x1fc=`0xc4c2cd89`（BE）与 zlib.crc32(前 0x1fc B) 相等。0x000..0x7ff 全零（无待执行 recovery 命令）。活体 misc 的 0x800、0x4330、0x100000、0x1001f0 四段与快照逐字节相同。【确证】（E-b805c80635ae、E-f6c3f2e1e6af）
8. **活体 `update_engine --misc=display`（只读）与上述解析一致。** 输出：`version_major = 1 / version_minor = 0`；`slot.[0]->priority = 15 / successful_boot = 0 / tries_remaining = 3`；`slot.[1]->priority = 14 / successful_boot = 0 / tries_remaining = 3`；`last_boot : 0`；`calculate crc32: 3e8de51a / local crc32: 3e8de51a`；`sizeof(struct AvbABData) = 32`；`bootloader.command/recovery/status` 空、`needupdate = 0`、`systemFlag = false`；`update.info = version_a=4.8.7 version_b=4.8.7 status=0`。（3e8de51a 为 1ae58d3e 的字节序翻转，同一 CRC。）【确证】（E-f6c3f2e1e6af）
9. **A/B 状态机（U-Boot 静态）：boot_fit → boot_android → 递减 tries → reset / reboot_recovery。** bootcmd 原文见 §5.1；`boot_ab_decrease_tries` 命令表入口 0x275400 跳板到 0x2188f8：读当前槽 suffix（"_a"/"_b"）→ 读 AB 元数据 → 仅当该槽 `successful_boot == 0` 且 `tries_remaining != 0` 时减 1 → 写回；任一步失败返回 −1。recovery 入口判定（0x202bfc）：env `reboot_mode`=`recovery-key`/`recovery-usb`/`recovery`，寄存器命令分支 `recovery (cmd)`，或 misc 块（0x4000）command=`boot-recovery` / recovery=`recovery\n--rk_fwupdate`（mode 1）或 `recovery\n--factory_mode=whole|small`（mode 2）；`set_recovery_env` 写入 env `reboot_mode=recovery`。实际重启/回退未实跑。【确证】字符串与反汇编（E-a8ec68bd35aa）；运行结果【推断】。
10. **更新流程（静态重建）：ota_mgr → ota_download → update_engine → misc → 重启。** 正常系统由 `/etc/init.d/S50launcher` 经 guardian_run 启动 `runOtaMgr`→`ota_mgr`（活体 PID 1144、root；L2-04 记录 PID 1158 亦 root）；ota_mgr 依赖 libydhal_ota.so/libydubus_*/libcurl/libyd_img 等，strings 含 `ota_checkVersion/ota_startDownload/ota_startInstall/ota_getInstallProgress` 与 `/ota_download recovery`、`/ota_download ab_update`、`/tmp/install_ota`、`/userdisk/update_ota.img`；ota_download strings 含 `/tmp/install_ota/update_engine --update_version="version_a=… version_b=… status=…"`、`--misc=other`、`--misc=init`、`--misc=other_clear`、`--misc=display`；update_engine 支持 `--misc=init/now/check/clear/other/update/display/wipe_userdata/other_clear`、`--partition=<位掩码>`（boot_a/b、system_a/b、misc 等）、`--reboot`；另有 `update recovery in normal system.` 路径（反汇编 0x9d80–0x9f30）：构造 0x440 B 块（command=`boot-recovery`、recovery=`--update_package=…`、needupdate）写入 misc+0x4000 以触发正常系统→recovery 升级（该路径与 `--misc=update` 的对应关系为【推断】）；slot_suffix 非 _a/_b 时打印 `Current Mode is recovery.`。实际包校验/下载/写分区顺序未运行观测【推断】。（E-dabe94674a18、E-30d968b54b96、E-f6c3f2e1e6af）
11. **应用崩溃兜底与槽位清理是用户态状态机的另一半。** 主 rootfs `runDictPen`：15 s 窗口内 `app_crash_count>5` 且 `$SLOT != "_r"` 时执行 `update_engine --misc=clear; reboot`（recovery ramdisk 的同一段被注释）；`switchPartition.sh` 用 `update_engine --misc=display | grep tries_remaining` 的结果配合 slot_info.sh 决定切换分区后清理 miniapp 缓存；`recovery_other_system` 用 dd 整分区复制 boot/system 的 A/B 内容（未发现正常启动脚本调用它）。【确证】（E-30d968b54b96；L2-04 E-f0a5e94bb53d）

## 1. 快照、输入与深度定位

| 输入 | 用途 | 证据 |
|---|---|---|
| `uboot_a/b.img`、`boot_a/b.img`、`recovery.img`、`misc.img`、`trust_a/b.img`、`system_a/b.img`、`userdata.img`、`rootfs.tar`、`SHA256SUMS` | 全量哈希重算、FIT 解析、misc 解析、ramdisk 解包 | E-32729620fcab、E-9f4a867d5119、E-b805c80635ae |
| `meta/{cmdline,dmesg,mounts,version}.txt`、`by_name.txt`、`proc_partitions.txt` | 快照启动槽/挂载/分区 | E-fb54aba5e4b2 |
| `rootfs_x`（system_a.img erofs 解包树，服务器只读） | update_engine/ota_mgr/ota_download/脚本摘录 | E-dabe94674a18、E-30d968b54b96 |
| 设备 SSH 只读窗口 | 活体 cmdline/ps/misc 字节/--misc=display/sha256sum | E-f6c3f2e1e6af |
| L1-01 / L2-04 证据 | 引导链/常驻进程交叉引用 | L1-01 E-993d0d29252b、E-9b962e6f78b7、E-4e498d68942e、E-e9f33f0d473b；L2-04 E-394a18162f72、E-f0a5e94bb53d |

- 工具：本地 Python 3.14 标准库（hashlib/gzip/zlib/struct）+ capstone（AArch64 反汇编）；服务器 `readelf -d/-Ws`、`strings`（只读；结果以 recorded 摘录进 05）。复现命令见 §11 与 [README](../evidence/L1-03/README.md)。【确证】（E-0090782f9ddc、E-856174451bf4）
- 脱敏：无完整 SN、密钥、证书；无本机绝对路径；无设备 IP（占位符）；不存二进制/镜像原件。【确证】（E-856174451bf4）
- 深度 II 的原因：未重启、未切槽、未做故障注入；recovery 分区未启动过（快照 dmesg 首时间戳 0.148659 s，无 U-Boot 串口日志，`recovery`/`initramfs`/`mmcblk0p8` 命中 0 次）。【确证】（E-fb54aba5e4b2）

## 2. 槽位布局与镜像一致性

| by-name | 设备 | 镜像字节 | sha256（全量重算） | A/B 关系 |
|---|---|---:|---|---|
| uboot_a / uboot_b | mmcblk0p1 / p2 | 4,194,304 | 5a4dacbdf8aa… / 1f53e1dc2895… | 不等（不同构建） |
| trust_a / trust_b | mmcblk0p3 / p4 | 4,194,304 | a0dedc6d2a41… / bb9f8df61474… | 不等（b 全零） |
| misc | mmcblk0p5 | 4,194,304 | ad51f3074aea… | 单分区 |
| boot_a / boot_b | mmcblk0p6 / p7 | 33,554,432 | 6c77adc0f911… / 6c77adc0f911… | **相等** |
| recovery | mmcblk0p8 | 67,108,864 | 846b0a123ee4… | 单分区 |
| system_a / system_b | mmcblk0p9 / p10 | 2,684,354,560 | e8823beb7f1a… / e8823beb7f1a… | **相等** |
| userdata | mmcblk0p11 | 268,435,456 | 574a84d8145e… | 单分区 |

- 12 个镜像全部与 SHA256SUMS 逐项相等（match=True）；partition 块数/设备号/挂载与 L1-01 一致（L1-01 E-78ec8d85c285）。【确证】（E-32729620fcab）
- uboot_a/b：FIT node uboot data-position=4096、data-size=785,088/784,976，全分区差异 1,210,976 字节、418 簇（前 5 簇 0x2b、0x7c、0xeb、0x18c、0x1010）；载荷 sha256 a0476404… vs dbc2dcec…。【确证】（E-32729620fcab）
- boot_a/b：FIT = kernel（10,440,712 B @64,000）+ fdt（61,755 B @2,048），无 ramdisk 节点，banner `5.10.160 … #6 SMP Thu Apr 16 19:42:14 CST 2026`；recovery 的 kernel/dtb 与 boot 不同（见 §3）。【确证】（E-32729620fcab、E-9f4a867d5119）
- **Proposal: conflicts.md 可选登记（open）**：recovery ramdisk 用户态为 4.8.3（2024-07-30），主 rootfs 为 4.8.7（2026-04-22），九项同位文件哈希均不同；恢复模式运行的是旧版用户态二进制（含旧 update_engine/ota_mgr/ota_download）。建议整合编辑/证据管理员裁定是否登记为版本不一致风险。（E-9f4a867d5119、E-30d968b54b96）

## 3. recovery.img 解剖

### 3.1 FIT 载荷表（全部 hash 校验通过）

| 节点 | type | data-position | data-size | 说明 | 置信 |
|---|---|---:|---:|---|---|
| fdt | flat_dt | 2,048 | 61,467 | model `Rockchip RK3562 ORANGE LP4 V10 Board`；load 原值 4294967040 | 确证 |
| kernel | kernel | 64,000 | 9,916,424 | ARM64 Image magic `ARMd`@0x38；banner `5.10.160 … #1 SMP Tue Jul 30 18:32:27 CST 2024` | 确证 |
| ramdisk | ramdisk | 9,980,928 | 55,272,426 | gzip（1f8b08…），解压 131,407,360 B | 确证 |
| resource | multi | 65,253,376 | 283,136 | magic `RSCE\0\0\0\0` | 确证 |

- FIT 头 totalsize=2048、version=17；根 description=`U-Boot FIT source file for arm`；conf 配置 fdt/kernel/ramdisk/multi，含 `signature` 节点 `algo=sha256,rsa2048`；是否强制校验【未知】。【确证】（E-9f4a867d5119）
- 每个 payload 的实测 sha256 与 FIT 内 `hash` 节点 value 逐项相等（E-9f4a867d5119 的 `hash-check` 行）。【确证】

### 3.2 ramdisk（newc cpio）

- 条目 2,376：regular 1,297 / dir 196 / symlink 882 / char 1（`dev/console`）；规格见 §0-5。【确证】（E-9f4a867d5119）
- 归属（uid/gid）：解析 newc 头第 3、4 字段（不含 TRAILER）得 2,376 条目中 2,374 条为 uid=gid=0；非 (0,0) 仅 2 条，均为目录：`run/dbus`=1000/1000、`var/www`=33/33。02 文件第 31 行 `cpio uid/gid 全为 0: False` 即此事实；逐条清单见 09 文件（E-ae6198575596）。【确证】（E-ae6198575596、E-9f4a867d5119）
- 启动链：`/init`（挂 devtmpfs、重定向 console）→ `exec /sbin/init`；inittab：mount proc、remount rw、mkdir /dev/pts、/dev/shm、`mount -a`、hostname、`/etc/init.d/rcS`，另有 `respawn:-/bin/login`；rcS 按字典序执行 `S??*`。【确证】（E-9f4a867d5119）
- `S50_recovery`（9,534 B）：`echo stop > /sys/class/misc/watchdog/control`；清理 /userdata/{cfg,applog,syslog}（保留 ota_shm_data 与 log/messages；>90% 时清空 applog/syslog/DictPenData）；`guardian_run runUbusd`、`run_uevent_monitor`、`runWpas`、`runWifiMgr`、`rm /data/applog/ota.log`、`guardian_run runOtaMgr`（相邻 sleep 0.1）；按 `get_pcba_version` 分支 resize2fs；`RK3562_Orange_V0` 分支 `guardian_run /usr/bin/runDictPen &`；若 `/userdisk/skip_re/ota_re.sh` 存在，sleep 2 后后台执行。【确证】（E-9f4a867d5119）
- `S40network`：`update_engine --misc=display | grep wipe_all` 或 `cat /userdata/recovery/command | grep wipe_all` 命中时打印 "recovery do not need wifi" 并退出；Orange 分支为 bes2600 低电判断+insmod。【确证】（E-9f4a867d5119）
- `/etc/fstab`：misc→/misc（emmc rw）、mmcblk0p11→/userdata（ext4 rw）、mmcblk0p12→/userdisk（ext4 rw）、/dev/root→/（ext2 rw,noauto）。【确证】（E-9f4a867d5119）
- 脚本全文见 02 文件（`switchPartition.sh`、`force_go_back_system_a`、`runDictPen`、`bootenv.sh`）。【确证】（E-9f4a867d5119）

### 3.3 resource（RSCE，283,136 B）

- header：`RSCE`、u32@8=0x00010101、u32@12=11；ENTR 条目位于 0x200..0x1600（每条 0x200）；0x1800 与 0x10a00 各一份 FDT（各 61,467 B，totalsize 0xf01b）且都等于 recovery FIT 的 fdt（sha256 1c61094b…）。【确证】（E-9f4a867d5119）
- 语义推断：resource 为 recovery 阶段使用的内核 dtb + 电池/logo 位图（names 即证据）；【推断】。

## 4. misc.img 解剖（4 MiB，实际非零 320 字节）

| 偏移 | 长度 | 内容（快照） | 校验/置信 |
|---|---:|---|---|
| 0x000000–0x0007ff | 2048 | 全零（无 BCB 命令） | 确证 |
| 0x000800–0x00081f | 32 | AvbABData（见下表） | crc32(BE) 通过，确证 |
| 0x000820–0x0009ff | 480 区间 | 256 个非零字节，含 `misc`@0x990、`_b`@0x995、`U-Boot`@0x9b0 | 语义未知 |
| 0x004000–0x00443f | 0x440 | bootloader/recovery 信息块；仅 0x4344–0x4348=`false` | 字段由 update_engine 显示函数反推，确证 |
| 0x100000–0x1001ff | 0x200 | `INF\0version_a=4.8.7 version_b=4.8.7 status=0` + crc32@0x1fc | crc32(BE)=0xc4c2cd89 通过，确证 |

**AvbABData（32 B，0x800）字段表**

| 偏移 | 字段 | 值 | 说明 |
|---:|---|---|---|
| 0x00 | magic[4] | `00 41 42 30`（"\0AB0"） | AVB_AB_MAGIC；Rockchip 文档一致 |
| 0x04 | version_major / 0x05 version_minor | 1 / 0 | |
| 0x06 | reserved1[2] | 00 00 | |
| 0x08 | slot[0]（A） | priority=15, tries_remaining=3, successful_boot=0, reserved=0 | |
| 0x0c | slot[1]（B） | priority=14, tries_remaining=3, successful_boot=0, reserved=0 | |
| 0x10 | reserved2[12] | 全零 | |
| 0x1c | crc32（BE 存储） | 0x1ae58d3e | == zlib.crc32(0x800..0x81b) |

- 说明：Rockchip 公开《Linux A/B System》(RK-KF-YF-156 V1.1.0) 给出同一 magic/版本/槽字段与「misc 偏移 2KB」；该文档后文另有带 last_boot/is_update 的 40 B 变体，但本机镜像与 update_engine 均按 32 B（`sizeof(struct AvbABData) = 32`），以本机实测为准。【确证】（E-b805c80635ae、E-f6c3f2e1e6af）
- 0x4000 块字段（update_engine 显示函数 0x6f00–0x7090 反推）：command@+0x00、status@+0x20、recovery@+0x40、needupdate@+0x340、systemFlag@+0x344；快照仅 systemFlag=`false`，显示输出其余为空/0。【确证】（E-dabe94674a18、E-b805c80635ae）
- 0x100000 块：update_engine 0x63b8 函数写入 `INF\0` + `version_a=%s version_b=%s status=%d`，对前 0x1fc 字节算 CRC 存 0x1fc（BE）；快照/活体均为 version_a=version_b=4.8.7、status=0。【确证】（E-dabe94674a18、E-b805c80635ae）
- update_engine 读偏移分平台：RK3562 走 AB@0x800、bootloader@0x4000、update info@0x100000；另有平台读 0x0/0xc000（反汇编 0x5978/0x5a2c/0x5b28 的平台分支）。【确证】（E-dabe94674a18）

## 5. A/B 状态机

### 5.1 U-Boot bootcmd（uboot_a.img 原文）

```
bootcmd=start_watchdog_when_nomal_boot;boot_fit;if test $? -ne 0; then echo boot fit failed, try boot_android;boot_android ${devtype} ${devnum};if test $? -ne 0; then echo boot android failed, decrease a/b tries;dump_ab_data;boot_ab_decrease_tries;if test $? -ne 0; then echo decrease a/b tries failed, reboot to recovery, ret $?;reboot_recovery;else echo reboot device.;reset;fi;fi;fi;run distro_bootcmd;
```

（上面 $ 为 $ 的占位，原文为 `\${devtype} \${devnum}`。）【确证】（E-a8ec68bd35aa）

状态转移（按脚本顺序）：

1. `start_watchdog_when_nomal_boot` → `boot_fit`（成功则结束；boot_fit 会读 boot mode，mode==1 时设置 recovery 相关 bootargs，否则读当前 slot suffix）。【确证】反汇编 0x208910/0x208a60；运行【推断】（E-a8ec68bd35aa）
2. boot_fit 失败 → `boot_android <devtype> <devnum>`（Android AVB A/B flow，命令表 fn=0x207ebc；内含 libavb `A/B-slot: %s, successful: %d, tries-remain: %d`、`Mark slot %d active successfully` 等字符串）。【确证】字符串/命令表；运行【推断】（E-a8ec68bd35aa）
3. boot_android 失败 → `dump_ab_data`（打印 slot A/B priority/tries）→ `boot_ab_decrease_tries`（fn=0x2188f8）：读当前槽 suffix（"_a"→slot0，"_b"→slot1；否则失败）→ 读 AB 元数据；`successful_boot==0 && tries_remaining!=0` 时 `tries_remaining−=1` → 写回元数据（`Can not save metadata` 即失败返回 −1）。【确证】反汇编 0x2188f8–0x2189e8（E-a8ec68bd35aa）
4. `boot_ab_decrease_tries` 返回非 0 → `reboot_recovery`（env/命令；`reboot to recovery mode.` / `set recovery mode env to boot recovery.` 字符串与 `set_recovery_env` env_set("reboot_mode","recovery")）；返回 0 → `reset`（重启再试）→ 最后 `run distro_bootcmd`。运行结果【推断】（E-a8ec68bd35aa）

### 5.2 recovery 模式入口（U-Boot 0x202bfc 判定函数）

| 入口 | 触发 | 输出 | 置信 |
|---|---|---|---|
| env `reboot_mode` | `recovery-key` | mode 1：`boot mode: recovery (key)` | 确证（反汇编+字符串） |
| env `reboot_mode` | `recovery-usb` | mode 2：`boot mode: recovery (usb)` | 确证 |
| env `reboot_mode` | `recovery`（set_recovery_env 写入） | mode 1：`boot mode: recovery (env)` | 确证 |
| 寄存器 0xff01220 | magic 0x5242c301 且命令 0x5242c314 等 | `boot mode: recovery (cmd)` | 确证（反汇编） |
| misc（0x4000 块） | command == `boot-recovery`，或 recovery 字段 == `recovery\n--rk_fwupdate` | mode 1：`boot mode: recovery (misc)` | 确证（反汇编+字符串） |
| misc（0x4000 块） | recovery 字段 == `recovery\n--factory_mode=whole` 或 `…=small` | mode 2（wipe/factory） | 确证（反汇编+字符串） |

- `set_recovery_env`（0x2753b0）：`env_set("reboot_mode", "recovery")`。【确证】（E-a8ec68bd35aa）
- `reboot_recovery` 字面量存在（img:0x8bd51 与命令表 0x9e405）；其定义在 U-Boot 环境脚本中，未见明文定义行 → 具体展开【未知】。
- recovery 启动时 cmdline 的 slot_suffix 取值、是否挂载 /userdata 全套、是否启动 miniapp → 【未知】（未实跑）。U-Boot 有 `android_slotsufix=`（注意无 boot 字样）与 `androidboot.slot_suffix=` 两种字符串；boot_fit 在 mode==1 时跳过 get_current_slot 路径（反汇编 0x208a98–0x208aa4）。【确证】字符串存在；语义【推断】（E-a8ec68bd35aa）

### 5.3 update_engine 的 misc 子命令（字符串表 + 反汇编）

| 子命令 | 帮助文本（原文） | 本桶确认的行为 | 置信 |
|---|---|---|---|
| `--misc=init` | Linux A/B mode: Initialize misc information. | 写 AB 元数据；快照初始态 15/14、tries 3/3、successful 0/0 与之一致（推断其默认值） | 确证帮助/推断字段 |
| `--misc=now` | Linux A/B mode: Setting the current partition to bootable. | 未发现调用者；具体写成功标志的字段【未知】 | 未知 |
| `--misc=check` | Linux A/B mode: Check and recovery other partition. | 未实跑 | 未知 |
| `--misc=clear` | Linux A/B mode: Setting the current partition to unbootable. | 由 runDictPen 崩溃兜底调用；具体字段写入【未知】 | 确证调用/未知字段 |
| `--misc=other` | Linux A/B mode: Setting another partition to bootable. | ota_download 调用；切到另一槽 | 确证字符串/推断语义 |
| `--misc=other_clear` | Linux A/B mode: Setting the another partition to unbootable. | ota_download 调用 | 确证字符串 |
| `--misc=update` | Recovery mode: Setting the partition to be upgraded. | 推断配合 --partition 写升级标志；另有正常系统写 recovery 命令块路径（0x9d80–0x9f30，与 --misc=update 是否同一入口为【推断】） | 确证帮助/部分推断 |
| `--misc=display` | Show misc information. | 只读打印；本桶活体已运行 | 确证 |
| `--misc=wipe_userdata` | Format data partition. | 未运行 | 未知 |
| `--update_version=…` | Get/Set update info information. | 写 misc+0x100000 的 0x200 B 块（INF + 版本 + CRC） | 确证反汇编 0x63b8/0x6570–0x6678 |
| `--partition=0x3FFC00` | Set the partition to be upgraded. | 位掩码：loader/parameter/uboot/trust/boot/recovery/rootfs/oem/uboot_a/b/boot_a/b/system_a/b/misc/userdata | 确证帮助原文 |

- 字符串 xrefs（update_engine，VA=文件偏移）：`sizeof(struct AvbABData)` 0x6fc0/0x6fd0；`boot-recovery` 0x9ebc；`update recovery in normal system.` 0x9df8；`version_a=…` 0x65b0；`slot_suffix` 0xc474；`Current Mode is recovery.` 0xc56c。【确证】（E-dabe94674a18）
- 模式判定（0xc3d0–0xc58c）：读 /proc/cmdline → 找 `slotsufix` 或 `slot_suffix` → 要求 `_a`/`_b`，否则打印 `Current Mode is recovery.` 返回 −1。活体 cmdline 有 `androidboot.slot_suffix=_a` → 判为 A 槽。【确证】（E-dabe94674a18、E-f6c3f2e1e6af）
- 工具版本：`*** update_engine: Version V1.1.0 ***.`（strings 与活体输出）。【确证】

## 6. 更新流程（ota_mgr / ota_download / update_engine）

### 6.1 参与者与依赖

| 组件 | 路径 | sha256（rootfs_x） | 角色 | 依据 |
|---|---|---|---|---|
| ota_mgr | /usr/bin/ota_mgr（47,336 B，0755） | f66d73eb37ba… | 常驻升级管理：版本检查/下载/安装编排 | E-dabe94674a18、E-f6c3f2e1e6af |
| ota_download | /usr/bin/ota_download（109,144 B，0755） | 085f7a0cf9b8… | 命令行工具：`recovery 10` / `ab_update 10`；执行 AB 切换与镜像写入 | E-dabe94674a18、E-30d968b54b96 |
| update_engine | /usr/bin/update_engine（102,024 B，0755） | f74a0a30c138… | V1.1.0：misc AB/版本信息/分区写入 | E-dabe94674a18 |
| libydhal_ota.so | /usr/lib/libydhal_ota.so（10,000 B，0755） | e930168ec70f… | HAL：ota_init/checkVersion/startDownload/getDownloadProgress/startInstall/getInstallProgress/getVersionInfo/getPackageStatus… | E-dabe94674a18 |
| guardian_run | /usr/bin/guardian_run | （L2-04） | 进程监管，拉起 runOtaMgr | L2-04 E-d8a21fe75ea7 |
| runOtaMgr | /usr/bin/runOtaMgr（442 B） | dde47fd3738f… | kill 旧 ota_mgr → 可选 core dump → 日志追加 → exec ota_mgr | E-30d968b54b96 |

- 依赖（DT_NEEDED）：ota_mgr 含 libydubus_center/sender、libcjson、libydhal_ota、libdmgr、libydhal_comm、libyd_img、libubox、libydhal_base/devices、libcurl、libssl/libcrypto 1.1、libz、libzlog；update_engine 含 libssl/libcrypto 1.1、libydhal_base、libcjson、libstdc++/libm/libgcc_s/libc；ota_download 另含 libfile_lock。无容器/命名空间隔离证据（纯 ELF 进程）。【确证】（E-dabe94674a18）
- 共享状态/锁：ota_mgr `/dev/shm/ota_mgr0`、`/userdata/cfg/ota_shm_data`、`/tmp/ota_filelock`；ota_download `/tmp/foo.lock`；ota_mgr 以 `%s%s %s > /userdata/applog/ota_download_%s.log 2>&1 %c` 记录子进程日志（/userdata/applog 已挂载，可写）。【确证】字符串（E-dabe94674a18）

### 6.2 静态重建的升级步骤（正常系统 → 另一槽）

1. 正常系统：S50launcher/guardian_run 启动 runOtaMgr→ota_mgr（活体 PID 1144 root）。【确证】（E-f6c3f2e1e6af；L2-04 E-394a18162f72、E-7750b0a762ef）
2. ota_mgr：libydhal_ota 提供 ota_checkVersion → ota_startDownload（分段下载，dmgr_cache）→ ota_startInstall；字符串含检查/下载/安装回调、分段进度、md5sum 校验、`/userdisk/update_ota.img`、`/tmp/install_ota`、`ota_finish`；并以 `/ota_download recovery` 或 `/ota_download ab_update` 形式调用子工具。【确证】字符串（E-dabe94674a18）；运行顺序【推断】
3. ota_download（ab_update 路径）：按 updater 约定写版本：`/tmp/install_ota/update_engine --update_version="version_a=… version_b=… status=…"`，并调用 `--misc=other`（置另一槽可启动）、`--misc=init`（初始化 misc）、`--misc=other_clear`；通过 `update_engine --misc=display | grep 'N]->priority'` 读取槽优先级；用 `/tmp/install_ota/hpatchz` 对 `/dev/block/by-name/<part>_a/_b` 做差量补丁，`/tmp/install_ota/rkupdate`、`os_check_install_md5.sh`、rkimage/ydimg 头部校验；最后写 `/userdata/cfg/ota_finish`。调用顺序由字符串存在性重建，未观测执行。【确证】字符串（E-dabe94674a18、E-30d968b54b96）；顺序【推断】
4. update_engine：`--misc=other` 切槽（写 AB 元数据）；`--partition` 位掩码选择 uboot_a/b、boot_a/b、system_a/b、misc 等（OTA 不支持 loader/parameter）；`--reboot` 结束重启；misc 的三块写入点见 §4。【确证】帮助文本+反汇编（E-dabe94674a18）
5. 重启后 U-Boot 按 §5.1 选择槽；若进入 recovery（mode 1/2 或 bootcmd 失败路径），recovery FIT 启动其 kernel+ramdisk；ramdisk 的 S50_recovery 起 ota_mgr 等，S40network 在 wipe_all 场景跳过 wifi。【确证】静态；运行【推断】

### 6.3 recovery 侧升级（recovery 模式内）

- 正常系统触发 recovery：update_engine 0x9d80–0x9f30（`update recovery in normal system.`）构造 0x440 B 块：command=`boot-recovery`（0x128e8）、recovery 字段写入 `--update_package=…`（0x128f8 格式串）并追加换行、needupdate 写入 `…` 后调 0x5b04 写 misc+0x4000；随后可自动重启（`auto reboot, %s.` 字符串）。【确证】反汇编/字符串（E-dabe94674a18）；触发时机【推断】
- ota_download `recovery` 路径另见字符串：`/userdata/recovery/command`、`echo -n '--recovery_online' > /userdata/recovery/command`、wipe 分支（备份 syslog/applog 到 /userdisk/corefile 后清 /userdata/*，再 resize2fs system_a/b 等）。【确证】字符串（E-dabe94674a18）
- recovery ramdisk 内 `/usr/bin/force_go_back_system_a`：`dd if=/dev/zero of=/dev/block/by-name/misc` → `update_engine --misc=init` → `reboot`（强制回 A 槽的兜底脚本；主 rootfs 不存在）。【确证】（E-9f4a867d5119、E-30d968b54b96）

### 6.4 失败兜底与清理

- runDictPen：15 s 内崩溃计数累加，>5 且 SLOT != "_r" → `update_engine --misc=clear; reboot`（主 rootfs 生效；recovery ramdisk 中该段被注释）。【确证】（E-30d968b54b96；L2-04 E-f0a5e94bb53d）
- switchPartition.sh：比较 `$SLOT` 与 `/userdata/miniapp/resources/slot_info.sh`；SLOT=_a 时读 slot[1].tries_remaining，SLOT=_b 时读 slot[0].tries_remaining，_r 或空时读两槽，为 0 且分区变化则清理 miniapp pkg/cache/env.json/system_info.bin。【确证】（E-30d968b54b96）
- recovery_other_system（1,654 B）：按 SLOT 用 dd 把 boot_a↔boot_b、system_a↔system_b（或其它板型分区）互拷并复制 /Version 到 /data/cfg/OtherVersion；未见启动脚本调用它的证据。【确证】脚本（E-30d968b54b96）

## 7. 权限、身份与服务时序（rubric F）

- 身份：活体 ps 显示 guardian_run、runOtaMgr、ota_mgr 均 `root`；recovery ramdisk 的 cpio 条目 2,374/2,376 为 uid=gid=0（例外仅两个目录：run/dbus=1000/1000、var/www=33/33），S50_recovery/update_engine/ota_mgr/ota_download 等为 0755。【确证】（E-f6c3f2e1e6af、E-9f4a867d5119、E-ae6198575596）
- 正常系统启动时序（L2-04 记录）：inittab sysinit → rcS → S01systeminit（0.65 s ubusd、0.68 s miniapp…）→ S50launcher 六项（4.94–5.04 s）→ ota_mgr 由 guardian_run 拉起；L2-04 01_ps.txt 记录 ota_mgr PID 1158 root、ETIME 24:32（本桶只读窗口 PID 1144 root，系统运行约 4.3 h 后仍存活）。【确证】（L2-04 E-394a18162f72、E-f6672f6800a4；E-f6c3f2e1e6af）
- recovery 启动时序（静态脚本顺序，未实跑）：/init → /sbin/init（inittab：mount proc → remount rw → mkdir /dev/pts、/dev/shm → mount -a → hostname → rcS）→ 字典序 S 脚本（S01DisableDebugUart、S01load_modules、S10async_commit.sh、S10mdev、S10udev、S20urandom、S21mountall.sh、S22syslogd、S23klogd、S23sysctl、S30dbus、S40network、S40seatd、S41dhcpcd、S49ntp、**S50_recovery**、S50dropbear、S80dnsmasq、S98usbdevice）→ S50_recovery 内 guardian_run 依次 ubusd(0.1s) → uevent(0.1s) → wpas(0.1s) → wifi(0.1s) → ota_mgr(0.1s) → 板型分支 runDictPen（Orange）。【确证】脚本原文（E-9f4a867d5119）；运行时顺序【推断】
- 套接字/共享内存：ota_mgr 的 ubus 事件名（`yd_ota_mgr.status` 等）、/dev/shm/ota_mgr0、/userdata/cfg/ota_shm_data；无 systemd/docker 容器痕迹（BusyBox init + rcS，与 L1-01 一致）。【确证】字符串 + L1-01 E-0f3b5c4ff473

## 8. 运行证据（recorded）

- 活体（只读窗口，uptime 15404.41 s）cmdline、/proc/mounts、/dev/block/by-name、ps、misc 四段、`update_engine --misc=display`、binary sha256、dmesg grep 全文见 07 文件（E-f6c3f2e1e6af）。
- 快照 dmesg：仅普通启动链（Kernel command line → erofs mmcblk0p9 → Run /sbin/init）；`recovery`/`mmcblk0p8`/`OP-TEE`/`initramfs` 计数均 0；首时间戳 0.148659 s（无 U-Boot 日志）。见 08 文件（E-fb54aba5e4b2）。
- 活体 dmesg grep slot/recovery/misc 无输出（BusyBox dmesg 该命令空集，退出码 0）。【确证】（E-f6c3f2e1e6af）

## 9. 证据索引（本桶，E-id 可回 manifest）

| E-id | 文件 | 关键内容 | 类型 |
|---|---|---|---|
| E-32729620fcab | evidence/L1-03/01_image_hashes.txt | 12 镜像全量哈希；a/b 比较；uboot 差异簇；boot/recovery 载荷哈希；resource FDT | replay |
| E-9f4a867d5119 | evidence/L1-03/02_recovery_ramdisk.txt | recovery FIT/ramdisk/cpio/脚本/RSCE；与 rootfs 对照 | replay |
| E-b805c80635ae | evidence/L1-03/03_misc_ab_layout.txt | misc 三块结构与 CRC；字段表 | replay |
| E-a8ec68bd35aa | evidence/L1-03/04_uboot_ab_state_machine.txt | bootcmd、recovery 入口判定、tries 递减反汇编 | replay |
| E-dabe94674a18 | evidence/L1-03/05_update_engine_ota.txt | update_engine/ota_mgr/ota_download 字符串与反汇编、依赖 | replay |
| E-30d968b54b96 | evidence/L1-03/06_rootfs_scripts_ota.txt | rootfs 脚本原文与调用串、ramdisk 哈希对照 | replay |
| E-f6c3f2e1e6af | evidence/L1-03/07_live_runtime.txt | 活体只读现场 | recorded |
| E-fb54aba5e4b2 | evidence/L1-03/08_dmesg_snapshot.txt | 快照 cmdline/dmesg/mounts/分区 | replay |
| E-ae6198575596 | evidence/L1-03/09_cpio_ownership.txt | recovery ramdisk cpio uid/gid 真实分布（2,374/2,376 为 0/0；run/dbus=1000/1000、var/www=33/33） | replay |
| E-856174451bf4 | evidence/L1-03/README.md | 重放说明与口径 | replay |
| E-0090782f9ddc | evidence/L1-03/scripts/collect_l1_03.py | 采集/分析脚本 | replay |
| E-547f79ef6de7 | evidence/L1-03/scripts/probe_cpio_ownership.py | cpio uid/gid 分布重算脚本 | replay |
| E-06dc68d11427 | evidence/L1-03/scripts/collect_live_ab.sh | 活体只读命令脚本 | recorded |
| E-ff802355cbfe | evidence/L1-03/scripts/run_live_capture.py | 活体采集执行器 | replay |
| E-582c4d35dc1c | evidence/L1-03/scripts/make_manifest.py | manifest 生成器 | replay |

跨桶引用：L1-01 E-993d0d29252b（镜像哈希）、E-9b962e6f78b7（FIT 结构）、E-2299e22f3d0c（trust/misc）、E-4e498d68942e（uboot bootcmd/字符串）、E-e9f33f0d473b（cmdline/dmesg）、E-78ec8d85c285（分区/挂载）、E-0f3b5c4ff473（init 脚本）；L2-04 E-394a18162f72（ps）、E-f0a5e94bb53d（run 脚本）、E-7750b0a762ef（init.d）、E-f6672f6800a4（时序）。

## 10. 未知、边界与 Proposal

- 未知项见 front-matter `unknowns`（9 条）。
- **Proposal: numbers.json 新增** `l1_03_images_recomputed = 12`、`l1_03_images_match_sha256sums = 12`（source: evidence/L1-03/01_image_hashes.txt；method: 12 镜像全量 sha256 与 SHA256SUMS 逐项相等；snapshot: SNAP-2026-12-15）。
- **Proposal: numbers.json 新增** `l1_03_uboot_a_uboot_payload_bytes = 785088`、`l1_03_uboot_b_uboot_payload_bytes = 784976`、`l1_03_uboot_ab_diff_bytes = 1210976`、`l1_03_uboot_ab_diff_clusters = 418`（source: evidence/L1-03/01_image_hashes.txt；method: FIT data-size + 全分区字节比较；same snapshot）。
- **Proposal: numbers.json 新增** `l1_03_recovery_kernel_offset = 64000`、`l1_03_recovery_kernel_bytes = 9916424`、`l1_03_recovery_fdt_bytes = 61467`、`l1_03_recovery_ramdisk_offset = 9980928`、`l1_03_recovery_ramdisk_gz_bytes = 55272426`、`l1_03_recovery_ramdisk_raw_bytes = 131407360`、`l1_03_recovery_resource_offset = 65253376`、`l1_03_recovery_resource_bytes = 283136`、`l1_03_recovery_resource_entries = 11`（source: evidence/L1-03/02_recovery_ramdisk.txt；method: FIT 切片 + gzip 解压 + RSCE 解析；same snapshot）。
- **Proposal: numbers.json 新增** `l1_03_recovery_cpio_entries = 2376`、`l1_03_recovery_cpio_regular = 1297`、`l1_03_recovery_cpio_dirs = 196`、`l1_03_recovery_cpio_symlinks = 882`、`l1_03_recovery_cpio_chardev = 1`、`l1_03_recovery_version = "4.8.3"`、`l1_03_rootfs_version = "4.8.7"`（source: evidence/L1-03/02_recovery_ramdisk.txt、06_rootfs_scripts_ota.txt；method: newc cpio 遍历 + /Version 直读；same snapshot）。
- **Proposal: numbers.json 新增** `l1_03_misc_nonzero_bytes = 320`、`l1_03_misc_ab_offset = 2048`、`l1_03_misc_ab_struct_bytes = 32`、`l1_03_misc_slot_a_priority = 15`、`l1_03_misc_slot_b_priority = 14`、`l1_03_misc_tries_remaining = 3`、`l1_03_misc_successful_boot = 0`、`l1_03_misc_bootloader_block_offset = 16384`、`l1_03_misc_bootloader_block_bytes = 1088`、`l1_03_misc_updateinfo_offset = 1048576`、`l1_03_misc_updateinfo_bytes = 512`（source: evidence/L1-03/03_misc_ab_layout.txt；method: misc.img 字节解析 + zlib crc32(BE)；same snapshot）。
- **Proposal: conflicts.md 可选登记（open）**：recovery ramdisk 4.8.3 vs 主 rootfs 4.8.7 的版本不一致（九项同位文件哈希不同）；owner 建议整合编辑/证据管理员。（E-9f4a867d5119、E-30d968b54b96）
- 与 numbers.json 既有键的核对：本卡用到的 `l0_02_partitions=12`（by-name 12 条，见 08 文件）与 `l2_04_guardian_restart_delay_s=1`（guardian_run，引用 L2-04）一致；未发现与本卡实测相冲突的既有数值键。【确证】（E-fb54aba5e4b2）

## 11. 复现命令

```sh
# 1) 静态证据（重算哈希、解析 FIT/misc/cpio、capstone 反汇编、rootfs 摘录）
python evidence/L1-03/scripts/collect_l1_03.py --fw <fw_dump> --rootfs <rootfs_x>
# 或 rootfs_x 在远端解包树：
python evidence/L1-03/scripts/collect_l1_03.py --fw <fw_dump> --ssh-cmd "<ssh>" --rootfs-prefix <rootfs_x>

# 2) 活体只读采集（recorded；设备状态可变）
python evidence/L1-03/scripts/run_live_capture.py --ssh "<ssh-to-pen>"

# 3) 设备侧核对（只读；输出见 07）
cat /proc/cmdline; /usr/bin/update_engine --misc=display
dd if=/dev/block/by-name/misc bs=1 skip=2048 count=64 2>/dev/null | od -An -tx1 -v
dd if=/dev/block/by-name/misc bs=1 skip=1048576 count=48 2>/dev/null | od -An -tx1 -v
ps w | grep -E 'ota_mgr|runOtaMgr|guardian_run' | grep -v grep

# 4) manifest
python evidence/L1-03/scripts/make_manifest.py
```

- 数字口径：本卡所有数字均可在 §9 对应 E 文件复算；新数字已在 §10 写 Proposal；未改动 numbers.json / coverage.json / glossary.md / conflicts.md / SPEC.md。【确证】（E-32729620fcab、E-b805c80635ae、E-9f4a867d5119）
