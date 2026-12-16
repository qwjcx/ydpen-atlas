---
id: L2-01
layer: L2
title: init体系与init.d脚本
rubric: F
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: L2 init 体系：BusyBox init / /etc/inittab → rcS/rcK → /etc/init.d 24 项（20 个 S 脚本 + .usb_config/ninfod.sh/rcS/rcK）的逐项职责、顺序、依赖、权限与运行态核对
owner: w2
reviewer: ""
evidence: evidence/L2-01/manifest.json
unknowns:
  - "rcK 停机关机路径未实跑：24 项 stop 分支的实际输出与失败处理未观测"
  - "S10async_commit.sh 的 modetest 存在，但 ASYNC_COMMIT 是否实际生效未观测"
  - "S99-auto-reboot 的 power_lost_test.sh 分支仅见文件存在，后台 source 的副作用未验证"
  - "S99_run_test_scripts 的 skip_login.sh 存在，但是否常驻及作用未验证（探针 ps 未见其进程）"
  - "S99collect_panic 的 pstore panic 复制分支未在 panic 条件下触发"
  - ".usb_config 的消费者 /usr/bin/S98usbdevice 不在 /etc/init.d；开机由谁调用、usb_mtp_en 是否生效未知"
  - "ninfod.sh 为 0644 且不匹配 S??*，rcS 不会执行；是否存在其他调用点未知"
  - "S99input-event-daemon 复制后的 /data/cfg/input-event-daemon.conf（764 B）比模板 /etc/input-event-daemon_Orange.conf（761 B）大 3 B，原因未知"
  - "S20urandom 的 /var/lib/random-seed 实测不存在；保存失败是否仅因根只读未取到 stderr"
  - "S49ntp 的 ntpd -gq 触发与 480 s 轮询未做断网/恢复实验；ps 时无 ntpd 常驻，仅 syslog 有历史行"
updated_at: 2026-12-15
---

# L2-01 init体系与init.d脚本

> 快照 SNAP-2026-12-15。范围：用户态 init（BusyBox init）→ `/etc/inittab` → `rcS/rcK` → `/etc/init.d` 的 24 个条目，逐项说明做什么、顺序、依赖、状态机与运行态核对。
> 证据短别名 `E-<sha256[:12]>` 在本桶 [manifest](../evidence/L2-01/manifest.json) 或 cited 桶的 manifest 中可解析。脚本行号均指脚本自身行号。
> 置信约定：**【确证】** = 本快照原始文件/二进制直接证据，或已记录条件的运行态采集；**【推断】** = 由直接证据推导、未直接观测；**【未知】** = 本桶范围内未确认。

## 0. 结论速览

1. **PID 1 是 BusyBox init，不是 systemd/sysvinit。** 实测 `/proc/1/exe=/usr/bin/busybox`、cmdline `init`、Name=init、PPid=0、Uid=Gid=0、CapEff=000001ffffffffff；`/sbin/init → ../bin/busybox`（/sbin → usr/sbin）；内核日志 `Run /sbin/init as init process` 在 0.784806 s。【确证】（E-394a18162f72、E-b596d2db6ca8、E-cd4ebb14ab72）
2. **`/etc/inittab` 只有 10 条有效行**：6 条 `sysinit`（mount proc → mkdir /dev/pts → mkdir /dev/shm → mount -a → hostname → **rcS**）、1 条 `respawn`（`-/bin/login`）、3 条 `shutdown`（rcK → swapoff -a → umount -a -r）。guardian、ttyFIQ0 getty、ctrlaltdel 三行被注释。【确证】（E-c51d9c4796c9、E-7750b0a762ef）
3. **rcS 是唯一 S 脚本调度器**：先 `source /etc/profile`，再按 shell 通配字典序跑 `/etc/init.d/S??*`，共 **20 个 S 脚本**；其中 `*.sh` 只有 2 个（S10async_commit.sh、S21mountall.sh），在子 shell 里 `set start; . $i`，其余 18 个 `$i start` 另起进程。**不检查返回码、失败不中断**。rcK 用 `ls -r` 逆序传 `stop`。【确证】（E-c51d9c4796c9、E-7750b0a762ef）
4. **目录 24 项 = 20 个 S 脚本 + rcS + rcK + ninfod.sh + .usb_config**，与 numbers.json `inventory_etc_initd_files=24` 一致。24 项的 sha256 与 inventory.json **24/24 全等**，与 2026-12-16 另一次开机只读复探的 live sha256 **也 24/24 全等**。【确证】（E-2ede4d27d098、E-b596d2db6ca8）
5. **S01systeminit（20,590 B）是事实上的启动总装**：早期 insmod 3 个触摸/摄像头驱动、关 watchdog、mdev -s、按需用内嵌 mountall 按 `/etc/fstab` 挂 `/userdata`；随后起 ubusd、S40network、音频参数、`guardian_run runDictPen` → 等 `/tmp/MiniappCreateFinishFlag=Finish`（计数器 9,000,000、每轮 200 ms 减 100000 → 最多 90 轮≈18 s 墙钟；超时仅打印不中止）→ runSysconfigMgr/runSoundPlayer → CaptureFrame+3A → runDbus → runWpas/runWifiMgr。【确证】（E-c51d9c4796c9、E-7750b0a762ef、E-cd4ebb14ab72、E-f6672f6800a4）
6. **S20blocklink → S21mountall.sh 有硬依赖**：S20blocklink（第 4 个）建 `/dev/block/by-name` 12 条软链；S21mountall.sh（第 6 个）按 `/etc/fstab_userdisk` 用 `/dev/block/by-name/userdisk` 挂 `/userdisk`（fsck、修 journal），并把日志写到 `/tmp/mountall.log`、`ubus send system_boot_phase2.status`、`touch /tmp/SecondaryStartupFlag`。这三项在快照与复探里都能对上。【确证】（E-d935819986b2、E-f0a5e94bb53d、E-b596d2db6ca8、E-cd4ebb14ab72）
7. **daemon 段的实测落点**：syslogd/klogd 由 S22syslogd/S23klogd 起（ps 4.40 s/4.41 s）；S22-app-launcher 起 runSoundRecord（4.40 s）；S41dhcpcd 起 dhcpcd（4.88 s，uid 1001）；S49ntp 起 watch_ntpd.sh（4.93 s）；S50launcher 起 6 个 guardian_run 入口（4.94–5.04 s）；S80dnsmasq（5.13 s）；S99crond（5.31 s）；S99input-event-daemon（5.55 s）。【确证】（E-f6672f6800a4、E-394a18162f72）
8. **不是所有条目都会产生常驻进程**：S23sysctl 的 5 个配置源实测全不存在（无配置可应用）；S20urandom 的 seed 文件不存在；S10async_commit.sh 无可见日志；ninfod.sh 非 S??* 且 0644，不会被 rcS 执行，ps 无 ninfod；.usb_config 是数据文件，由不在 `/etc/init.d` 的 `/usr/bin/S98usbdevice` 读取，开机消费者【未知】。【确证】（E-b596d2db6ca8、E-bea62bc2a652、E-d935819986b2）；【未知】（USB 开机触发）
9. **S99 收尾段的板上事实**：`/userdisk/corefile/mountall.log`（500 B）与 `/tmp/mountall.log` 一致 → S99collect_panic 的 `cp /tmp/mountall*` 已执行；crontab 实测只有 S99crond 写入的 2 行（`*/2 check_user_space.sh`、`*/1 hwclock -w`）；`/userdata/rockchip-test/power_lost_test.sh` 与 `/userdisk/skip_re/skip_login.sh` 存在 → S99-auto-reboot / S99_run_test_scripts 的条件分支已具备触发文件。【确证】（E-b596d2db6ca8）
10. **深度 II 的原因**：启动链顺序、守护进程落点、权限与首批副作用有运行证据；但 24 项的 stop/rcK 停机路径、无人值守条件分支（panic 恢复、自动重启测试、skip_login）、故障注入均未执行，按 SPEC §2.1「卡级深度取关键项最低值」收口为 II。

## 1. 口径、记录条件与新增证据

### 1.1 三套记录，不可混用

| 记录 | 时间 / 条件 | 用到的内容 | 证据 |
|---|---|---|---|
| 快照静态（SNAP-2026-12-15） | rootfs.tar + fw_dump/meta + inventory.json | 24 项原文与哈希、inittab、dmesg 启动段 | E-2ede4d27d098、E-c51d9c4796c9、E-d935819986b2、E-cd4ebb14ab72 |
| L2-04 运行态主采集 | 2026-12-15 单次开机；btime=1797340550；ps 时 up 24:37（节点时间 21:40 前后） | ps / 派生 starttime 时序、日志、socket 权限 | E-394a18162f72、E-f6672f6800a4、E-e1d23e1fd20a、E-d6fce8977f12、E-6e62260d3749 |
| 本桶只读复探（R2） | 2026-12-16 02:11:46 CST；up 3:48；**另一个启动周期** | PID1、24 项 live sha256、守护进程、cron、sysctl、input-event、条件文件、工具存在性 | E-b596d2db6ca8、E-4f2e993e8021 |

