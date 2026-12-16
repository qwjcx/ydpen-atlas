# L2-06 用户权限与进程模型 · 证据包（Tier 1，公开脱敏）

快照：**SNAP-2026-12-15**。静态基线 = system_a.img（erofs，slot _a）的解包树 rootfs_x 与 inventory.json；
运行态 = 同一设备的一次只读 SSH 采集（2026-12-16 02:04–02:10 CST，uptime 13316 s，开机时刻约 2026-12-15 22:22 CST，
内核 5.10.160，cmdline: androidboot.slot_suffix=_a root=/dev/mmcblk0p9，根文件系统 erofs 只读挂载）。

## 文件清单

| 文件 | 类型 | 说明 |
|---|---|---|
| out_static_rootfs.txt | 静态输出 | rootfs_x（system_a.img erofs 解包树）：/etc/passwd、/etc/group、/etc/shadow（脱敏，仅保留算法/锁定状态）、/etc/inittab、关键路径 stat、SUID/SGID、世界可写、busybox 符号链接计数、dbus/system.conf 与 runDbus |
| out_image_inode_bytes.txt | 静态输出 | 直接从 system_a.img 按 nid×32 读出的 32 字节 erofs inode：i_mode 原始小端值（busybox 0x89ed=0104755 等），用于判定 SUID 位 |
| out_image_dump_erofs.txt | 静态输出 | dump.erofs --path 输出：Access 字段只显示 0755/0711（工具不打印 SUID 位），保留为「工具口径冲突」证据 |
| out_inventory_modes.txt | 静态输出 | 对 inventory.json 的 m 字段统计：0 个 SUID、busybox 0o755（解包/清单口径丢失 SUID 位） |
| out_live_runtime.txt | 运行态输出（已脱敏） | 只读 SSH 采集：passwd/group/shadow（脱敏）、关键路径 stat、mount、SUID/SGID、ps、/proc/<pid>/status 凭据表、/proc/net/unix、socket inode→属主、/proc/<pid>/environ（仅变量名与 PATH/HOME/USER/PWD/SHELL/LOGNAME）、/root 与 /run 清单 |
| out_summary.txt | 派生汇总 | 由 out_live_runtime.txt 重算：任务数、uid/CapEff/CapBnd/NoNewPrivs 分布、非 root 任务、UNIX socket→属主、关键 stat |
| scripts/collect_static_server.sh | 采集脚本 | 只读遍历 rootfs_x；`sh collect_static_server.sh <rootfs_x>` |
| scripts/collect_live.sh | 采集脚本 | 设备端只读采集；经 SSH stdin 以 root 执行；不写设备文件、不发信号、不重启服务 |
| scripts/probe_image_modes.sh | 采集脚本 | `dump.erofs --path=<p> <system_a.img>`，只读 |
| scripts/probe_inode_bytes.sh | 采集脚本 | `dd skip=<nid*32> count=32 | od -A d -t x1` 读取 inode 原始字节 |
| scripts/sanitize_live.py | 后处理脚本 | 把原始采集中的 SN 前缀串改写为 MEB0...，屏蔽内网 IP/主机名，输出 out_live_runtime.txt，并自检残留 |
| scripts/derive_summary.py | 派生脚本 | 从 out_live_runtime.txt 重算 out_summary.txt |
| scripts/analyze_inventory.py | 派生脚本 | 从 inventory.json 统计 SUID/世界可写/busybox 模式（复现冲突） |

## 采集条件与只读性

- 静态：在服务器上读取 system_a.img 与其解包树 rootfs_x，不写镜像、不写解包树；inventory.json 来自同一解包树（4035 文件 + 1114 链接）。
- 运行态：仅 SSH 只读命令（cat/stat/ls/ps/readlink/find/grep/awk）；未在设备上写入或删除文件，未 kill 进程，未重启服务。
- 并发提示：采集期间同一设备上还有别的只读采集会话（ps 中可见其 sh -c 与临时拉起的 guardian_run ubusd pid 2777→ubusd 2780、runDictPen 2778→miniapp 2788）。
  这些进程不属于原厂常驻集合，卡片计数已剔除；受影响的瞬态 socket 见 out_summary.txt 的 owner=2780/2788 行。
