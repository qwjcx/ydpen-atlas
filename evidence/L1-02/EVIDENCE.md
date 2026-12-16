# L1-02 cmdline与内核模块 · 证据说明

- 桶：L1-02（rubric F）｜快照：SNAP-2026-12-15｜本证据包由 W1 桶分析员整理。
- 外部原料（相对仓库）：`../fw_dump/meta/{cmdline,modules,devices,uname,version,dmesg,mounts,meminfo,df}.txt`、`../fw_dump/{SHA256SUMS,proc_partitions.txt,by_name.txt}`、`inventory.json`。
- 服务器解包树（rootfs_x）仅用于只读提取脚本正文与 .ko 的 .modinfo；服务器侧路径在文档中一律写 `<rootfs>/…`。

## 采集条件
- 设备态：Linux 5.10.160 #6 SMP aarch64，Rockchip RK3562 ORANGE LP4 V10 Board；本次为**记录态快照**，未做任何写设备、插拔模块或重启实验。
- meta 文件全部通过 `SHA256SUMS` 校验（见 01/02/03/04/15 头部的哈希与 MATCH 标记；`proc_partitions.txt` 不在 SHA256SUMS 清单内）。
- rootfs 解包树来自 `system_a.img`（erofs）；42 个 .ko 的 sha256 在 `inventory.json` 与服务器解包文件逐一对勾一致（见 12 摘要 §1）。

## 文件清单（全部在 evidence/L1-02/）
| 文件 | 内容 |
|---|---|
| 01_cmdline.txt | `/proc/cmdline` 原文、8 个 token、dmesg 第 35 行交叉核对、分区与 by-name 映射、cmdline 消费者 |
| 02_proc_modules.txt | `/proc/modules` 原文（42 行，编号） |
| 03_proc_devices.txt | `/proc/devices` 原文（29 字符主设备 + 4 块设备主号） |
| 04_uname_version.txt | uname -a、/proc/version、dmesg 第 2/3 行（主机名后缀已遮） |
| 05_load_module.sh.txt | `/usr/bin/load_module.sh` 原文（S40load_modules 调用） |
| 06_s40network.txt | `/usr/bin/S40network` 原文（wifi 模块加载分支） |
| 07_s01systeminit_excerpt.txt | `/etc/init.d/S01systeminit` 606–650 行（early insmod 三模块） |
| 08_bootenv_sh.txt | `/etc/profile.d/bootenv.sh`（读取 /proc/cmdline 的 slot_suffix） |
| 09_ko_modinfo.txt | 42 个 .ko 的 size/sha256/name/vermagic/depends/parm/alias 等 .modinfo 全量 |
| 10_modules_table.tsv | /proc/modules × .ko × inventory 的全表（42 行） |
| 11_dmesg_excerpts.txt | dmesg 原文摘录（带原行号；SoC serial 已遮） |
| 12_analysis_summary.txt | 派生统计与时间线锚点（由脚本生成） |
| 13_rootfs_paths.txt | `/lib -> usr/lib`、`/vendor -> system`、`usr/lib/modules` 空目录等 |
| 14_insmod_grep.txt | rootfs 脚本中的 insmod/rmmod/modprobe 引用（根相对路径） |
| 15_mounts_dt_mem_df.txt | meta/mounts.txt、device_tree_ls.txt、meminfo.txt 前 16 行、df.txt 原文 |
| 16_bootimg_scan.txt | boot_a.img 扫描：sha256、Linux version 5.10 偏移、IKCFG_ST 0 命中 |
| scripts/probe_boot.py | boot_a.img 版本串/IKCONFIG 扫描脚本（本地，fw_dump 只读） |
| scripts/ko_modinfo.py | 远端只读解析 .ko .modinfo 的 Python 脚本 |
| scripts/build_local_evidence.py | 本地离线生成 01–04、09–12 的脚本 |
| scripts/collect_remote.sh | 复现用命令清单（占位符化） |
| scripts/redact_check.py | 脱敏扫描脚本 |

## 复现
1. 本地：`python3 evidence/L1-02/scripts/build_local_evidence.py`（需 `../fw_dump` 与 `inventory.json`）。
2. 远端 .modinfo：`Get-Content -Raw scripts/ko_modinfo.py | ssh -i <key> -p <port> <user>@<host> "sudo python3 - <rootfs>/system/lib/modules"`。
3. 设备只读复核（未在本卡重跑）：`ssh -i <key> -p 2222 root@<pen-ip> "cat /proc/cmdline; cat /proc/modules; cat /proc/devices; dmesg"`。

## 脱敏与局限
- 主机名后缀→`<suffix>`；SoC serial→`<soc-serial>`；服务器/本机绝对路径不入库；不含完整 SN、密钥、私密 IP。
- 深度为 II：全部为记录态快照与静态文件；未做模块热插拔/卸载、未读 `/sys/module/*/parameters`、未取内核 config。