- 快照 rootfs.tar 的 sha256 与 `fw_dump/SHA256SUMS` 一致；归档尾部缺标准 tar EOF 填充，tar.exe 报 "Truncated input file"，Python tarfile 无法整档索引；按成员用 bsdtar 提取后 24 个 init.d 文件与 inventory 的 size/sha256 **全等**。【确证】（E-2ede4d27d098、E-64c9e0fae377）
- R2 复探只读、无写入/重启/kill，输出不含 SN/MAC/hostname/设备 IP；其 24 项 sha256 与快照全等，但**时间戳与 ps PID 不与 L2-04 混算**。【确证】（E-b596d2db6ca8）

### 1.2 本桶新增证据

| 文件 | E 编号 | 内容 |
|---|---|---|
| `01_initd_inventory.txt` | E-2ede4d27d098 | 24 项 size/mode/sha256，按 rcS 字典序编号，tar==inventory 全 MATCH |
| `02_inittab_rcS_rcK_profile.txt` | E-c51d9c4796c9 | inittab、rcS、rcK、/etc/profile 与 profile.d/*.sh 原文 |
| `03_initd_other12.txt` | E-d935819986b2 | L2-04 未收录的 12 项全文（10 个 S 脚本 + ninfod.sh + .usb_config） |
| `04_crossref_l204.txt` | E-8c67294f26d4 | 24 项全文位置对照（本桶 02/03 或 L2-04/03_initd.txt 行范围） |
| `05_snapshot_dmesg_init.txt` | E-cd4ebb14ab72 | 快照 dmesg 的 init 链标记（原行号）+ meta/initd_ls.txt 原文 |
| `06_live_probe.txt` | E-b596d2db6ca8 | 2026-12-16 只读复探输出（PID1/哈希/进程/文件/链接/工具） |
| `07_usb_config_consumer.txt` | E-bea62bc2a652 | rootfs_x 只读核对：S98usbdevice 对 .usb_config 的引用、init.d 缺席、usbconfig 调用点 |
| `scripts/*` | E-64c9e0fae377、E-7990f9d98c75、E-4f2e993e8021、E-61c639b032d9 | 离线生成、manifest、复探脚本、脱敏扫描 |
| `README.md` | E-1d0c2493434f | 本目录说明、复现命令、记录条件与局限 |

### 1.3 复现（工作目录：ydpen-atlas/）

```sh
python evidence/L2-01/scripts/build_evidence.py     # 生成 01–05（需同级 fw_dump/rootfs.tar）
ssh -i <key> -p 2222 root@<pen-ip> "sh -s" < evidence/L2-01/scripts/probe_live.sh > /tmp/06_live_probe.txt
python evidence/L2-01/scripts/make_manifest.py
python evidence/L2-01/scripts/redact_scan.py docs/L2-01-init体系与init.d脚本.md
```

## 2. 总入口：kernel → /sbin/init（BusyBox init）→ /etc/inittab

### 2.1 PID 1 身份

| 事实 | 观测 | 置信 |
|---|---|---|
| 内核接续进程 | dmesg `[0.784806] Run /sbin/init as init process` | 【确证】（E-cd4ebb14ab72） |
| /sbin/init 实为 BusyBox | `/sbin → usr/sbin`，`/sbin/init → ../bin/busybox`；rootfs 清单同 | 【确证】（E-b596d2db6ca8、E-2ede4d27d098） |
| PID 1 可执行文件与参数 | `exe=/usr/bin/busybox`，cmdline=`init`；ps 第 1 行 `init`，PPID 0 | 【确证】（E-394a18162f72、E-b596d2db6ca8） |
| PID 1 身份 | Name=init、State=S、Uid=0、Gid=0、CapEff=000001ffffffffff | 【确证】（E-b596d2db6ca8、E-394a18162f72） |
| BusyBox 位 | /bin/busybox 与 /usr/bin/busybox 均 `-rwsr-xr-x` 833,992 B | 【确证】（E-b596d2db6ca8） |
| init 读取 /etc/inittab | inittab 存在且其行为与实测一致（`-/bin/login` 进程、rcS 打点出现） | 【确证】文件与打点；【推断】按 BusyBox init 惯例读取 |

### 2.2 /etc/inittab 有效行（10 条）

| 行 | action | 进程 | 作用与核对 |
|---:|---|---|---|
| 17 | sysinit | /bin/mount -t proc proc /proc | 先挂 /proc（后续脚本依赖 /proc/sys、/proc/sys/kernel/hotplug） |
| 18 | sysinit | /bin/mkdir -p /dev/pts | devpts 挂载点 |
| 19 | sysinit | /bin/mkdir -p /dev/shm | shm 挂载点 |
| 20 | sysinit | /bin/mount -a 2>/dev/null | 按 /etc/fstab 挂 proc/devpts/shm/tmp/run/sys/debug/pstore 与 `/dev/mmcblk0p11 → /userdata` |
| 21 | sysinit | /bin/hostname -F /etc/hostname | 主机名 |
| 23 | respawn | `-/bin/login` | 控制台登录常驻；前导 '-' 表示 login shell（argv[0] 带 '-'，ps 实测 `-/bin/login`） |
| 24 | sysinit | /etc/init.d/rcS | **S 脚本总调度入口**（最后一个 sysinit） |
| 34 | shutdown | /etc/init.d/rcK | 关机时逆序 stop 各 S 脚本 |
| 35 | shutdown | /sbin/swapoff -a | 关闭 swap |
| 36 | shutdown | /bin/umount -a -r | 卸载并 remount ro |

- 有效行计数：6 sysinit + 1 respawn + 3 shutdown = **10**；被注释的 3 条：`#::respawn:/usr/bin/guardian`、`#ttyFIQ0::respawn:/sbin/getty ...`、`#::ctrlaltdel:/sbin/reboot`。【确证】（E-c51d9c4796c9）
- runlevels 字段被 BusyBox init 忽略（inittab 头注释）；空 id 表示 `/dev/console`。【确证】文件注释（E-c51d9c4796c9）
- **respawn 实测**：L2-04 ps 中 `-/bin/login` PID 1588，ELAPSED 0:08，而 init ELAPSED 24:37（说明 login 在快照前刚被重新拉起）；R2 复探中 login PID 1583、PPID 1 在跑。【确证】（E-394a18162f72、E-b596d2db6ca8）；【推断】由 `::respawn` 维持（ELAPSED 差异 + PPID 1）。
- **shutdown 三条未观测**：只读窗口未重启，rcK 的实测行为【未知】。【未知】（E-c51d9c4796c9 仅原文）
- 顺序说明：`-/bin/login` 在文件里位于 rcS 之前，但 rcS 是 sysinit；实测 0.90 s 已见 rcS 首个脚本打点，而 login 的 ELAPSED 很短 → 【推断】init 先顺序跑完 sysinit 再进入 respawn 循环（BusyBox 惯例），与观测自洽。

## 3. rcS / rcK 调度器

### 3.1 rcS（428 B，0755，sha256 75103f45…）

原文要点（E-c51d9c4796c9、E-7750b0a762ef）：

1. `source /etc/profile`（rcS:7）：`PATH=/bin:/sbin:/usr/bin:/usr/sbin`、`COLUMNS=512`、alias、PS1、EDITOR，并 source `/etc/profile.d/*.sh`。其中 `bootenv.sh` 从 `/proc/cmdline` 取 `slot_suffix` 导出 `SLOT`（活动槽 `_a`）、取 `serialno` 导出 `SN`；本快照 cmdline 无 `serialno=` → `SN` 大概率为空【推断】。`SLOT` 被 `runDictPen` 的崩溃重启条件使用（`$SLOT != "_r"`）。【确证】profile 与 bootenv.sh 原文（E-c51d9c4796c9）；cmdline（E-e9f33f0d473b、E-d5ee821d4e46）
2. `for i in /etc/init.d/S??* ; do`（rcS:9）：shell 通配，**字典序即执行序**（ASCII 下 `-` < `_` < 字母、`S01D` < `S01s` 等，与 20 项清单一致）。
3. `[ ! -f "$i" ] && continue`（rcS:12）：跳过悬空链接/非普通文件；**没有可执行位检查**。
4. `case "$i" in *.sh)`（rcS:14–22）：在子 shell `( trap - INT QUIT TSTP; set start; . $i )` 里 **source** 执行（`$1=start`；子 shell 隔离，脚本内 exit 只退出子 shell）。
5. 其余 `$i start`（rcS:24–26）：fork 执行（依赖 shebang 与可执行位）。
6. **rcS 不收集/不检查每个脚本的退出码**，失败也不会停止后续脚本（静态）。

### 3.2 rcK（423 B，0755，sha256 29f26aa1…）

- `for i in $(ls -r /etc/init.d/S??*) ; do`（rcK:7）：**逆序**；`[ ! -f ]` 跳过；`*.sh` 在子 shell 里 `set stop; . $i`，其余 `$i stop`（rcK:12–25）。【确证】（E-c51d9c4796c9）
- 由 inittab 第 34 行 shutdown 触发，位于 swapoff/umount 之前。【确证】文件；【未知】实际停机关机表现。

### 3.3 两种派发方式（20 个 S 脚本）

| 方式 | 数量 | 文件 |
|---|---:|---|
| 子 shell source（`*.sh`） | 2 | S10async_commit.sh、S21mountall.sh |
| fork 执行 `$i start` | 18 | 其余 18 个 S 脚本 |

【确证】（E-2ede4d27d098）。含义：`*.sh` 的变量/函数不污染 rcS 主 shell；其内 `exit` 不会终止 rcS；非 .sh 脚本必须自带 shebang 且可执行（实测 18 个均 0755）。【推断】（shell 语义）

## 4. /etc/init.d 24 项总表

执行序为 rcS 字典序；非 S 项标 “—”。sha256 全值见 E-2ede4d27d098。

| # | 条目 | B | 权限 | sha256[:12] | 一句话职责 | 运行态/证据 |
|---:|---|---:|---|---|---|---|
| — | rcS | 428 | 0755 | 75103f450cea | inittab sysinit 调用的 S 脚本调度器 | 其子脚本打点可见【确证】 |
| — | rcK | 423 | 0755 | 29f26aa195e4 | shutdown 逆序 stop 调度器 | 未观测【未知】 |
| — | ninfod.sh | 471 | 0644 | fc84dfead3ef | /usr/sbin/ninfod 的手工启停包装 | 不被 rcS 执行；ps 无 ninfod【确证】 |
| — | .usb_config | 11 | 0644 | 4d5968489a2b | USB gadget 功能列表（`usb_mtp_en`） | 消费者不在 init.d【未知】 |
| 1 | S01DisableDebugUart | 349 | 0755 | 9326c8d50b6a | kmsg 打点、single_drm、hwclock -t、devmem 关调试 UART | dmesg 0.900601 “S01 run”【确证】 |
| 2 | S01systeminit | 20590 | 0755 | 1727ccfffeea | 启动总装：驱动/mdev/mountall/ubusd/业务与音频/相机/dbus/wifi | dmesg + ps 时序【确证】 |
| 3 | S10async_commit.sh | 428 | 0755 | b6ca18fbdbca | 对所有 rockchip DRM plane 设 ASYNC_COMMIT=1 | modetest 存在；效果未观测【未知】 |
| 4 | S20blocklink | 626 | 0755 | 0ac6214ca339 | 建 /dev/block/by-name 12 条分区软链 | live 12 条软链与脚本一致【确证】 |
| 5 | S20urandom | 1684 | 0755 | e9c45a92f7fe | 开机载入/保存 /var/lib/random-seed | seed 实测缺失【确证】 |
| 6 | S21mountall.sh | 11894 | 0755 | 8e6dc89f6565 | 按 fstab_userdisk fsck/挂 /userdisk，发 phase2 信号 | 日志+flag+dmesg【确证】 |
| 7 | S22-app-launcher | 284 | 0755 | 4f114cdbcd01 | freq_adj high；guardian_run runSoundRecord | ps 4.40 s 落点【确证】 |
| 8 | S22syslogd | 1128 | 0755 | 02ebed213a7d | 启 syslogd（-O /userdata/syslog/messages） | ps 4.40 s【确证】 |
| 9 | S23klogd | 1004 | 0755 | e2f967bf7859 | 启 klogd | ps 4.41 s【确证】 |
| 10 | S23sysctl | 2804 | 0755 | a989161398e7 | 依次应用 5 个 sysctl 配置源 | 5 源实测全缺【确证】 |
| 11 | S40load_modules | 413 | 0755 | 69b1451052bf | 调 /usr/bin/load_module.sh 批量 insmod | dmesg 4.4656–4.8956 s【确证】 |
| 12 | S41dhcpcd | 617 | 0755 | cd5629091708 | 启 dhcpcd（-f /etc/dhcpcd.conf） | ps 4.88 s，uid 1001【确证】 |
| 13 | S49ntp | 763 | 0755 | e8b5508a34c5 | 启 /usr/bin/watch_ntpd.sh 定时一次性对时 | ps 4.93 s 在跑【确证】 |
| 14 | S50launcher | 1683 | 0755 | 5af932440360 | guardian_run 起 6 个监控/蓝牙/OTA 入口 + en_swap.sh | ps 4.94–5.04 s【确证】 |
| 15 | S80dnsmasq | 427 | 0755 | 8a994fff289c | 启 /usr/sbin/dnsmasq（需 /etc/dnsmasq.conf） | ps 5.13 s【确证】 |
| 16 | S99-auto-reboot | 546 | 0755 | ff627473ef7b | 条件 source rockchip-test 的 power_lost_test/auto_reboot | power_lost_test.sh 存在【确证】 |
| 17 | S99_run_test_scripts | 478 | 0755 | 684bec501879 | 条件后台跑 /userdisk/skip_re/skip_login.sh | skip_login.sh 存在【确证】 |
| 18 | S99collect_panic | 905 | 0755 | 1233546e0bbf | pstore panic 转存 + 建 corefile + 拷 mountall 日志 | corefile/mountall.log 已见【确证】 |
| 19 | S99crond | 579 | 0755 | a1daf6cae717 | 写 2 行 crontab 并起 crond | ps + crontab -l 一致【确证】 |
| 20 | S99input-event-daemon | 5585 | 0755 | d85093772603 | 按板型选 conf、bind mount、起 input-event-daemon | ps + /proc/mounts【确证】 |

计数核对：24 项（20 S + 4 其他）= numbers.json `inventory_etc_initd_files`。【确证】（E-2ede4d27d098）


## 5. 逐项剖析（24 项）

### 5.1 调度器与目录辅助项（4）

#### rcS
- **做什么**：`source /etc/profile` 后按字典序对 20 个 `S??*` 逐个传 `start`；`.sh` 子 shell source，其余 fork。
- **顺序**：inittab 第 24 行最后一个 sysinit。
- **依赖**：`/etc/profile` 与 `/etc/profile.d/*.sh`（已含在 02 证据）；目录本身可读（erofs 只读）。
- **状态机**：无失败处理；不聚合退出码；不等待后台子进程（脚本内 `&` 由脚本自己管理）。
- **运行证据**：dmesg 顺序标记（S01 run 0.900601 → … → load modules 4.895653）与 ps starttime 分组顺序一致。【确证】（E-cd4ebb14ab72、E-f6672f6800a4）

#### rcK
- **做什么**：`ls -r` 逆序对 20 个 S 脚本传 `stop`；`.sh` 子 shell source，其余 `$i stop`。
- **顺序**：inittab 第 34 行 shutdown 首条（其后 swapoff、umount -a -r）。
- **依赖/状态机**：脚本自身 stop 实现的质量决定停机；rcK 不检查返回码。
- **运行证据**：无（未重启）。【未知】

#### ninfod.sh（471 B，0644）
- **做什么**：`NINFOD=/usr/sbin/ninfod`，`[ -x ] || exit 0`；start 直接 `$NINFOD`，stop/restart 用 `kill $(cat /var/run/ninfod.pid)`（脚本自己的 PID 文件）。/usr/sbin/ninfod 在盘（30,864 B，0755）。
- **为什么不会自启**：名字不匹配 `S??*`，且权限 0644（不可执行）；rcS 不调用；实测 ps 无 ninfod。【确证】（E-d935819986b2、E-b596d2db6ca8、E-2ede4d27d098）
- **未知**：是否有 init 之外的调用点。【未知】

#### .usb_config（11 B，0644）
- **内容**：`usb_mtp_en`（单行）。**不是脚本**，不是 rcS 的匹配项。
- **消费者**：/usr/bin/S98usbdevice 读取 `/etc/init.d/.usb_config` 并复制到 `/tmp/.usb_config`；`usb_mtp_en` 出现在其 case 分支（第 149 行）。【确证】（E-bea62bc2a652）
- **调用链断点**：`/etc/init.d/S98usbdevice` 在 rootfs 中 **不存在**（/etc/init.d 只有 24 项，复探目录列表同）；`/usr/bin/usbconfig` 却调用 `/etc/init.d/S98usbdevice restart|stop`；`/usr/bin/usbdevice_action.sh` 调 `/usr/bin/S98usbdevice start|stop`。因此 .usb_config 的**开机消费者/触发点未知**；`usb_mtp_en` 实际是否生效未知。【确证】路径缺席与引用（E-bea62bc2a652）；【未知】开机触发。

### 5.2 早期启动（rcS 1–6）

#### #1 S01DisableDebugUart（349 B）
- **做什么**：start：`echo "S01 run=================" > /dev/kmsg`；`single_drm &`；`hwclock -t`（注释称设时区 Asia/Shanghai）；`devmem 0xff080018 32 0x110000`（注释 "disabled debug uart i/o"）。stop：sleep 0.5。
- **顺序/依赖**：第 1 个 S 脚本；依赖 /usr/sbin/devmem、/usr/sbin/hwclock、/usr/bin/single_drm（R2 实测均存在）。【确证】（E-b596d2db6ca8）
- **运行证据**：快照 dmesg L501 `[0.900601] S01 run=================`（init 0.784806 之后第一条用户态打点）→ 脚本确实第 1 个执行。【确证】（E-cd4ebb14ab72）
- **边界**：寄存器写入值来自脚本；未回读寄存器，故“调试 UART 被关闭”为【推断】（与 L1-01 §5.4 一致）。

#### #2 S01systeminit（20,590 B，启动总装）
- **start 主流程（按脚本行号）**：
  1. 早期驱动：`cd /system/lib/modules; insmod hynitron_touch.ko &; insmod dw9714.ko &; insmod gc05a2.ko &`（612–614）。
  2. 关 watchdog：`echo stop > /sys/class/misc/watchdog/control`（617）；`/sbin/ifup -a &`（618）。
  3. mdev：写 hotplug、`mdev -s`，kmsg 打点 “S10udev / S10udev end”（620–623）。**注意：dmesg 里的 “S10udev” 来自本脚本，不是独立 S10udev 文件。**
  4. `/userdata` 清理与挂载：若 `/userdata/lost+found` 非空则清空 `/userdata/miniapp/*` 与 lost+found；若 `/userdata` 未挂载或 `/sys/kernel/userdata/need_fsck` 存在 → umount，然后 `mountall`（内嵌函数，读 `/etc/fstab`（513）），日志 `/tmp/mountall_userdata_<ts>.log`（631–639）。
  5. ubusd：`guardian_run ubusd &`（641）；`LC_ALL=zh_CN.utf8`；`mkdir -p /data/cfg /data/applog`（643–644；/data→userdata 软链，R2 实测解析到 /userdata）；`/usr/bin/S40network start &`（646，非 init.d 的 wifi 模块加载脚本）；若缺则复制 dnsmasq.conf 到 /userdata/bin、debug.cfg 到 /data/cfg（647–653）；`audio_params_init_on_orange`（553–574，后台等 sysconfig-manager 后 alsactl restore + bind asound.conf + hal-audio）。
  6. Miniapp 与等待：`guardian_run /usr/bin/runDictPen &`（578）→ `wait_miniapp_finish`（528–551）：若 `/tmp/MiniappCreateFinishFlag` 不存在则循环，存在且内容为 `Finish` 即 break；每轮 `usleep 200000`（200 ms）并减 100000，初值 9,000,000 → 最多 90 轮 ≈ 墙钟 18 s（名义 9,000,000 µs）；超时仅打印 `Waiting miniapp start timeout!` 后继续，不中止（533–549）。等待结束写 kmsg `start miniapp over`，sleep 0.3，起 `guardian_run /usr/bin/runSysconfigMgr &`（582）与 `guardian_run /usr/bin/runSoundPlayer start &`（584），sleep 0.1。
  7. 相机：`touch /tmp/.3A_not_init`；`guardian_run /usr/bin/runCapFrame &`；`/usr/bin/load_3A_server.sh &`（592–598）。
  8. IO 小动作：`i2cget -f -y 0 0x20 0xec`，若 bit3 置位则 `i2cset … 0x02`（661–664）。
  9. 总线与连接：`/usr/bin/runDbus start`（669，前台）；`guardian_run /usr/bin/runWpas &`（670）；`guardian_run /usr/bin/runWifiMgr &`（671）。
- **内嵌 mountall 与 S21mountall.sh 的差异**：本脚本 `AUTO_MKFS=1` 硬编码（473）；`handle_oem_command` 调用被注释（436）；`prepare_mountall` 用 `strings "$MISC_DEV"` 但全脚本没有给 `MISC_DEV` 赋值（470）→ OEM 命令扫描为空；挂载表是 `/etc/fstab`（513，含 userdata p11）。S21mountall.sh 则用 `/etc/fstab_userdisk`、定义了 `MISC_DEV`（第 6 行）、AUTO_MKFS 仅在 `/.auto_mkfs` 存在时启用（475）。【确证】两脚本原文（E-c51d9c4796c9、E-d935819986b2）
- **stop 分支**（673 起）：`S40network stop`；若 /proc/sys/kernel/hotplug 存在则只打印，否则 udevadm stop/udevd；`killall runSoundRecord runDictPen`、`killall -9 miniapp SoundRecord`；`capture_frame_stop`（`echo >/tmp/guard_list`、kill runCapFrame、`umount /userdata`）；`killall rkaiq_3A_server`。未观测。【确证】静态；【未知】实跑
- **运行证据**：快照 dmesg：0.919508 S10udev → 0.919982 end → 0.962182 `start miniapp` → 1.043290 `before miniapp` → 1.999528 `start miniapp over` → 2.412209 `start early app over`；L2-04 独立开机：ubusd 0.65 s、runDictPen 0.68 s、miniapp 0.76 s、sysconfig-manager/SoundPlayer 2.02 s、runCapFrame 2.14 s、rkaiq_3A 2.21 s、dbus 2.22 s、runWpas/runWifiMgr 2.23 s、CaptureFrame 2.39 s、wpa_supplicant 2.51 s、wifi-manager 2.71 s——顺序与脚本完全同构；`/tmp/MiniappCreateFinishFlag` 6 B 且存在。【确证】（E-cd4ebb14ab72、E-f6672f6800a4、E-b596d2db6ca8、E-d6fce8977f12）

#### #3 S10async_commit.sh（428 B，*.sh → source）
- **做什么**：`which modetest || exit 0`；对 `modetest` 列出的每个 plane 调 `modetest -M rockchip -aw <p>:ASYNC_COMMIT:1`（静默），意在默认打开 DRM 异步提交。
- **依赖**：/usr/bin/modetest（R2 实测存在）、rockchip DRM。
- **运行证据**：无直接日志/打点；【未知】是否成功、对显示是否有可观察影响。

#### #4 S20blocklink（626 B）
- **做什么**：若 `/dev/block/by-name` 目录不存在 → mkdir 并建 12 条绝对路径软链：uboot_a/b→p1/p2、trust_a/b→p3/p4、misc→p5、boot_a/b→p6/p7、recovery→p8、system_a/b→p9/p10、userdata→p11、userdisk→p12。stop 仅打印。
- **顺序/依赖**：第 4 个；是 S21mountall.sh（第 6 个，用 `/dev/block/by-name/userdisk` 与 `misc`）的前置。脚本幂等条件为“目录不存在”；若目录已由别处创建则整段跳过。
- **运行证据**：R2 实测 /dev/block/by-name 12 条软链与脚本映射逐条一致。【确证】软链存在且映射一致（E-b596d2db6ca8）；【推断】由本脚本创建（无法回溯开机时目录是否已存在）。

#### #5 S20urandom（1684 B）
- **做什么**：若 /dev/urandom 存在：读 /proc/sys/kernel/random/poolsize（bits/8，失败用 512 B）；start：若 `/var/lib/random-seed` 尺寸正确则 dd 入 /dev/urandom，再保存整池到该文件（umask 077）；stop 也保存 seed。可选 source /etc/default/urandom。
- **依赖**：`/var/lib/random-seed` 所在路径可写。
- **运行证据**：R2：`/var/lib/random-seed` **不存在**；`/var`、`/var/lib` 在只读 erofs 根上。脚本在 touch 失败时打印 “SKIP (read-only file system detected)”。【确证】seed 缺失（E-b596d2db6ca8）；【推断】init_rng 跳过、save 失败，熵池未跨重启持久化（未采集其 stdout）。

#### #6 S21mountall.sh（11894 B，*.sh → source）
- **做什么**：`MISC_DEV=$(realpath /dev/block/by-name/misc)`（6）；`mountall` 读 **/etc/fstab_userdisk**（515；仅一行 `/dev/block/by-name/userdisk /userdisk ext4 defaults 0 2`）。挂前若 blkid 非 ext4 则 tune2fs -j / -O extents,uninit_bg,dir_index + e2fsck -pf（502–505）；prepare_mountall：AUTO_MKFS 仅当 `/.auto_mkfs` 存在（475），SKIP_FSCK 仅当 `/.skip_fsck` 存在（482）；do_part：ext4→FSGROUP=ext2 工具组，fsck 若未跳过则 `fsck.ext2 -y`（实测日志段打印 e2fsck 1.46.5），必要时 resize，再 busybox mount。
- **start 收尾**：`LOGFILE=/tmp/mountall.log`（525）；`ubus send "system_boot_phase2.status" '{"status":"0"}'`（529，依赖 S01systeminit 的 ubusd 已在跑）；`touch /tmp/SecondaryStartupFlag`（530）；echo 到 /dev/kmsg；sleep 1；若 `/userdisk/Favorite/do_not_worry.txt` 存在 → 删除并 `reboot recovery`（534–536）。
- **stop/status**：no-op；restart/reload 退出码 3。
- **运行证据**：R2 `/tmp/mountall.log`（500 B）实录 “Will now mount all partitions in /etc/fstab / Handling userdisk: /dev/mmcblk0p12 /userdisk ext4 defaults 2 / Checking … e2fsck 1.46.5 / userdisk: recovering journal / … clean / Mounting … on /userdisk”；`/tmp/SecondaryStartupFlag` 存在；快照 dmesg L770 `[3.372141] system_boot_phase2.status`；L2-04 07_misc 同样见 SecondaryStartupFlag。【确证】（E-b596d2db6ca8、E-cd4ebb14ab72、E-d6fce8977f12）
- **注**：日志首行 echo 写 “/etc/fstab” 是硬编码文案，实际读 /etc/fstab_userdisk（515）；`rm /userdisk/Favorite/do_not_worry.txt -f` 在删除失败时可能报错，不影响后续。【推断】
- **依赖**：S20blocklink（by-name 软链）→ 本脚本；立即可用后 S50launcher 等使用 /userdisk。

