# X-01 用户数据与持久化 — 证据包（Tier 1，公开脱敏）

对象：词典笔全系统持久化面（`/userdata`、`/userdisk`、SQLite 库、记录/配置/缓存/日志/共享内存）。
快照：SNAP-2026-12-15。对应卡片：`docs/X-01-用户数据与持久化.md`（rubric D，depth II）。

## 1. 原料、口径与边界

- 系统分区快照不含 `/userdata`、`/userdisk`（SPEC §7）；本桶数据来自 2026-12-16 设备只读实时探针（recorded）与服务器 `rootfs_x` 只读字符串扫描。L2-07 的 `userdata.img`（同快照期）用作旁证。
- 只采结构/schema/布局：不读取身份值、头像内容、音频负载、词条/历史/成绩记录内容；不读取 Cookie/license/Wi-Fi 凭据原文。
- SQLite 只取文件哈希、16 字节头、PRAGMA、sqlite_master 对象数、DDL 与每表 `count(*)` 行数量级；不取任何行内容。
- 用户派生表后缀 `_urs…` 掩码为 `_<user-tag>`；下载目录名 `u<digits>` 掩码为 `<user-id>`；头像时间戳文件名写为 `userAvatar_<epoch_ms>.jpg`。
- 原始探针输出含用户派生标识，只保存在私有 vault `vault_evidence_raw/X-01/`（`raw_db.txt`、`raw_inventory.txt`、`raw_layout.txt`、`raw_meta.txt`、`raw_ident.txt`、`raw_so_map.txt`、`raw_ctx.txt`），不进入公开目录。

## 2. 产物与别名

| 别名 | 文件 | 模式 | 内容 |
|---|---|---|---|
| X-01#1 | db_inventory.json | recorded | 19 个 SQLite 库的路径/字节/md5/sha256/头/PRAGMA/对象计数/表行量级/DDL（脱敏） |
| X-01#2 | db_schema.txt | recorded | 19 库的可读 schema 与行量级全表 |
| X-01#3 | layout_inventory.json | recorded | 挂载、`/userdata` `/userdisk` 目录统计、cfg、DictPenData、日志、缓存、shm、资源、app data 目录 |
| X-01#4 | layout_inventory.txt | recorded | 上述布局与文件清单的可读摘要（含顶层文件与 WAV 摘要） |
| X-01#5 | wav_records.json | recorded | `/userdisk/record` 两个 WAV 的 RIFF/fmt/data 头字段、实际长度与头不一致标注 |
| X-01#6 | writer_matrix.json | recorded | 19 库的属主 appid/app/库、写路径与同步上传线索；非库持久化写入方；生命周期事件 |
| X-01#7 | core_path_map.txt | recorded | 核心库/系统二进制中持久化路径静态串（已剔除构建路径） |
| X-01#8 | probe_00_layout.sh | replay | 设备只读探针 00：挂载、顶层布局、df/du |
| X-01#9 | probe_01_inventory.sh | replay | 设备只读探针 01：/userdata 子树统计、DB/shm/cookie 名搜索 |
| X-01#10 | probe_02_db.sh | replay | 设备只读探针 02：19 库哈希/头/PRAGMA/schema/行量级 |
| X-01#11 | probe_03_layout.sh | replay | 设备只读探针 03：cfg、DictPenData、日志列表、缓存、records、uresource、shm/SysV |
| X-01#12 | probe_04_meta.sh | replay | 设备只读探针 04：journal_mode、cookie 结构、CapData、WAV 头、prefs、资源扩展名 |
| X-01#13 | probe_06_so_map.sh | replay | 设备只读探针 06：已安装 app `.so` 的 DB/用户数据路径串匹配 |
| X-01#14 | probe_07_ident.sh | replay | 设备只读探针 07：两个 /userdata 小程序 manifest、非敏感配置哈希、data 文件形状 |
| X-01#15 | probe_08_ctx.sh | replay | 设备只读探针 08：cookie/user 数据路径的字符串上下文 |
| X-01#16 | server_probe_00.sh | replay | 服务器只读：rootfs_x 库/二进制目录清单 |
| X-01#17 | server_probe_01.sh | replay | 服务器只读：rootfs_x 二进制的持久化路径串匹配（不落临时文件） |
| X-01#18 | server_probe_02.sh | replay | 服务器只读：核心库路径串上下文 |
| X-01#19 | build_db.py | replay | 将 `raw_db.txt` 转为 `db_inventory.json` / `db_schema.txt`（`__file__` 解析默认路径，无本机绝对路径） |
| X-01#20 | build_evidence.py | replay | 将 vault 原始输出转为布局/ WAV / writer 矩阵与摘要 |
| X-01#21 | make_manifest.py | replay | 生成 manifest（EID = sha256[:12]） |
| X-01#22 | README.md | replay | 本说明 |

