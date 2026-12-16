# evidence/L4-07 · IPC 线程模型（rubric B）

- bucket: L4-07；snapshot: SNAP-2026-12-15；证据采集时间：2026-12-16 04:29–04:42 CST（设备时间）。
- 静态材料：服务器 rootfs_x（由 SNAP-2026-12-15 system_a.img 解包）上的 ELF 元数据/dynsym/字符串/反汇编；用 python3.12 + pyelftools + capstone 在服务器只读运行。
- 运行材料：对笔的只读探针（/proc/<pid>/status、/proc/<pid>/task/*、/proc/<pid>/maps、/proc/<pid>/fd、/proc/net/unix、/dev/shm、/usr/shm?、/proc/sysvipc/*、`ubus list`）。探针脚本经 stdin 送入远端 `sh -s`，不写设备。
- 脱敏：不含完整 SN/密钥/本机绝对路径/设备 IP/构建路径；ELF rpath 值统一替为 `<build-path-redacted>`；探针中 sysconfig-manager 的 cmdline 省略。
- 证据 ID：E-<文件 sha256 前 12 位>，见 manifest.json。

## 文件

| 文件 | 方式 | 说明 |
|---|---|---|
| 01_live_probe.txt | recorded | 17 个库/二进制 sha256、23 个关键进程 status/线程/wchan/maps/fd、unix socket、SysV IPC、/dev/shm、ubus list |
| 01b_live_confirm.txt | recorded | 04:35 CST 复核：/run/ubus 无 ubus.sock、`ubus list` 失败、ubusd 146 fd 表 |
| 02_static_ipc_elf.json | replay | 23 文件 ELF 元数据/dynsym/字符串 + 全树 1068 ELF 反依赖 |
| 03_live_maps_threads.txt | recorded | 04:41 CST 复核：164 进程/283 线程；关键进程线程数；映射 IPC 库的进程 |
| 03b_static_summary.txt | replay | 静态结果汇总（派生） |
| 04_exports_defined.tsv | replay | 已定义 dynsym 全表（libfalcon 仅 IPC 相关子集） |
| 05_undefined_symbols.tsv | replay | 未定义导入符号 |
| 05b_revdeps.tsv | replay | DT_NEEDED 反依赖（1068 ELF） |
| 06_disasm_shims.txt | replay | sender/center/youdao_console_run 反汇编 + sender 全字符串 |
| 07_disasm_sender_helper.txt | replay | sender 本地函数 0x1344（sprintf → youdao_console_run） |
| 08_center_strings_sender_templates.txt | replay | center 全字符串（5 个 uevent 接收主题）+ sender 模板地址解析 |
| 08_strings_ipc.txt | replay | 23 文件 IPC 相关字符串 |
| 09_disasm_base_ipc.txt | replay | YUbusCenterPrivate/YUbusCenter/YUbusSender 构造与 Instance |
| 10_disasm_ubuscenter_thread.txt | replay | YUbusCenterPrivate 线程 lambda @0x51aa8 |
| 11_signal_decode.txt | replay | 实时 SigIgn/SigCgt/SigBlk 解码 |
| scripts/probe_pen.sh, probe_confirm.sh, probe_maps.sh | replay | 只读探针脚本（经 stdin 送入远端 sh -s） |
| scripts/analyze_ipc.py, disasm_ipc.py, disasm_range.py, build_derived.py, build_manifest.py | replay | 静态分析/反汇编/派生/清单脚本 |

## 复现

1. 静态：`python3.12 analyze_ipc.py <rootfs_x> > 02_static_ipc_elf.json`；`python3.12 disasm_ipc.py <rootfs_x> > 06_disasm_shims.txt`；`python3.12 disasm_range.py <rootfs_x> oem/YoudaoDictPen/output/libs/libyddal_base_ipc.so 0x51aa8 0x220 > 10_disasm_ubuscenter_thread.txt`。
2. 运行：`ssh <pen-ip> "sh -s" < scripts/probe_pen.sh > 01_live_probe.txt`（实际用本地 PowerShell 管道；只读）。
3. 派生与清单：`python scripts/build_derived.py`；`python scripts/build_manifest.py`。

## 限制

- 运行面只有 2026-12-16 04:33–04:42 CST 的单次只读窗口；未做受控 IPC 收发实验/strace/抓包，线程数随时间可能变化。
- 探针时刻 `/run/ubus/ubus.sock` 路径不存在（目录 mtime 02:17），但 ubusd 146 仍持有已绑定的监听 socket（inode 2281，fd 7）；`ubus list` 失败。原因未知，不能外推到 SNAP 时刻（SNAP 时该文件存在，0666）。
- SysV IPC 的 lpid 为“最近一次操作 PID”，快照中出现的 2788 已不存在；段名（如 Miniapp2SoundRecord）与具体 shmid 的对应未验证。
- libfalcon.so 导出 18820 个，04 表仅保留 IPC 相关子集；完整导出见 L3-01。
# end