### 5.3 服务与守护（rcS 7–15）

#### #7 S22-app-launcher（284 B）
- **做什么**：`freq_adj high`（3）；`/usr/bin/guardian_run /usr/bin/runSoundRecord start &`（4）。stop：killall guardian_run、SoundPlayer、SoundRecord、CaptureFrame（粗粒度，会连带同名的受管进程）。
- **依赖**：/usr/bin/freq_adj（R2 存在）、guardian_run、runSoundRecord（L2-04 04_runscripts）、`/oem/YoudaoDictPen/output/SoundRecord`。
- **运行证据**：L2-04 时序 4.40 s guardian_run 757、4.45 s SoundRecord 798。【确证】（E-f6672f6800a4、E-f0a5e94bb53d）

#### #8 S22syslogd（1128 B）
- **做什么**：DAEMON=syslogd，PIDFILE=/var/run/syslogd.pid，`SYSLOGD_ARGS=" -s 1200 -b 10 -l 7 -O /userdata/syslog/messages"`（6）；确保 `/userdata/syslog` 存在；`start-stop-daemon -b -m -S -q -p $PIDFILE -x /sbin/syslogd -- -n $SYSLOGD_ARGS`（19–20）；stop 用 `-K -p`；restart=stop+sleep1+start；reload=restart。
- **依赖**：/etc/default/syslogd 可选；/userdata 已挂（inittab/S01systeminit）；/etc/syslog.conf 规则（E-d6fce8977f12）。
- **运行证据**：L2-04 ps PID 766（PPID 1）`/sbin/syslogd -n -s 1200 -b 10 -l 7 -O /userdata/syslog/messages`，starttime 4.40 s；R2 PID 751 同参数；/userdata/syslog/messages 有内容（E-e1d23e1fd20a）。【确证】（E-394a18162f72、E-b596d2db6ca8、E-e1d23e1fd20a）

