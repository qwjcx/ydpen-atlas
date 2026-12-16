# X-06 evidence — init 以外脚本与自动化

- 桶：X-06（layer X，rubric F）；快照 SNAP-2026-12-15；采集补窗 2026-12-16（只读）。
- 公开展示的是脱敏 Tier 1 证据（命令/脚本/摘录/输出）。原始探针长输出不进公开仓库；本目录只保留清洗后的摘录。

## 文件
| 文件 | 说明 |
|---|---|
| 01_script_catalog.txt | usr/bin、usr/sbin、etc、opt/unixbench、rockchip-test 的 shebang 脚本清单（234 个 scoped；全树 268 取 numbers l8_02_scripts_shebang）+ 非 shebang 自动化工件表 |
| 02_automation_matrix.txt | 触发→脚本→动作→权限→输入可控性→风险 全矩阵（A 热插拔、B 定时/日志、C 省电、D 网络/USB、E OTA、F 工厂/配置） |
| 03_rules_configs.txt | mdev.conf、udev 规则清单与项目相关规则、usbmount、network、profile.d、syslog.conf、cron/at/watchdog/logrotate 存在性、input-event 活动映射、live 权限/状态 |
| 04_script_excerpts.txt | S99/定时/OTA/省电/网络/蓝牙/USB/工厂等关键脚本原文摘录（adbd_auth.sh 不在内；S98 默认 SN 占位已替换） |
| 05_reference_scan.txt | 脚本名调用者扫描（文本目录 + 选定库串）；含 0 命中项与范围限制 |
| 06_key_hashes_and_watchdog.txt | 关键文件 sha256 锚点；watchdog 串/符号；S01 mdev 行；adapter_core 的 check_ota_space 串 |
| 07_live_probe.txt | 2026-12-16 17:27 CST live 只读探针（device perms/crontab/watchdog/processes/tmp flags） |
| scripts/probe_server_01..12.sh | 服务器 rootfs_x 只读采集脚本（$ROOTFS_X 或 $HOME/ydpen/data/rootfs_x；sudo sh -s） |
| scripts/probe_live_x06.sh | 笔端只读探针（无写入/无服务变更） |
| scripts/make_manifest.mjs | 生成 manifest.json（E-<sha256[:12]>） |

## 复现
```sh
# 服务器 rootfs_x（只读；ssh 走本地脚本 stdin）
Get-Content -Raw scripts/probe_server_01.sh | ssh -i <key> -p <server-port> <user>@<server> "sudo sh -s"
Get-Content -Raw scripts/probe_server_02.sh | ssh -i <key> -p <server-port> <user>@<server> "sudo sh -s"
# ... 03..12 同理

# 笔端只读（另一次开机窗口，recorded）
Get-Content -Raw scripts/probe_live_x06.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s"
```

## 记录条件与局限
- 静态：rootfs_x（SNAP-2026-12-15，erofs 解包树），只读取文/哈希；不改设备。
- live：2026-12-16 17:27:13 CST，RK3562_Orange_V0，up 9:18；只读命令（ls/stat/cat/ps/crontab）。
- 旧文引用：L2-01/02/04/05/07、L0-08/09/10、L1-04/05、L8-01/02/04、X-02 的已登记证据；本桶不重复其采集。
- 未覆盖：/userdisk、/userdata 的完整内容（SNAP 为空目录）；miniapp JS 包；实际执行/重放（全部为静态+只读观测）。
- 项目期注入（/userdisk/antishutdown.sh、mitm/ssh、power_lost_test.sh 与 skip_login.sh 追加行等）不计原厂面，文中单列。
- 脱敏：无完整 SN、无密钥/口令值、无本机绝对路径（C: 盘符）、无 192.168.x.x、无构建路径；server 绝对路径改写为 rootfs_x/ 相对口径。
