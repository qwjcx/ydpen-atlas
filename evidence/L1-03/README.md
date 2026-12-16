# L1-03 A/B与recovery · 证据包（Tier 1）

> 快照：SNAP-2026-12-15。本目录是部件卡 `docs/L1-03-A-B与recovery.md` 的唯一证据来源；
> 证据 ID 规范：`E-<sha256[:12]>`，映射见 [manifest.json](manifest.json)。

## 1. 输入（只读）

- `<fw_dump>/`：静态快照目录，含 `uboot_a/b.img`、`boot_a/b.img`、`system_a/b.img`、`recovery.img`、`misc.img`、`trust_a/b.img`、`userdata.img`、`rootfs.tar`、`SHA256SUMS`、`meta/*`、`by_name.txt`、`proc_partitions.txt`。
- `<rootfs_x>/`：`system_a.img`（erofs）的解包树（由采集阶段在服务器上解包得到；本包只读其中 `usr/bin`、`usr/lib`、`etc`、`Version` 等少量文件，不复制任何二进制进公开仓库）。
- 活体只读窗口：设备 SSH，只运行 `cat/ps/dd(读)/od/sha256sum/update_engine --misc=display`；不写设备、不重启、不切槽。

## 2. 重放

```
# 需要: Python 3.10+ 与 capstone（AArch64 反汇编）；fw_dump 与 rootfs_x 为只读输入
python evidence/L1-03/scripts/collect_l1_03.py --fw <fw_dump> --rootfs <rootfs_x>
# rootfs_x 在远端解包树时（ssh 命令由环境提供，不写入仓库）:
python evidence/L1-03/scripts/collect_l1_03.py --fw <fw_dump> \
    --ssh-cmd "<ssh>" --rootfs-prefix <rootfs_x>

# 活体只读采集（recorded；设备状态随运行变化，重放得到新的现场值）
python evidence/L1-03/scripts/run_live_capture.py --ssh "<ssh-to-pen>"

# 生成 manifest（E-id = sha256[:12]）
python evidence/L1-03/scripts/make_manifest.py
```

- `collect_l1_03.py` 每次重算 12 个镜像的全量 sha256（约 5.5 GB 读）；输出确定性文本（无时间戳）。
- `probe_cpio_ownership.py` 重算 ramdisk cpio 的 uid/gid 分布（输出 09）：`python evidence/L1-03/scripts/probe_cpio_ownership.py --fw <fw_dump>`。
- `01`–`06`、`08` 为 replay（输入固定即可复算）；`07_live_runtime.txt` 与 `scripts/collect_live_ab.sh` 为 recorded。
- 反汇编口径：uboot_a 载荷装载基址 0x200000（FIT `load=0x200000`），`地址 = 0x200000 + payload 偏移`，`uboot_a.img 文件偏移 = 地址 − 0x200000 + 4096`；update_engine 为 PIE ELF，文中地址为 ELF 虚拟地址（= 文件偏移，因 .text/.rodata 段 addr==off）。
- DT_NEEDED 列表来自服务器端 `readelf -d` 只读结果（已摘录进 05，可在同一 rootfs_x 上复现）。

## 3. 文件清单

| 文件 | 内容 | 类型 |
|---|---|---|
| 01_image_hashes.txt | 12 镜像 sha256 全量重算 + SHA256SUMS 核对；A/B 对比较；uboot 差异簇；boot/recovery kernel·dtb 哈希与 banner；resource FDT | replay |
| 02_recovery_ramdisk.txt | recovery FIT 全解析 + 各 payload hash 校验；ramdisk gzip→cpio（条目/类型/uid-gid）；关键文件 sha256；/init、inittab、fstab、S50_recovery、S40network、switchPartition.sh、force_go_back_system_a、bootenv.sh、runDictPen 原文；RSCE resource；与 rootfs 同位文件对照 | replay |
| 03_misc_ab_layout.txt | misc.img 非零区段；0x800 AvbABData(32B) 字段与 CRC32(BE) 校验；0x4000 块（0x440B）与 0x100000 块（0x200B）字段/CRC；全零区核对 | replay |
| 04_uboot_ab_state_machine.txt | uboot_a bootcmd 原文；A/B/recovery 字符串与文件偏移；boot_mode 判定、set_recovery_env、boot_ab_decrease_tries、reset_ab_data、boot_fit 反汇编摘录 | replay |
| 05_update_engine_ota.txt | update_engine 选项表/分区掩码/字符串 xrefs；AB 读/显示、update info 写、recovery 命令写、模式判定反汇编；ota_mgr/ota_download 关键字符串；DT_NEEDED；libydhal_ota 导出 | replay |
| 06_rootfs_scripts_ota.txt | rootfs /Version；runOtaMgr、runDictPen、switchPartition.sh、recovery_other_system、bootenv.sh 原文；ota_download/ota_mgr 调用串；S50launcher ota 行；与 recovery ramdisk 哈希对照 | replay |
| 07_live_runtime.txt | 活体只读现场：uptime、cmdline、mounts、by-name、ps、misc 0x800/0x4330/0x100000/0x1001f0 字节、update_engine --misc=display 输出、binary sha256、dmesg grep | recorded |
| 08_dmesg_snapshot.txt | 快照 cmdline/dmesg/mounts 相关行；version；by_name；proc_partitions；dmesg 关键字计数 | replay |
| 09_cpio_ownership.txt | recovery ramdisk newc cpio 的 uid/gid 真实分布：2,374/2,376 为 0/0；非 0 仅 run/dbus=1000/1000、var/www=33/33 两个目录 | replay |

## 4. 脱敏与边界

- 本目录不含完整 SN、密钥、私钥、证书；不含本机绝对路径；不含设备 IP（一律用 `<pen>`/`<ssh>` 占位）。
- 镜像与二进制原件不入库，只保留哈希、偏移、反汇编与摘录。
- 未做：重启、切槽、故障注入、recovery 启动实验。所有“运行态”仅来自快照元数据与一次只读窗口。
