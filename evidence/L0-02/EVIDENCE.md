# L0-02 存储(eMMC/分区) · 证据说明

- 桶：L0-02（rubric C）｜snapshot：SNAP-2026-12-15｜owner：w1｜status：draft
- 原料：与仓库同级的快照目录 `../fw_dump/`（rootfs.tar、boot_a/b.img、recovery.img、uboot_a/b.img、trust_a/b.img、misc.img、userdata.img、system_a/b.img、meta/、SHA256SUMS、by_name.txt、proc_partitions.txt）＋设备运行态只读探针。

## 1. 采集条件
- 2026-12-16 00:2x–00:4x CST（PC 时钟；设备 RTC/文件时间显示 2026-12-15 22:22），root 只读 SSH（端口 2222）把 `probe_storage.sh` / `probe_storage2.sh` 经 stdin 喂给 `sh -s`，exit 0。
- 只执行读操作：cat/ls/stat sysfs、/proc/partitions、/proc/mounts、df、blkid、dumpe2fs -h、fdisk -l、dumpe2fs 均为只读；**未 dd、未 mount/umount、未 tune2fs 写、未 fsck、未写任何块设备或文件**。
- 运行态与快照一致性：`/proc/cmdline` 的 `androidboot.slot_suffix=_a root=/dev/mmcblk0p9`、`/proc/partitions` 的 12 个分区、`meta/mounts.txt` 的 mmcblk 行与探针输出逐行一致。

## 2. 复现命令（cwd = 仓库根）
```sh
# 静态：校验 SHA256SUMS 全部 24 项（12 镜像/tar + 12 meta）
python evidence/L0-02/verify_sha256.py
python evidence/L0-02/inspect_images.py
python evidence/L0-02/inspect_blanks.py
python evidence/L0-02/inspect_strings.py
python evidence/L0-02/calc_numbers.py
# rootfs 内 fstab / S20blocklink / S21mountall 摘录
tar -xOf ../fw_dump/rootfs.tar ./etc/fstab
tar -xOf ../fw_dump/rootfs.tar ./etc/fstab_userdisk
tar -xOf ../fw_dump/rootfs.tar ./etc/init.d/S20blocklink
# 运行态只读探针（把 <key>/<pen-ip> 替换为授权凭据与设备地址）
Get-Content -Raw evidence/L0-02/probe_storage.sh | ssh -i <key> -p 2222 root@<pen-ip> 'sh -s'
Get-Content -Raw evidence/L0-02/probe_storage2.sh | ssh -i <key> -p 2222 root@<pen-ip> 'sh -s'
```
- 工具版本：Windows tar.exe（bsdtar）、CPython 3.14（PC）。静态哈希复算耗时 206.3 s。

## 3. 脱敏
- 本目录不含设备 SN、完整密钥、本机绝对路径、192.168.x.x。
- `sources/meta_storage_dmesg_excerpt.txt` 是从 fw_dump/meta/dmesg.txt 过滤出的存储行，已剔除含 CPU Serial / WLAN MAC 的无关行；原始 dmesg/cpuinfo 未复制。
- `out1_storage_runtime.txt` 的主机名替换为 `<hostname>`；blkid 的 UUID 替换为 `<redacted>`。
- `probe_storage.sh` 不读取 MMC serial/cid。

## 4. 文件清单与局限
- `out1_storage_runtime.txt`：sysfs/queue/分区/by-name/mounts/df/tools/blkid/dumpe2fs/fdisk。
- `out2_boot_rpmb.txt`：boot0/boot1 sysfs、rpmb 设备节点、mmc 设备属性、各分区 size/start/ro、完整 /proc/mounts、/proc/swaps、fstab 原文。注意 fdisk -l 表头把 61079552 个 512B 扇区显示为 “1152M”（工具显示异常），实际容量以扇区×512 与 /proc/partitions 为准。
- `out3_image_headers.json` / `out4_image_blank_check.txt` / `out5_image_strings.txt`：仅读各镜像头部、零区统计与可打印字符串，不做完整逆向。
- `out6_sha256_verify.txt`：SHA256SUMS 24/24 OK（mismatch=0）。
- `out7_size_calc.txt`：由 GPT/系统文件复算的大小与间隙。
- 局限：未对 p9–p12 运行态分区做整分区 dd 回读哈希，未读 boot0/boot1/rpmb 内容，未读 p12（userdisk）文件清单，未做任何写入/切换 slot 实验；因此 live 分区与镜像是否逐字节一致、B slot 是否可启动均未知。

## 5. 证据 ID 规则
- `E-<sha256[:12]>`，sha256 为对应文件整文件哈希；路径相对仓库根；完整索引见 `evidence/L0-02/manifest.json`。