#### #9 S23klogd（1004 B）
- **做什么**：DAEMON=klogd，KLOGD_ARGS=""，同模板：`start-stop-daemon -b -m -S -q -p /var/run/klogd.pid -x /sbin/klogd -- -n`（16）。
- **运行证据**：L2-04 ps PID 771 `/sbin/klogd -n`（4.41 s）；R2 PID 760。【确证】（E-394a18162f72、E-b596d2db6ca8）

#### #10 S23sysctl（2804 B）
- **做什么**：SYSCTL_SOURCES 依次为 `/etc/sysctl.d/`、`/usr/local/lib/sysctl.d/`、`/usr/lib/sysctl.d/`、`/lib/sysctl.d/`、`/etc/sysctl.conf`（26）；若 /usr/bin/logger 存在用 run_logger 经 syslog，否则 run_std；对每个 *.conf 调 `/sbin/sysctl -p`；入口参数 start/restart/reload。
- **运行证据**：R2 实测这 5 个路径**全部不存在**（/etc/sysctl.conf、/etc/sysctl.d、/usr/local/lib/sysctl.d、/usr/lib/sysctl.d、/lib/sysctl.d 均 MISSING）→ 没有配置被应用。【确证】（E-b596d2db6ca8）；【推断】该脚本本次开机为 no-op（未采集其返回码/日志）。

