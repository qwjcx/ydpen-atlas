# X-05 证据包说明（外设固件，rubric C）

- 快照：SNAP-2026-12-15（rootfs_x 只读解包树，inventory.json 全量清单 5149 项）。运行窗口：2026-12-16 17:22 CST 设备只读 SSH 探针（uptime 33241 s，root）。
- 主题：外设与固件——BES2600(best2002) Wi-Fi/BT、Hynitron CST3240 触摸、SC2356/gc05a2/dw9714 摄像头与 /etc/iqfiles、RK817 codec/PMIC、AW883xx ACF、AW8680X 压力 AFE、gsensor/dio4480、panel/backlight。
- 产物：
  - 01_firmware_inventory.txt：rootfs_x 内 10 个固件文件（路径/大小/权限/sha256/头 24 字节/strings 头）；rtlbt 空目录；合计 861,680 B。
  - 02_driver_firmware_map.txt：相关 .ko 的固件相关 strings、bes2600 固件名与搜索路径、hynitron_touch 的 cst*_fw 符号（10 个固件对象，含 cst3240_fw 16,352 B）、modinfo。
  - 03_iqfiles_config.txt：/etc/iqfiles 14 个 JSON 的 bytes/sha256/顶层键与 sensor_calib 条目数。
  - 04_configs_scripts.txt：S40network、bt_load_bes2600_firmware、set_rk817_config、wifi_ap6xxx_rftest.sh、load_3A_server.sh、runWpas、librkaiq.so IQ 命名串、hal-press 的 AW8680X 路径串等。
  - 05_dmesg_snapshot_excerpt.txt：快照 dmesg（3574 行）中 <=30 s、外设/固件关键字 241 行；MAC 掩码 <mac>。
  - 06_live_probe.txt：设备只读实测（固件/模块 sha256、firmware_class、sysfs、/proc/modules、rkaiq fd、/data/cfg、中断）。
  - 07_derived_counts.txt：派生计数与 live↔snapshot 哈希对勾（固件 10/10、关键模块 6/6）。
  - scripts/server_probe_*.sh、pen_probe_live.sh、extract_dmesg.py、derive_counts.py、make_manifest.py：全部只读采集/派生脚本。
- 脱敏：不含 SN、密钥/凭据、本机绝对路径、私网 IP、构建路径；服务器路径一律改写为 rootfs_x 相对路径；dmesg 中 MAC 以 <mac> 替代；不复制固件二进制本体入公开证据（只留大小、sha256、头与少量可打印串）。
- 限制：未写设备、未重载驱动/固件、未触发固件升级、未开流；dmesg 启动段在当前运行态已被环形缓冲刷出（live dmesg 4362 行，firmware 命中 0），启动时序只能引快照 dmesg（05）。
- 复现（只读）：
  A) 静态：`ROOTFS_X=<rootfs_x 路径> sh evidence/X-05/scripts/server_probe_inventory.sh > evidence/X-05/01_firmware_inventory.txt`（drivers/configs/iqfiles 三个脚本同理）。
  B) 快照 dmesg：`python3 evidence/X-05/scripts/extract_dmesg.py --dmesg <fw_dump/meta/dmesg.txt>`。
  C) 设备：`ssh -i <key> -p <port> root@<pen-ip> 'sh -s' < evidence/X-05/scripts/pen_probe_live.sh > evidence/X-05/06_live_probe.txt`（全部 ls/cat/grep/sha256sum/ps/readlink，无写操作）。
  D) 派生与索引：`python3 evidence/X-05/scripts/derive_counts.py`；`python3 evidence/X-05/scripts/make_manifest.py`。