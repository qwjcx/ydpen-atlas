# L0-09 电源与电池 · 证据说明（Tier 1）

- 桶：L0-09（rubric C）
- snapshot：SNAP-2026-12-15（固件基线：`fw_dump/rootfs.tar` 与 `fw_dump/meta/*`）
- 运行态补采：2026-12-16 00:37–00:55 CST（UTC+8），设备为同一台 RK3562_Orange_V0 样机，root 只读 SSH（端口 2222）执行；所有命令仅 `cat/ls/readlink/od/ps/dmesg/grep` 与 HAL 查询子命令，未向设备写入、未改配置、未触发重启/关机/休眠。
- 脱敏：文档不含完整 SN、密钥、私钥、厂商构建路径、本机绝对路径；设备 IP 以 `<pen-ip>` 表示；服务器路径以 rootfs 相对路径表示。

## 1. 采集条件（重要）

- 【确证】运行态采样时设备处于**接入充电器充电**状态：`ac/online=1`、`usb/online=0`、`battery/status=Charging`；`/sys/class/power_supply/battery/capacity` 在 00:37→00:53 的采样中为 75→89。
- 【确证】该样机装有项目期临时措施 `/userdisk/antishutdown.sh`（本项目脚本，非原厂固件内容），进程 PID 1205/1228 在运行；它每 30 s `touch /tmp/mp3playing`。`system_sleep_wakeup` 的前置检查见 `/tmp/mp3playing` 存在即认为 MP3 播放中而进入守护轮询，因此本机运行态不会真正进入 `mem` 休眠；同时充电中 `battery/status=Charging` 也会令 `USB_ONLINE=online`。故本次运行态观察**不能**代表未加防护、未插电时的休眠行为。
- 【确证】boot 期 `dmesg` 取自固定快照 `fw_dump/meta/dmesg.txt`（开机时未插电：ac_online=0），与运行态互补。
- 【确证】本次只做只读观察：`/sys/kernel/debug/suspend_stats` 的 `success=0 fail=0`，`last_suspend_time` 为 0；未执行写 `/sys/power/state`、写 `wakealarm`、插拔电源、高温/低温等受控实验。

## 2. 复现命令（脱敏）

```sh
# 运行态只读采集（输出即 out_live_power.txt）
ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < evidence/L0-09/probe_live_power.sh > evidence/L0-09/out_live_power.txt

# 设备树电源/温控节点采集（输出即 out_dt_power.txt）
ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < evidence/L0-09/probe_dt_power.sh > evidence/L0-09/out_dt_power.txt
```

- 固件静态副本：`evidence/L0-09/rootfs/*` 取自 `fw_dump/rootfs.tar` 对应成员（相对路径 `usr/bin/...`、`etc/...`），文件名中 `/` 替换为 `__`；可直接用 `tar -xOf fw_dump/rootfs.tar ./usr/bin/system_sleep_wakeup` 复核。
- 二进制元数据/字符串：`analyze_strings.py` 对 `rootfs/` 下 ELF 计算 sha256 并抽取关键字字符串（相对路径运行）。
- 快照 dmesg 摘录：`out_dmesg_boot_rk817.txt` 为 `fw_dump/meta/dmesg.txt` 指定行号摘录（带原行号）；`out_snapshot_meta.txt` 为 `fw_dump/meta/` 相关文件摘录。

## 3. 文件与结论映射

| 文件 | 内容 | 对应结论 |
|---|---|---|
| probe_live_power.sh / out_live_power.txt | 供电 sysfs、样本序列、rk817 节点、温控、RTC、配置、进程/标志、HAL 工具、dmesg 摘录 | 运行态实测 |
| probe_dt_power.sh / out_dt_power.txt | 电池/充电器/PMIC/RTC/充电动画/tsadc 设备树属性 hex、cpuidle/cpufreq | 设备树映射 |
| out_power_supply_0037.txt | 00:37 首次只读采样（capacity=75/current=1065mA）与 power_supply 属性全表 | 充电过程时间序列 |
| out_dmesg_boot_rk817.txt | 快照 boot dmesg：rk817 驱动版本/电池参数/OCV 表/缺失可选属性/温控/RTC/rockchip-suspend | 静态基线 |
| out_snapshot_meta.txt | 快照 meta：cmdline、uname/version、devices、modules 过滤、mounts、init.d 与 DT 顶层 | 基线条件 |
| out_binaries_meta_strings.txt / analyze_strings.py | ELF 元数据、sha256、HAL/守护程序相关字符串 | 上层接口/能力边界 |
| out_libydhal_devices_strings.txt | libydhal_devices.so 中 battery/rtc 相关符号与 sysfs 读写字符串 | 上层 API 对应 |
| out_rootfs_refs.txt | rootfs 内 power/sleep/wake 引用 grep、init 脚本清单、rcK、runGsorChger、len_onoff.sh | 调用链 |
| rootfs/* | 关键脚本与原厂配置副本（system_sleep_wakeup、system_power_off、system_post_wakeup、input-event-handle、safe_powerdown、safepowerdown、hal-battery、hal-rtc、input-event-daemon、input-event-daemon.conf、Orange 配置、S99input-event-daemon、runGsorChger、wakeuptest.sh、print_battery_info.sh） | 静态证据 |

## 4. 局限

- 未做受控充放电、截止电流、温控降频、休眠/唤醒/关机实验；相关行为只做脚本级静态分析与参数级实测。
- live 采样受项目期 `/userdisk/antishutdown.sh` 与充电器接入影响（见 §1），不用于证明原厂休眠时序。
- `/sys/power/wakeup_count` 在本次读取时阻塞（`timeout 2 cat` 返回 124），未取得数值；探针 `probe_live_power.sh` 用 timeout 包裹以免挂起。

_作者：w1（W1 波次）；reviewer：待定。_