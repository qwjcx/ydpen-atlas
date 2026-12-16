# L1-05 证据说明（调试与日志接口）

- 桶：L1-05｜rubric F｜snapshot SNAP-2026-12-15｜depth II（静态 + 记录态运行证据）。
- 原始来源（只读）：
  1. `fw_dump/meta/{cmdline,dmesg,mounts,uname,version}.txt`（设备快照，SNAP-2026-12-15）。
  2. system_a（erofs）解包树 rootfs_x（inventory.json 同源，4035 文件 / 1114 链接）：`etc/`、`usr/`、`oem/`、`rockchip-test/` 下只读 cat/grep/stat/sha256sum。
  3. W0 证据 `evidence/L2-04/{01_ps,02_sockets,06_logs,09_timeline_sockets,10_probe}.txt`（同一快照的运行态：ps、/proc/net/unix、目录列表、fd 时间线）。
- 方法：
  - 文本/脚本：`scripts/collect.sh`、`scripts/collect_extra.sh`（ssh 只读管道，`ROOTFS_X` 指向解包树）。
  - 二进制：GNU readelf 2.42 取 .dynsym；capstone 5.0.7（Python 3.12.3）反汇编；.rela.plt / .rela.dyn 解析 PLT 与 GOT stub 符号。
  - 未修改设备、未重跑 ADB 开关/热插拔/panic 实验；运行态均为 SNAP-2026-12-15 记录。
- 脱敏：
  - 反汇编中的构建路径 → `<build-path>`；`adbd_auth.sh` 内口令 MD5 → `<md5-redacted>`。
  - 未收录完整 SN、完整密钥、本机绝对路径、设备 IP；证据内路径均为仓库相对路径或 /etc、/userdata 等设备内路径。
- 局限（why II）：ADB 开关未实机切换（默认关，ps 无 adbd）；setAdbStatus / youdao_set_adb 的返回码语义仅由反汇编推断；pstore 目录内容未采集；miniapp-dbg.socket 协议未抓包；devmem 目标寄存器归属无 DT/寄存器手册直接证据。
