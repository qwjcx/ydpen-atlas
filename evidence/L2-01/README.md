# evidence/L2-01 — init体系与init.d脚本（rubric F）

快照 SNAP-2026-12-15。本证据包只读、可重放（除 06 为 recorded）。

## 组成

| 文件 | 性质 | 内容 |
|---|---|---|
| 01_initd_inventory.txt | replay | /etc/init.d 24 项 inventory（size/mode/sha256）与 rootfs.tar 成员逐个核对（24/24 MATCH） |
| 02_inittab_rcS_rcK_profile.txt | replay | /etc/inittab、rcS、rcK、/etc/profile、/etc/profile.d/*.sh 原文 |
| 03_initd_other12.txt | replay | L2-04/03_initd.txt 未收录的 12 项原文（10 个 S 脚本 + ninfod.sh + .usb_config） |
| 04_crossref_l204.txt | replay | 24 项全文在 02/03 或 L2-04/03_initd.txt 的行范围（E-7750b0a762ef） |
| 05_snapshot_dmesg_init.txt | replay | fw_dump/meta/dmesg.txt 的 init 链标记行（保留原行号）+ meta/initd_ls.txt |
| 06_live_probe.txt | recorded | 仅读 SSH 复探（2026-12-16 02:11:46 CST，up 3:48；另一启动周期） |
| 07_usb_config_consumer.txt | recorded | rootfs_x 只读核对：.usb_config 的消费者 /usr/bin/S98usbdevice 引用与 init.d 缺席；路径前缀改写为 rootfs_x/ |
| scripts/probe_live.sh | replay | 06 的只读采集脚本 |
| scripts/build_evidence.py | replay | 生成 01–05（Python 3.14 标准库 + bsdtar/tar.exe） |
| scripts/make_manifest.py | replay | 按 sha256[:12] 生成 E 编号 manifest |
| scripts/redact_scan.py | replay | 禁用模式扫描 |

## 复现（工作目录：ydpen-atlas/）

    python evidence/L2-01/scripts/build_evidence.py
    ssh -i <key> -p 2222 root@<pen-ip> "sh -s" < evidence/L2-01/scripts/probe_live.sh > /tmp/06_live_probe.txt
    python evidence/L2-01/scripts/make_manifest.py
    python evidence/L2-01/scripts/redact_scan.py docs/L2-01-init体系与init.d脚本.md

## 条件与局限

- rootfs.tar（sha256 与 fw_dump/SHA256SUMS 一致）尾部缺标准 tar EOF 填充，tar.exe 报 "Truncated input file"；Python tarfile 不能整档索引。build_evidence.py 改用 bsdtar 一次提取所需成员，24 个成员均与 inventory.json 的 sha256/size 相等。
- 06 为 2026-12-16 另一次开机的只读复探（up 3:48），与 L2-04 的 2026-12-15 主采集窗口（btime 1797340550，up 24:37）不同周期；固件 24 项 sha256 与快照全等。复探输出不含 SN/MAC/IP/hostname。
- 未做任何写入、重启、kill 或故障注入；stop/rcK 分支、panic 恢复与条件测试脚本分支只有静态证据。
- 07 来自服务器解包树 rootfs_x 的只读查询；输出里的服务器绝对路径已统一改写为 rootfs_x/ 相对前缀，sha256 保持原值。
