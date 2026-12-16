# L1-01 引导链 · 证据包

快照：SNAP-2026-12-15（`fw_dump` 静态快照 + `evidence/L2-04` 运行态采集交叉引用）。
本目录只含静态快照的只读分析产物，不含固件镜像原件、不含设备密钥、不含本机绝对路径。

## 文件
- `01_image_hashes.txt`：镜像尺寸/sha256 重算（小镜像）与 SHA256SUMS 核对；同槽 a/b 比较。
- `02_fit_boot.txt`：boot/recovery/uboot 的 FIT(FDT) 结构解析、内嵌 kernel banner、DTB model、ramdisk 魔数。
- `03_trust_misc.txt`：trust_a/b 与 misc 的非零区、字符串与十六进制。
- `04_uboot_slots.txt`：uboot_a 的 bootcmd、A/B/AVB 相关字符串、a/b 差异与 FIT data-size 对比。
- `05_cmdline_dmesg.txt`：meta/cmdline.txt 拆解 + dmesg 启动段与里程碑行（已屏蔽 MAC/IP/主机名编号）。
- `06_partitions_mounts.txt`：by-name 符号链接、/proc/partitions、/proc/mounts、/etc/init.d 目录列表。
- `07_init_scripts.txt`：rootfs.tar 内 `etc/inittab`、`rcS`、`rcK`、`S01DisableDebugUart` 原文与哈希校验、S 脚本字典序。
- `scripts/collect_boot_chain.py`：生成 01–07 的脚本（可重放）。
- `scripts/make_manifest.py`：生成 manifest.json（E 编号 = E-<sha256[:12]>）。

## 重放
```
python evidence/L1-01/scripts/collect_boot_chain.py <snapshot>/fw_dump
python evidence/L1-01/scripts/make_manifest.py
```
工具：Python 3.14（hashlib/tarfile/struct/re），无第三方依赖；只读。

## 边界与限制
- 未连线设备、未重启、未做故障注入；U-Boot/ATF 阶段无串口日志 → 引导链上游按静态切片 + U-Boot 内嵌字符串判读，运行路径标【推断】/【未知】。
- system_a/b、userdata、rootfs.tar 未在本包重算 sha256（体积大），只引用 SHA256SUMS 记录值；小镜像均实测重算并一致。
- 仅引用 evidence/L2-04 的静态脚本摘录/时序作为交叉引用，不复用其 E 编号。