#### #11 S40load_modules（413 B）
- **做什么**：start 调 `/usr/bin/load_module.sh`（11），按返回码打印 OK/FAIL；stop 只打印（无实际卸载）；restart=stop+start。
- **依赖**：/usr/bin/load_module.sh（不在本桶展开，见 L1-02 E-64d338ed4d4b）。
- **运行证据**：快照 dmesg L800 `[4.465624] start load modules…` 与 L918 `[4.895653] end load modules…`（约 0.43 s 窗口）；L1-02 统计该脚本 57 条 insmod、56 个不同文件名，其中 17 个 .ko 不在盘、39 个在盘，重复加载 typec/rfkill 等。【确证】（E-cd4ebb14ab72、E-cc2e1a92ea1c）

#### #12 S41dhcpcd（617 B）
- **做什么**：`CONFIG=/etc/dhcpcd.conf`（7），不存在则 exit 0；start：`start-stop-daemon -S -x /sbin/dhcpcd -p /var/run/dhcpcd.pid -- -f $CONFIG`（15）；stop：`-K -x /sbin/dhcpcd -p $PIDFILE -o`；reload：`dhcpcd -s reload`；restart：stop+sleep1+start。
- **运行证据**：L2-04 ps：dhcpcd manager PID 1025（PPID 1）+ privileged/network/control 三个 proxy（1026–1028）；manager 与 network/control 代理 uid=1001（dhcpcd 账号），privileged proxy 为 root；manager 4.88 s；配置项见 07_misc（option rapid_commit 等）。【确证】（E-394a18162f72、E-f6672f6800a4、E-d6fce8977f12）

#### #13 S49ntp（763 B）
- **做什么**：DAEMON=/usr/bin/watch_ntpd.sh；不可执行则 exit 0；start：`start-stop-daemon -S -q -x $DAEMON &`（19）；stop：先 `-K -q -n ntpd`，sleep 1，再 `-K -q -n watch_ntpd.sh`（23–26）；restart/reload 同。
- **watch_ntpd.sh 状态机（L2-04 04_runscripts）**：每 480 s 一轮；若 ps 无 ntpd 且（ping 0.pool.ntp.org 成功 **或** wlan0 无 inet 地址）→ `ntpd -gq &`（一次性校时后退出）；否则只打印。注意 `check_wlan0_ip` 在“无 inet”时返回 0（true），故开机尚未拿到 IP 时也可触发一次 `ntpd -gq`。【确证】脚本原文（E-f0a5e94bb53d）
- **运行证据**：L2-04 ps PID 1046 `/bin/sh /usr/bin/watch_ntpd.sh`（4.93 s，PPID 1）；R2 PID 1033 同，且 ps 无 ntpd（符合 -gq 一次性）；syslog 有 `ntpd[2213]` 启动横幅与 `time slew +0.013259 s`（持久化日志里的历史行）。【确证】（E-f6672f6800a4、E-b596d2db6ca8、E-e1d23e1fd20a）
- **未知**：断网/恢复时的重试与失败分支未实验。【未知】

#### #14 S50launcher（1683 B）
- **做什么**：start：`rm -rf /data/applog/ota.log`（18）；按序 `guardian_run_service <path>`（若文件存在：`guardian_run $path &` + sleep 0.01）：`/usr/bin/run_uevent_monitor`、`/usr/bin/run_input_event_monitor`（runWpas 注释）、`/usr/bin/runBluez`、`/usr/bin/runBlueAlsa`（runWifiMgr 注释）、`/usr/bin/runBtMgr`、`/usr/bin/runOtaMgr`（19–26）；最后 `/usr/bin/en_swap.sh`（27）。
- **stop**：`wpa_cli -i wlan0 disconnect`；`echo >/tmp/guard_list`；kill_services guardian_run；killall sysconfig-manager/CaptureFrame/wifi-manager/bt-manager/wpa_supplicant/bluetoothd/bluealsa/ota_mgr/ueventmon/input_subsytem_monitor；`bt_init.sh stop`；sync。restart 函数有定义但 case 未暴露（只支持 start|stop）。
- **运行证据**：L2-04 时序 4.94 s run_uevent_monitor → 4.96 run_input_event_monitor → 4.97 runBluez → 5.00 runBlueAlsa → 5.02 runBtMgr → 5.04 runOtaMgr；随后 ota_mgr 5.08、bluealsa 5.10、hciattach 7.07、bluetoothd 7.30、bt-manager 7.54（蓝牙栈延迟归 L2-04）。【确证】（E-f6672f6800a4、E-f0a5e94bb53d）
- 关联：这些受管入口的详细状态机见 L2-04 与 L2-03；本桶只确认 S50launcher 是它们的启动源，且不在 guardian 下的守护不会自动恢复。【确证】脚本+grep（E-f0a5e94bb53d）

#### #15 S80dnsmasq（427 B）
- **做什么**：`[ -f /etc/dnsmasq.conf ] || exit 0`（3）；start：`start-stop-daemon -S -x /usr/sbin/dnsmasq`（8）；stop：`-K -q -x /usr/sbin/dnsmasq`；restart/reload 同。
- **运行证据**：L2-04 ps PID 1172 `/usr/sbin/dnsmasq`（5.13 s，PPID 1）；R2 PID 1158；/etc/dnsmasq.conf 在盘（101 B），07_misc 摘录含 `user=root`、listen-address 与 dhcp-range。【确证】（E-394a18162f72、E-b596d2db6ca8、E-d6fce8977f12）

### 5.4 S99 收尾与板级（rcS 16–20）

#### #16 S99-auto-reboot（546 B，`#!/bin/bash`）
- **做什么**：start：若 `/userdata/rockchip-test/power_lost_test.sh` 存在 → echo + `source /userdata/rockchip-test/power_lost_test.sh &`（5–7）；若 `/userdata/rockchip-test/auto_reboot.sh` 存在 → `source ... "$(cat reboot_total_cnt)" &`（9–11）；stop 只 echo。**风险提示：该脚本用 `source <path> &` 在后台子 shell 中执行 /userdata 下的测试脚本（不 fork 新程序入口，权限/环境继承当前 shell）；脚本位于可写 /userdata。**
- **运行证据**：R2：`/userdata/rockchip-test/` 下只有 `power_lost_test.sh`（748 B，0755），无 auto_reboot.sh；/bin/bash 存在（828,360 B）→ 第一条分支已具备触发文件；实际它做了什么、是否改了重启计数/看门狗等均【未知】。【确证】文件与 bash 存在（E-b596d2db6ca8）；【未知】副作用

