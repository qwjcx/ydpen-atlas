# EVIDENCE — L0-08 无线与蜂窝

## 采集条件
- snapshot：SNAP-2026-12-15；设备运行态（内核 Linux 5.10.160 #6 SMP aarch64，get_pcba_version 实测为 `RK3562_Orange_V0`）。
- 只读补采：2026-12-16 01:09 CST（root SSH 2222），使用 `scripts/probe_wireless*.sh` 经 `ssh ... "sh -s"` 执行；仅 ls/cat/od/readlink/iw/iwconfig/hciconfig/btmgmt/ps/lsmod/sha256sum 等读取命令，**未写 /dev/bes2600、未改 rfkill、未启停服务、未调用 miniapp API**；三条脚本退出码 0。
- 静态来源：`fw_dump/meta/` 快照文本（dmesg/modules/devices/initd_ls/device_tree_ls/uname/cmdline）；`inventory.json`（rootfs_x 全量清单与 sha256）；服务器解包树只读 cat 取配置/脚本原文；二进制仅在本机 PC 做 strings/sha256（原件不随仓库发布）。
- 复现：`Get-Content -Raw scripts/probe_wireless.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s"`（其余两个脚本同理）；PC 侧字符串脚本 `scripts/extract_strings.py <二进制> <输出目录>`。

## 文件索引
| 文件 | 类型 | 说明 |
|---|---|---|
| scripts/probe_wireless.sh | 脚本 | 运行态只读探针：ps/lsmod/rfkill/SDIO/bes2600 参数/sysfs/iw/iwconfig/ip/hciconfig/btmgmt/LTE 设备探测/hal 二进制哈希（脚本内已脱敏 SN/IP/SSID/AP-BSSID） |
| scripts/probe_wireless_dt.sh | 脚本 | DT 节点 wireless-wlan / wireless-bluetooth 属性（hex）、SDIO 驱动、ttyS1、sys_config、dnsmasq/dbus/ubus、/data 符号链接 |
| scripts/probe_wireless_extra.sh | 脚本 | iw phy 能力带、hcitool、dmesg 计数、wpa.log、recovery 计数、工具版本 |
| scripts/extract_strings.py | 脚本 | PC 侧通用 ASCII strings 提取（另可统计 JSProxy 符号） |
| out1_runtime_wireless.txt | 实测输出 | probe_wireless.sh stdout（已脱敏） |
| out2_runtime_dt_service.txt | 实测输出 | probe_wireless_dt.sh stdout |
| out3_runtime_extra.txt | 实测输出 | probe_wireless_extra.sh stdout |
| out4_dmesg_wireless.txt | 快照摘录 | fw_dump/meta/dmesg.txt 的无线/蓝牙/rfkill/SDIO 行（82 行；122 条重复 busy 行折叠为计数；AP BSSID 脱敏） |
| out5_meta_modules.txt | 快照摘录 | modules/uname/cmdline/devices/device_tree_ls/initd_ls 子集 |
| out6_configs_scripts.txt | 原文摘录 | wpa_supplicant/dnsmasq/dhcpcd/hostapd 配置、init.d 脚本、runWpas/runWifiMgr/runBluez/runBtMgr/runBlueAlsa/bt_init.sh/S40network 等（hostapd 仅键行；大文件取相关行） |
| out7_binaries_strings.txt | 摘录 | 关键二进制/模块/固件的 inventory sha256 与 strings 摘录（已剔除厂商构建路径行） |
| out8_jsapi_proxies.txt | 摘录 | JSWifiProxy(21) / JSBlueToothProxy(39) / JSLteProxy(16) 的方法与回调符号清单、模块初始化名 |
| manifest.json | 索引 | E-<sha256[:12]> → sha256 → 文件 → 描述 |

## 脱敏说明
- 文档与证据中：完整 SN 不出现（BT 名写作 `YDPen:MEB0...`）；主机名写作 `<host>`；AP BSSID 写作 `<ap-bssid>`；SSID 写作 `<redacted>`；IPv4 写作 `<redacted>` / `<pen-ip>`；本机与厂商构建路径已剔除或改相对路径。
- 设备自身 Wi-Fi MAC 与蓝牙 BD Address 保留（本卡主题为 MAC 来源与取值；二者不属于 brief 禁止项）。
- 未拷贝任何真实用户态 wpa_supplicant.conf 内容（仅静态模板 `/etc/wpa_supplicant.conf` 的占位 SSID/PASSWORD）。

## 局限
- 只读快照与运行态采样，不包含受控实验：无吞吐/丢包/WPS/AP 模式/BLE 广播/A2DP 连接/休眠唤醒测试；未调用 miniapp API；未抓 ubus/D-Bus 报文。
- 运行态 dmesg 环形缓冲已被 `bes2600_pwr_set_busy_event_with_timeout_async` 刷满（162 条），启动期无线日志以快照 `fw_dump/meta/dmesg.txt` 为准。
