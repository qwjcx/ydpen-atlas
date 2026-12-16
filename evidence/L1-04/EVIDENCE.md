# L1-04 证据说明（EVIDENCE）

- 桶：L1-04 文件系统与挂载｜rubric F｜snapshot SNAP-2026-12-15（卡片深度 II，质量由质检核定）
- 证据 ID：E-<sha256[:12]>，sha256 为文件整文件哈希；manifest 见同目录 manifest.json。
- Tier：Tier 1（公开脱敏证据包）。本目录不含密钥、证书私钥、设备序列号或用户数据。

## 1. 原料与采集条件

| 原料 | 相对路径 | 说明 |
|---|---|---|
| 快照 mounts | fw_dump/meta/mounts.txt | 18 行，原样复制为 01_mounts_snapshot.txt |
| 快照 df | fw_dump/meta/df.txt | 7 个挂载点，原样复制为 02_df_snapshot.txt |
| 快照 cmdline | fw_dump/meta/cmdline.txt | 8 token，原样复制为 03_cmdline_snapshot.txt |
| 快照 meminfo / dmesg | fw_dump/meta/meminfo.txt、dmesg.txt | 摘录为 04、05 |
| rootfs.tar | fw_dump/rootfs.tar | 运行态打包（2,101,015,559 B）；本地只抽取 etc/* |
| erofs 解包树 | 服务器 rootfs_x（来自 system_a.img erofs，与 inventory.json 同源） | 只读取 etc/*、usr/bin/* 摘录 |
| inventory.json | 仓库根 inventory.json | 4035 files / 1114 links / 5149 items；交叉核对 07 |
| 只读 live 探针 | 笔（只读 SSH，经 stdin 运行 scripts/probe_mounts_live.sh） | 设备时钟 2026-12-15T18:06Z；输出 probe_mounts_live.txt（已脱敏） |

注：rootfs.tar 尾部截断（bsdtar 报 Truncated input file，tar 列表止于 ./sys 之后）；etc/* 成员完整，usr/bin/* 不在 tar 内，改由服务器 rootfs_x 只读获取。根文件系统静态原件以 rootfs_x（erofs 镜像解包）为准；rootfs.tar 中 /etc 下若干文件是运行态内容（含 bind 后的内容），卡片中按“runtime-copy(tar)”区分。

## 2. 复现命令（相对仓库根；主机/密钥以占位符表示）

```powershell
# 抽取 rootfs.tar 的 etc 成员（退出码 1 来自归档尾部截断，属预期）
powershell -ExecutionPolicy Bypass -File evidence/L1-04/scripts/extract_sources.ps1

# 由快照派生 01–07
python evidence/L1-04/scripts/build_evidence.py

# 只读 live 探针（stdin 传入脚本，避免远端落盘）
Get-Content -Raw evidence/L1-04/scripts/probe_mounts_live.sh |
  ssh -i <key> -p <pen-port> root@<pen-ip> 'sh -s' > evidence/L1-04/probe_mounts_live.txt
# 输出已把主机名前缀后的编号替换为 <suffix>；探针未输出证书目录清单。

# 服务器 rootfs_x 原件（示例：base64 取回后写入 sources/rootfs_x/<相对路径>）
ssh -i <key> -p <server-port> <server-user>@<server-host> "sudo base64 -w0 <rootfs_x>/etc/asound.conf"
ssh -i <key> -p <server-port> <server-user>@<server-host> "sudo sha256sum <rootfs_x>/etc/ssl/certs/ca-certificates.crt"
```

## 3. 脱敏与边界

- 主机名后缀已替换为 `<suffix>`；未写入设备序列号、完整密钥、私钥/CA 文件名与内容、本机或服务器绝对路径、内网地址。
- live 探针只执行 date/uname/cat /proc/df/stat/sha256sum/readlink/ls -ld/grep/ps 等只读命令；未挂载、未卸载、未写块设备、未改配置。
- 证书目录只记录数量级哈希（bundle 大小/sha256），未落盘任何证书/私钥文件；探针输出不含密钥文件名。
- 对 /userdisk 仅记录与 bind 源有关的路径、大小、sha256 与目录属性；未采业务内容或用户数据。

## 4. 局限

- live 探针为补充只读复核（设备时间 2026-12-15T18:06Z），不等同于重新采样快照；snapshot 主证据仍是 fw_dump/meta。
- snapshot /proc/mounts 为 18 行，缺 configfs 一条；live 为 19 行（含 /sys/kernel/config configfs）。差异按“采集时点/后挂载”记录为未知，不修改快照数字。
- /etc/hosts 与 /etc/ssl/certs/ca-certificates.crt 的 bind 建立者不在 rootfs 脚本内；live 仅能看到 mountinfo 源子树（/userdisk/mitm_state、/userdisk/mitm_ca）与相关运行进程名，因果未验证。
- 未做任何 mount/umount/remount/bind 写实验；erofs 只读强制性与写入失败表现未实测。