#### #17 S99_run_test_scripts（478 B）
- **做什么**：`[ -f /userdisk/skip_re/skip_login.sh ] || exit 0`（3）；存在则后台执行 `/userdisk/skip_re/skip_login.sh &`（7）；stop：`killall skip_login.sh`。
- **运行证据**：R2：`/userdisk/skip_re/skip_login.sh` 存在（433 B，0755）→ 条件满足；但复探的 ps 过滤未见 skip_login 进程（可能短命/已退出）。【确证】文件存在（E-b596d2db6ca8）；【未知】其行为与是否常驻。

#### #18 S99collect_panic（905 B）
- **做什么**：start：读 `/sys/fs/pstore/console-ramoops-0`，grep `Call trace` 与 `panic`（7–8）；任一非空 → `mkdir -p /userdata/syslog/kernel_panic_<ts>` 并 `cp /sys/fs/pstore/*` 到该目录（10–15）；`if [ -f /userdisk/corefile ]` 对目录恒假（16）→ rm -rf 分支实际是死代码；`mkdir -p /userdisk/corefile; cp /tmp/mountall* /userdisk/corefile`（19–20）。stop 只打印。
- **运行证据**：R2 `/userdisk/corefile/` 存在，内有 `mountall.log`（500 B，与 /tmp/mountall.log 同尺寸同内容）以及更早日期的 Capframe_*.log → 证明 mkdir + cp 已执行且目录跨重启累积；pstore panic 分支因无 panic 未触发。【确证】（E-b596d2db6ca8）；【未知】panic 分支

#### #19 S99crond（579 B）
- **做什么**：start：`mkdir -p /var/spool/cron/crontabs`（6）；向 /tmp/crontab_file 追加两行：`*/2 * * * * /usr/bin/check_user_space.sh > /dev/null 2>&1`（7）、`*/1 * * * * /sbin/hwclock -w > /dev/null 2>&1`（8）；`crontab /tmp/crontab_file`（9）；`crond &`（10）。stop：killall -9 crond，删 /tmp/crontab_file 与 /var/spool/cron/crontabs。
- **运行证据**：L2-04 ps crond PID 1285（5.31 s，PPID 1）；R2 PID 1273；R2 `crontab -l` 恰好两行、`/var/spool/cron/crontabs/root` 0600/106 B；`/usr/bin/check_user_space.sh` 在盘（1275 B，0755）。【确证】（E-394a18162f72、E-b596d2db6ca8）
- **静态风险**：start 用 `>>` 追加；同一开机内重复 start 会在 /tmp/crontab_file 里垒出重复行（首次开机 /tmp 为空，无影响）。【推断】

#### #20 S99input-event-daemon（5585 B）
- **做什么**：`[ -f /usr/bin/input-event-daemon ] || exit 0`；`pcba=$(get_pcba_version)`（5）；按板型选 /etc/input-event-daemon_<board>.conf 复制到 `/data/cfg/input-event-daemon.conf`（多分支；**RK3562_Orange_V0 → input-event-daemon_Orange.conf**，21–22；Y02 系列另读 SARADC hw_id 选 dvt2）；gsensor 事件设备软链到 `/dev/input/by-path/platform-gsensor_wakeup-event`；`mount --bind /data/cfg/input-event-daemon.conf /etc/input-event-daemon.conf`；`/usr/bin/input-event-handle init`（88）；Orange 在充电亮屏名单内 → `/usr/bin/runGsorChger`（91–93），否则 touch /tmp/.screen_state；`input-event-daemon -v`（98）。stop：umount /etc/input-event-daemon.conf；killall input-event-daemon。
- **运行证据**：get_pcba_version=RK3562_Orange_V0（L2-04 10_probe + R2）；L2-04 ps input-event-daemon -v PID 1403（5.55 s，PPID 1）；R2 PID 1391；R2 /proc/mounts：`/dev/mmcblk0p11 /etc/input-event-daemon.conf ext4 rw,relatime 0 0`（bind 已生效）；/data/cfg/input-event-daemon.conf 与 /etc/input-event-daemon.conf 均 764 B，模板 /etc/input-event-daemon_Orange.conf 761 B（差 3 B 原因未知）。【确证】（E-6e62260d3749、E-394a18162f72、E-b596d2db6ca8）；【未知】3 B 差异


## 6. 时序还原

### 6.1 快照 dmesg 链（SNAP-2026-12-15，fw_dump/meta/dmesg.txt，保留原行号）

| 行 | 时间 (s) | 打点 | 来源/意义 |
|---:|---:|---|---|
| 494 | 0.784806 | Run /sbin/init as init process | kernel → BusyBox init |
| 501 | 0.900601 | S01 run================= | S01DisableDebugUart 已执行（rcS 第 1 个） |
| 504–505 | 0.919508 / 0.919982 | S10udev / S10udev end | S01systeminit:620–623（不是独立脚本） |
| 539 | 0.962182 | S01systeminit start miniapp | S01systeminit:657，即将起 runDictPen |
| 568 | 1.043290 | before miniapp | runDictPen 内 `echo "before miniapp" > /dev/kmsg`（E-f0a5e94bb53d L46） |
| 698 | 1.999528 | S01systeminit start miniapp over | 等到 Finish 标志后（S01systeminit:580） |
| 700 | 2.412209 | S01systeminit start early app over | application_init_with_fb 之后、capture_frame_start 之前（S01systeminit:658–660） |
| 770 | 3.372141 | system_boot_phase2.status | S21mountall.sh:529 的 ubus send 进内核日志 |
| 800 / 918 | 4.465624 / 4.895653 | start/end load modules | S40load_modules → load_module.sh 窗口（约 0.43 s） |

【确证】（E-cd4ebb14ab72；原文另见 L1-01 E-e9f33f0d473b）

### 6.2 L2-04 运行态 ps starttime 落点（另一开机周期；tick/100 s，E-f6672f6800a4）

| 脚本 | 进程落点（时间/PID/PPID） | 说明 |
|---|---|---|
| S01DisableDebugUart | （无 ps；有 dmesg 0.90 s 打点） | 首个 S 打点 |
| S01systeminit | 0.65 s ubusd 136→146；0.68 s runDictPen 156→159；0.76 s miniapp 214；2.02 s runSysconfigMgr 321→324→sysconfig-manager 350、runSoundPlayer 322→325→SoundPlayer 342；2.14 s runCapFrame 371→375；2.21 s rkaiq_3A_server 411；2.22 s dbus-daemon 414；2.23 s runWpas 417→422→wpa_supplicant 545、runWifiMgr 418→425→wifi-manager 609；2.39 s CaptureFrame 483 | 与 S01systeminit 行序一致 |
| S22-app-launcher | 4.40 s guardian_run 757→runSoundRecord 759→SoundRecord 798（4.45 s） | 第 7 个 |
| S22syslogd | 4.40 s syslogd 766 | 第 8 个 |
| S23klogd | 4.41 s klogd 771 | 第 9 个 |
| S40load_modules | ps 无进程（同步跑完）；快照 dmesg 窗口 4.4656–4.8956 | 第 11 个，阻塞约 0.43 s |
| S41dhcpcd | 4.88 s dhcpcd manager 1025 + proxies 1026–1028 | 第 12 个 |
| S49ntp | 4.93 s watch_ntpd.sh 1046 | 第 13 个 |
| S50launcher | 4.94 s run_uevent_monitor 1049→1064；4.96 s run_input_event_monitor 1061→1087；4.97 s runBluez 1076；5.00 s runBlueAlsa 1090→1165；5.02 s runBtMgr 1105；5.04 s runOtaMgr 1126→1158 ota_mgr（5.08 s） | 第 14 个；蓝牙链最终 7.07/7.30/7.54 s |
| S80dnsmasq | 5.13 s dnsmasq 1172 | 第 15 个 |
| S99crond | 5.31 s crond 1285 | 第 19 个 |
| S99input-event-daemon | 5.55 s input-event-daemon 1403 | 第 20 个 |
| inittab respawn | login 1588，ELAPSED 0:08（init 24:37） | 被重新拉起过 |

【确证】（E-f6672f6800a4、E-394a18162f72）

### 6.3 一致性小结

- 快照 dmesg 的打点顺序（S01 run → S10udev → miniapp → … → phase2 → load modules）与 rcS 文件序完全一致；L2-04 的 ps 落点按脚本分组也单调递增，未见越序。【确证】（E-cd4ebb14ab72、E-f6672f6800a4）
- 跨记录的时间绝对值不可比：快照 dmesg、L2-04 ps、R2 复探是三次不同开机的样本；只比较**相对顺序**，不把一处秒数搬到另一处。

## 7. 脚本级依赖