## 3. 复现（只读）

```sh
# 设备只读（脚本经 stdin 送入，不写设备）
ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < evidence/X-01/probe_02_db.sh
ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < evidence/X-01/probe_04_meta.sh
# 服务器只读（rootfs_x）
ssh -i <key> -p 50964 ydpen@<server> 'sudo sh -s' < evidence/X-01/server_probe_02.sh
# 本地重建（raw 输出由上面命令重定向到 vault_evidence_raw/X-01/）
python evidence/X-01/build_db.py <raw_db.txt> evidence/X-01
python evidence/X-01/build_evidence.py <raw_dir> evidence/X-01
python evidence/X-01/make_manifest.py
```

- `probe_00/01/03/06/07/08` 与 `server_probe_00/01/02` 均只读：只调用 ls/find/du/grep/od/head/wc/awk/sed/sqlite3 -readonly/sha256sum/md5sum/ipcs/strings；不写入设备或服务器。
- 实时读数会随运行变化（日志增长、数据库行数变化）；可复算的是方法、哈希与口径，不能保证未来重放得到同一实时数字。

## 4. 脱敏

- 凭据类（`/userdata/cfg/loginCookie`、`license`、`wpa_supplicant.conf(.bak)`）只登记路径/字节/模式/形态；cookie 只给行数（2）与行长（27/111），内容写 `[REDACTED-CRED]`，不列哈希。
- `system_info.bin`、`sys_config.conf`、`bes2600_dpd*.bin` 含设备标识/校准/配置内容，只登记路径/字节/模式，不读值、不列哈希。
- `DictPenData` 的 `userId`/`userName`/`userTag`/`userGender`/`userAvatarPath`、头像 JPG、CapData 帧、`curPoemAudio.downloading` 均未读取内容；只测字节与头字节（头像 JPEG、下载中 MP3 的 ID3 头）。
- 表中用户标识后缀（`_urs…`）掩码为 `<user-tag>`；下载目录 `u<digits>` 掩码为 `<user-id>`。
- 本目录不含 .amr、解包树、.so、音频、图片或含用户内容的输出；无本机绝对路径、无内网 IP、无 SN/凭据值、无构建路径。

## 5. 覆盖与限制

- 覆盖：19 个 SQLite 库（5 个 `/userdisk/database` 全局库 + 14 个 app/旧路径库）的全部对象与 DDL；`/userdata` 10 个一级目录、`/userdisk` 18 个一级目录的计数/字节；14 个 cfg 项；2 个录音 WAV；日志当前文件与轮转观测；缓存/偏好/共享内存/信号量/SysV 段；资源目录计数。
- 未覆盖：逐文件哈希的 `/userdisk/uresource`（3.9 GB 资源）与日志/缓存全集；受控写入/同步抓包；数据库每行内容与字段默认值语义；动态 Cookie 刷新时序；真实上传端点与签名。
- 深度 II：schema、哈希与布局可复算；数据生命周期主要依赖静态串与既有桶记录，未有本桶受控运行实验，不宣称 III。