- 脱敏：不写完整 SN（MEB0...）、不写 IP（笔地址一律 <pen-ip>）、不写主机名、不写完整密钥/口令哈希。
  /etc/shadow 仅保留 <LOCKED>/<HASH_...> 标记与算法前缀；/proc/<pid>/environ 仅保留变量名和 PATH/HOME/USER/PWD/SHELL/LOGNAME 的取值；
  sysconfig-manager 的 argv 中 SN 已改写为 MEB0...；原始未脱敏文件已在本地删除。

## 重放

```
# 1) 静态：解包树（服务器）
Get-Content -Raw evidence/L2-06/scripts/collect_static_server.sh | ssh -i <key> -p <port> <user>@<server> "sudo sh -s -- <rootfs_x>" > evidence/L2-06/out_static_rootfs.txt

# 2) 静态：镜像 inode 原始字节（判定 SUID 位；只读）
Get-Content -Raw evidence/L2-06/scripts/probe_inode_bytes.sh | ssh ... "sudo sh -s -- <system_a.img>" > evidence/L2-06/out_image_inode_bytes.txt
Get-Content -Raw evidence/L2-06/scripts/probe_image_modes.sh | ssh ... "sudo sh -s -- <system_a.img>" > evidence/L2-06/out_image_dump_erofs.txt

# 3) 运行态：设备只读采集（root@<pen-ip>:2222），原始件存 _raw_live2.txt
Get-Content -Raw evidence/L2-06/scripts/collect_live.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s" > evidence/L2-06/_raw_live2.txt
python evidence/L2-06/scripts/sanitize_live.py        # 生成 out_live_runtime.txt 并自检残留；随后删除 _raw_live2.txt
python evidence/L2-06/scripts/derive_summary.py       # 生成 out_summary.txt
python evidence/L2-06/scripts/analyze_inventory.py    # 生成 out_inventory_modes.txt（需 inventory.json）
```

## 关键局限（与卡片 unknowns 对应）

1. **静态解包树与镜像/运行态的 SUID 位不一致**：inventory.json 与 rootfs_x 的 mode 均无 SUID（busybox 0o755，find 0 命中），
   但 system_a.img 的 erofs inode 原始字节 i_mode=0x89ed→0104755，且运行态只读 erofs 挂载 stat=4755（9 个 SUID，含 busybox、mount、ping、ssh-keysign 4711，ctime 均为 2026-04-22 镜像构建时刻）。
   dump.erofs 的 Access 字段同样只显示 0755。判定：解包/清单口径（含 dump.erofs 打印）丢失 SUID 位，**以镜像 inode 原始字节 + 运行态 ro 挂载 stat 为准**；已作为 conflict/tool-error 提案。
2. fw_dump/rootfs.tar（2,101,015,559 B）尾部截断（tar 报 Truncated input file），且末尾混入运行期 /sys 条目，未作为本卡静态基线；静态账号/模式用 rootfs_x + system_a.img。
3. 运行态为单次开机只读快照（172 个任务表），未做故障注入、未做非 root 用户的访问控制实测（如 setuid busybox 提权、/proc/<pid>/environ 跨用户可读性）。
4. 该内核 /proc/<pid>/status 无 Seccomp 字段 → seccomp 启用状态未知（未测）。
5. environ 属主为 0400 root:root（采样所见的 root 进程）；sshd 改写进程标题后 environ 读出无意义（2 个残缺名），不作结论。
6. sshd（/userdisk）、antishutdown.sh、mitm_watchdog.sh、node mitm_server.js 属研究注入，不是原厂权限模型，卡片只作对照说明。