```
kernel
 └─ /sbin/init (busybox) ── /etc/inittab
     ├─ sysinit: mount proc; mkdir pts/shm; mount -a (/etc/fstab: tmp,run,sys,debug,pstore,userdata)
     ├─ sysinit: hostname -F /etc/hostname
     ├─ sysinit: rcS
     │    ├─ source /etc/profile (+ /etc/profile.d/bootenv.sh → SLOT/SN; ALSA 环境)
     │    ├─ #1 S01DisableDebugUart ─ single_drm, hwclock -t, devmem
     │    ├─ #2 S01systeminit ─ insmod x3; mdev; 内嵌 mountall(/etc/fstab); guardian_run ubusd;
     │    │       S40network; runDictPen → 等 Finish 标志 → sysconfig-manager/SoundPlayer;
     │    │       runCapFrame + load_3A_server.sh; runDbus; runWpas; runWifiMgr
     │    ├─ #3 S10async_commit.sh (source) ─ modetest (rockchip planes)
     │    ├─ #4 S20blocklink ─ /dev/block/by-name/* (12 软链)
     │    ├─ #5 S20urandom ─ /var/lib/random-seed (缺)
     │    ├─ #6 S21mountall.sh (source) ─ fstab_userdisk → by-name/userdisk → /userdisk
     │    │       └─ ubus send (依赖 #2 ubusd); /tmp/SecondaryStartupFlag; kmsg phase2
     │    ├─ #7 S22-app-launcher ─ guardian_run runSoundRecord
     │    ├─ #8 S22syslogd ─ syslogd → /userdata/syslog/messages
     │    ├─ #9 S23klogd ─ klogd
     │    ├─ #10 S23sysctl ─ 5 个 sysctl 源 (实测全缺)
     │    ├─ #11 S40load_modules ─ /usr/bin/load_module.sh
     │    ├─ #12 S41dhcpcd ─ /etc/dhcpcd.conf → dhcpcd (uid 1001)
     │    ├─ #13 S49ntp ─ /usr/bin/watch_ntpd.sh → ntpd -gq (480 s 轮询)
     │    ├─ #14 S50launcher ─ guardian_run x6 → ueventmon/input_subsytem_monitor/bluealsa/bt-manager/ota_mgr/hciattach+bluetoothd; en_swap.sh
     │    ├─ #15 S80dnsmasq ─ /etc/dnsmasq.conf → dnsmasq
     │    ├─ #16 S99-auto-reboot ─ source /userdata/rockchip-test/power_lost_test.sh &
     │    ├─ #17 S99_run_test_scripts ─ /userdisk/skip_re/skip_login.sh &
     │    ├─ #18 S99collect_panic ─ pstore(条件) → /userdata/syslog/kernel_panic_*; /userdisk/corefile ← /tmp/mountall*
     │    ├─ #19 S99crond ─ crontab 2 行 → crond
     │    └─ #20 S99input-event-daemon ─ /etc/input-event-daemon_Orange.conf → /data/cfg (bind) → input-event-daemon; runGsorChger
     ├─ respawn: -/bin/login (→ /dev/console)
     └─ shutdown: rcK (逆序 stop) → swapoff -a → umount -a -r
```

**硬依赖清单**：

| 依赖 | 使用方 | 说明 / 证据 |
|---|---|---|
| /etc/profile、profile.d/bootenv.sh | rcS | SLOT 来自 cmdline `slot_suffix=_a`；SN 取 `serialno=`（本快照无）【确证】E-c51d9c4796c9、E-d5ee821d4e46 |
| /dev/block/by-name | S21mountall.sh（及 S20blocklink 之后的所有 by-name 使用者） | S20blocklink #4 先于 S21mountall.sh #6；`MISC_DEV` 在 S21 第 6 行【确证】E-c51d9c4796c9、E-d935819986b2 |
| /etc/fstab_userdisk | S21mountall.sh | 仅 `/dev/block/by-name/userdisk → /userdisk ext4 pass=2`（122 B）【确证】E-d935819986b2、L0-02 摘录 |
| /etc/fstab | inittab mount -a；S01systeminit 内嵌 mountall | p11 → /userdata；proc/devpts/shm/tmp/run/sys/debug/pstore【确证】E-c51d9c4796c9 |
| ubusd（S01systeminit #2） | S21mountall.sh `ubus send`（#6） | 顺序保证 ubusd 先起；实测 ubusd 0.65 s，phase2 dmesg 3.37 s【确证】E-f6672f6800a4、E-cd4ebb14ab72 |
| /data → userdata | S01systeminit mkdir /data/cfg,/data/applog；S99input-event-daemon 写 /data/cfg；run* 写 /data/applog | 实测 /data→userdata→/userdata (p11 rw)【确证】E-b596d2db6ca8 |
| /etc/dnsmasq.conf、/etc/dhcpcd.conf | S80dnsmasq、S41dhcpcd | 均在盘（101 B / 1267 B）【确证】E-2ede4d27d098、E-d6fce8977f12 |
| /usr/bin/load_module.sh | S40load_modules | 见 L1-02【确证】E-64d338ed4d4b |
| /usr/bin/watch_ntpd.sh + DNS/网络 | S49ntp | ping 0.pool.ntp.org 或 wlan0 无 IP → ntpd -gq【确证】E-f0a5e94bb53d |
| /usr/bin/guardian_run、/usr/bin/run* | S01systeminit、S22-app-launcher、S50launcher | guardian 14 实例见 L2-04；本桶只证启动源【确证】E-f0a5e94bb53d、E-394a18162f72 |
| /etc/input-event-daemon_Orange.conf | S99input-event-daemon | 板型 RK3562_Orange_V0；复制到 /data/cfg 后 bind 到 /etc【确证】E-b596d2db6ca8 |
| /userdata/rockchip-test/power_lost_test.sh、/userdisk/skip_re/skip_login.sh | S99-auto-reboot、S99_run_test_scripts | 两文件在 R2 实测存在【确证】E-b596d2db6ca8 |
| /usr/bin/check_user_space.sh、/sbin/hwclock | S99crond 写入的 crontab | 实测两行；check_user_space.sh 在盘【确证】E-b596d2db6ca8、E-2ede4d27d098 |

## 8. 权限与身份

| 对象 | 事实 | 证据 |
|---|---|---|
| PID 1 | Uid=Gid=0，CapEff=000001ffffffffff，exe=/usr/bin/busybox | 【确证】E-b596d2db6ca8、E-394a18162f72 |
| /bin/busybox、/usr/bin/busybox | mode `-rwsr-xr-x`（setuid root），833,992 B | 【确证】E-b596d2db6ca8 |
| /etc/init.d 权限 | 20 个 S 脚本 + rcS + rcK = 0755；ninfod.sh 与 .usb_config = 0644 | 【确证】E-2ede4d27d098 |
| 调度身份 | rcS 由 init（root）执行；S 脚本全部以 root 运行，无降权包装（仅个别 run* 内 export 环境变量） | 【推断】基于 init 身份与脚本原文；子进程实测见下 |
| syslogd/klogd/crond/dnsmasq/input-event-daemon/watch_ntpd.sh | ps 显示 uid=root，PPID=1 | 【确证】E-394a18162f72、E-b596d2db6ca8 |
| dhcpcd | manager 与 network/control 代理 uid=1001（dhcpcd 账号），privileged proxy uid=root；CapEff=0（L2-04 采集） | 【确证】E-394a18162f72、E-d6fce8977f12 |
| dbus-daemon（S01systeminit→runDbus） | uid/gid=1000（dbus 账号） | 【确证】E-394a18162f72、E-d6fce8977f12 |
| crontab | /var/spool/cron/crontabs/root 0600 root；/var/spool/cron/crontabs 0755 | 【确证】E-b596d2db6ca8 |
| /etc/input-event-daemon.conf | bind 自 /dev/mmcblk0p11（可写 userdata 上的 /data/cfg）→ 配置面在可写分区 | 【确证】E-b596d2db6ca8 |
| /userdisk/corefile | root:root 0755，位于可写 userdisk；S99collect_panic 会在其上落盘 | 【确证】E-b596d2db6ca8 |
| 根文件系统 | erofs 只读（L1-01）；可写面是 /userdata（p11，/data→userdata）与 tmpfs（/tmp、/run）；/var 与 /var/lib 在只读根上（/var/log→../tmp 见 L2-04 07_misc）→ S20urandom 的 seed 无法持久化 | 【确证】E-b596d2db6ca8、E-d6fce8977f12；根只读见 L1-01 E-78ec8d85c285 |

## 9. socket 与容器

- **容器**：本桶 24 项 init.d 脚本、inittab、rcS/rcK 中没有任何容器运行时（docker/containerd/runc 等）启动点，未发现相关镜像/配置证据。仅能说“本桶材料未观测”，不断言全系统不存在。【确证】本桶证据范围内无；【未知】系统其它路径
- **socket 依赖**：
  - syslogd 的 /dev/log（mode 0666，L2-04 10_probe 实测）→ 各脚本/进程的 `logger` 收集面（S23sysctl 的 run_logger、S23klogd）。【确证】E-6e62260d3749
  - ubus：`/var/run/ubus/ubus.sock`（0666）由 S01systeminit→guardian_run ubusd 提供；S21mountall.sh 的 `ubus send` 依赖它。【确证】E-6e62260d3749、E-f0a5e94bb53d
  - dbus：`/var/run/dbus/system_bus_socket`（0777）由 S01systeminit 后段 `/usr/bin/runDbus start` 起 dbus-daemon（uid 1000）。【确证】E-6e62260d3749、E-f6672f6800a4
  - wpa_supplicant 的 wlan0 控制 socket 0770、miniapp-dbg 0755 属业务面，见 L2-04。【确证】E-6e62260d3749
- **设备依赖**：S20blocklink 的 /dev/block/by-name；S99input-event-daemon 依赖 /dev/input/* 与 /dev/mmcblk0p11 bind；S01systeminit 早期 insmod 后 mdev -s 生成 /dev 节点（热插拔写 /proc/sys/kernel/hotplug）。【确证】E-b596d2db6ca8、E-c51d9c4796c9

## 10. 状态机与失败分支

| 机制 | 正常路径 | 失败/边界处理 | 观测 |
|---|---|---|---|
| BusyBox init | sysinit 按 inittab 顺序一次性跑完（含 rcS）→ respawn `-/bin/login`；shutdown 依次 rcK、swapoff、umount -r | respawn 项退出即重拉；sysinit 项失败不重试 | login 被重拉（ELAPSED 0:08/PPID 1）【确证】；shutdown 未观测【未知】 |
| rcS | 文件名序逐个 start；`.sh` source，其余 fork | 无返回码检查，失败继续；悬空链接跳过 | 打点与 ps 顺序一致【确证】 |
| rcK | 逆序逐个 stop | 同 rcS 无返回码检查 | 未观测【未知】 |
| S01systeminit:wait_miniapp_finish | 轮询 /tmp/MiniappCreateFinishFlag 直到内容 Finish | 初值 9,000,000、每轮 usleep 200 ms 后减 100000 → 最多 90 轮（约 18 s 墙钟）；超时仅打印 timeout 并继续 | 实测 miniapp 0.76 s、flag 6 B；未走到超时【确证】 |
| S01systeminit 内嵌 mountall | /userdata 未挂载或 need_fsck → 读 /etc/fstab 挂载 | AUTO_MKFS 恒开（挂失败会尝试 format_part）；SKIP_FSCK 由 /.skip_fsck 控制 | 未观测格式化分支；静态风险【确证】原文 |
| S01systeminit 的 guardian_run 链 | 每个被管入口由 guardian_run 循环拉起 | 无退避/无上限，1 s 重载（L2-04 反汇编）；非 guardian 守护不自动恢复 | L2-04【确证】 |
| S22syslogd / S23klogd | start-stop-daemon -b -m 起后台并写 pidfile | stop 指定 pidfile；restart=stop+sleep1+start；reload=restart | 进程在跑【确证】；stop 未测【未知】 |
| S41dhcpcd | dhcpcd -f /etc/dhcpcd.conf daemonize，pidfile | stop `-o`（未跑不报错）；reload 发 `dhcpcd -s reload` | 进程在跑【确证】；reload 未测【未知】 |
| S80dnsmasq | /usr/sbin/dnsmasq 直接起（无 pidfile） | 无配置则 exit 0；stop 按 -x 杀；restart=stop+start | 进程在跑【确证】 |
| S49ntp + watch_ntpd.sh | 常驻 watch；每 480 s 检查；必要时 `ntpd -gq` 一次性校时 | 条件 = ping 成功 **或** wlan0 无 inet；ntpd 不是常驻 | watch 在跑【确证】；syslog 有 ntpd 历史行【确证】 |
| S99-auto-reboot | 条件满足即后台 source 测试脚本（bash） | 无 else；测试脚本在可写 /userdata，属潜在改动面 | 文件存在【确证】；副作用【未知】 |
| S99_run_test_scripts | skip_login.sh 存在则后台跑 | 无 else | 文件存在【确证】；行为【未知】 |
| S99collect_panic | 无 panic 时也 mkdir corefile 并 cp /tmp/mountall* | `[ -f /userdisk/corefile ]` 对目录为假 → 清理分支死代码；panic 判定依赖 pstore | corefile/mountall.log 已见【确证】；panic 分支未触发【未知】 |
| S99crond | 写 crontab 2 行并起 crond | stop killall -9 + 删 crontabs；start 用 >> 追加，同开机重复 start 会重复行 | crond + crontab -l 一致【确证】 |
| S99input-event-daemon | 板型匹配 conf → bind → handle init → daemon -v | 未知板型落 `input-event-daemon_V0.conf`；stop umount+killall | Orange 分支生效【确证】 |
| S20blocklink | by-name 不存在时建 12 条软链 | 目录已存在则跳过（幂等） | live 软链一致【确证】 |
| S20urandom | 读/写 /var/lib/random-seed | 只读根 → touch 失败打印 SKIP | seed 缺失【确证】 |
| S21mountall.sh | fsck → 修 journal → mount /userdisk → ubus phase2 → flag | /userdisk/Favorite/do_not_worry.txt 存在 → 删除并 `reboot recovery` | mountall.log + flag + dmesg 实证【确证】；恢复分支未触发【未知】 |

## 11. 单一事实源对账与提案

- **numbers.json 对账**：`inventory_etc_initd_files=24` 与实测 24 项一致（20 S + 4 其他）。本卡提到的 L2-04 guardian 实例 14 与 `l2_04_guardian_run_instances=14` 一致。未发现与本卡数字冲突的既有键。【确证】（E-2ede4d27d098）
- **glossary.md**：本卡沿用既有写法（snapshot id、snapshot、guardian_run、软分区（GPT 分区）、driver_async_probe 等），未引入需要改写的术语。
- **conflicts.md**：本卡未发现需登记的既有冲突；观察项（S98usbdevice 路径缺口、3 B 配置差）已列入 unknowns，不构成数值冲突。

Proposal: numbers `l2_01_initd_s_scripts=20` — source evidence/L2-01/01_initd_inventory.txt；method `ls -1 /etc/init.d/S??* | wc -l`（复探一致）。
Proposal: numbers `l2_01_initd_other_entries=4` — source evidence/L2-01/01_initd_inventory.txt；method 目录 24 项减去 20 个 S 脚本（.usb_config、ninfod.sh、rcK、rcS）。
Proposal: numbers `l2_01_inittab_active_entries=10` — source evidence/L2-01/02_inittab_rcS_rcK_profile.txt；method 去掉 # 注释与空行后计数（6 sysinit + 1 respawn + 3 shutdown）。
Proposal: numbers `l2_01_rcs_sourced_sh_scripts=2` — source evidence/L2-01/01_initd_inventory.txt；method S??* 中以 .sh 结尾的条目计数（S10async_commit.sh、S21mountall.sh）。

（以上为卡内提案，未改动 numbers.json。）

## 12. 未解与覆盖说明

本桶 unknowns（同时见 front-matter）：
1. rcK/stop 路径未实跑：24 项的 stop 分支、关机顺序只有静态证据。【未知】
2. S10async_commit.sh 的 modetest 存在（工具面确证），但 ASYNC_COMMIT 是否实际设置成功未观测。【未知】
3. S99-auto-reboot 的 power_lost_test.sh 分支仅确证“文件存在 + bash 存在”；其后台 source 的副作用未观测。【未知】
4. S99_run_test_scripts 的 skip_login.sh 存在，但复探 ps 未见其进程，是否常驻/作用未知。【未知】
5. S99collect_panic 的 pstore panic 分支没有 panic 条件，未触发；已确证的是无 panic 时的 mkdir+cp 路径。【未知】
6. .usb_config 的消费者 /usr/bin/S98usbdevice 不在 /etc/init.d；/usr/bin/usbconfig 却引用不存在的 /etc/init.d/S98usbdevice；开机谁触发 USB gadget 配置未知。【未知】
7. ninfod.sh 是 0644 且不匹配 S??*，不会被 rcS 执行；其它调用点未知。【未知】
8. input-event-daemon 配置复制后 764 B vs 模板 761 B 的 3 B 差异原因未知（可能由 input-event-handle init 或其他写入造成，未验证）。【未知】
9. S20urandom 的 /var/lib/random-seed 缺失，未采集脚本 stdout/stderr，失败原因（只读根）为推断。【推断】
10. S49ntp 的 480 s 轮询、断网/恢复、ntpd 实际退出时序未实验；ps 无常驻 ntpd 与 -gq 一致，syslog 仅见历史行。【确证】观察；【未知】恢复路径
11. R2 复探与 L2-04 主采集、快照 dmesg 属三次不同开机样本（同一固件 24 项哈希全等）；跨样本只比相对顺序，不复用绝对秒数。

## 13. 交叉引用

- L1-01 引导链：kernel → /sbin/init 的上游与 cmdline、inittab/rcS 首脚本静态复核（[L1-01](L1-01-引导链.md)，evidence/L1-01 E-e9f33f0d473b、E-0f3b5c4ff473、E-78ec8d85c285）。
- L1-02 cmdline 与内核模块：S40load_modules/load_module.sh、S01systeminit 早期 insmod、S40network（[L1-02](L1-02-cmdline与内核模块.md)，E-64d338ed4d4b、E-f7d392bda643、E-cc2e1a92ea1c）。
- L2-04 常驻进程逐个：guardian_run 模型、14 个受管入口的状态机与 socket/权限（[L2-04](L2-04-常驻进程.md)，E-7750b0a762ef、E-f0a5e94bb53d、E-f6672f6800a4）。
- L0-02 存储：by-name 分区映射与 fstab_userdisk 摘录（evidence/L0-02）。
- L2-03 run* 服务、L2-05 启动时序与自启：与本卡以 S01systeminit/S50launcher 的启动源为接口（W2 并行桶，交付后互链）。
