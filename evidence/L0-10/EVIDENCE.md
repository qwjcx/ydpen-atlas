# EVIDENCE — L0-10 设备树与驱动映射

## 采集条件
- snapshot：SNAP-2026-12-15；设备运行态（Linux 5.10.160 #6 SMP aarch64，DT model `Rockchip RK3562 ORANGE LP4 V10 Board`）。
- 方式：root 只读 SSH（端口 2222）执行 `probe_dt.sh`、`probe_extra.sh`、`probe_modules.sh`（base64 经 stdin 送入 `sh`）；仅 ls/cat/readlink/od/sha256sum/wc，未写设备、未开关流、未调用 miniapp API、未加载或卸载模块。三条脚本退出码均为 0。
- 证据库只读检索：在服务器 rootfs_x 上以 `nm -D --defined-only` + `c++filt` 列出两个 JSAPI 库的 Proxy 类名（`collect_jsapi_classes.sh`），未修改任何文件；退出码 0。
- 复现命令（占位符化）：
  - `Get-Content -Raw probe_dt.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s" > out1_dt_buses.txt`
  - `Get-Content -Raw probe_extra.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s" > out5_dev_sysfs.txt`
  - `Get-Content -Raw probe_modules.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s" > out6_driver_modules.txt`
  - `python filter_dmesg.py <fw_dump/meta/dmesg.txt> out2_dmesg_excerpt.txt`
  - `python analyze_probe.py out1_dt_buses.txt > out4_summary.txt`
  - `sh collect_jsapi_classes.sh <rootfs_x_dir> > out3_jsapi_classes.txt`
- 说明：本机到笔的实时采集与服务器检索均在授权只读范围内；证据文件只保留工具输出与类名，不保留主机地址、密钥路径或本机路径。

## 输入原料（记录态；哈希取自 fw_dump/SHA256SUMS 并本地复核）
| 原料 | sha256 | 用途 |
|---|---|---|
| fw_dump/meta/dmesg.txt | 781ad8d49328d029be36c538b9a4243ac098a095f757e175f77bcc51d4c70df1 | out2 的过滤输入（3574 行） |
| fw_dump/meta/device_tree_ls.txt | 5a630c974b9c7d55f2aa70526a086a2db8e73814d504b6fb1cf5941fb2664ef2 | DT 顶层 139 项对照 |
| fw_dump/meta/devices.txt | 7e0adfd32171c80a13894d0698a3f5c8a76dc153f625d24db82a2288b478b399 | /proc/devices 字符/块设备号 |
| fw_dump/meta/modules.txt | bb103dd742ddd4429070175d321500008ee4948cac7dec1ee38f9f75b2652610 | /proc/modules（42 行） |
| fw_dump/meta/cmdline.txt | 2263f748c3963cba93e82ea4d1cc866ac23039c5bfd87f88b26b65a580a195fc | 内核 cmdline |
| fw_dump/meta/uname.txt | 6239f69ca1ac7232469ff8fd5ff1cd63b7f6d03c45be5ad957298db91fa28e35 | 内核标识 |
| fw_dump/meta/mounts.txt | 0331053cc12e7ce48d7edfc2203c01138a3b9e53b1ba6c2e2546f1fc76ad21d4 | 挂载面 |

## 文件索引
| 文件 | 类型 | 说明 |
|---|---|---|
| probe_dt.sh | 脚本 | DT 节点（compatible/status/reg）、aliases、bus devices、bus drivers、classes、key sysfs |
| probe_extra.sh | 脚本 | /dev 节点、tcpc/extcon/udc、misc dev 号、声卡/PCM、分区、leds |
| probe_modules.sh | 脚本 | 121 个注册驱动目录 → module 链接（或 builtin） |
| filter_dmesg.py | 脚本 | 从记录态 dmesg 过滤 0–12 s 驱动探测行；剔除含 CPU Serial/Wi-Fi MAC 的行 |
| analyze_probe.py | 脚本 | 对 out1 统计节点/总线/驱动/class，生成 out4 |
| collect_jsapi_classes.sh | 脚本 | 服务器端只读列出 JSAPI 库反修饰符号中的 Proxy 类名 |
| out1_dt_buses.txt | 实测输出 | 2026-12-15 运行态（当前开机）只读 SSH 输出，622 行 |
| out2_dmesg_excerpt.txt | 记录态摘录 | 由 fw_dump/meta/dmesg.txt 过滤的 0–12 s 驱动探测行（509 行） |
| out3_jsapi_classes.txt | 只读输出 | 两个 JSAPI 库的 Proxy 类名及反修饰符号提及次数（非方法数） |
| out4_summary.txt | 派生摘要 | out1 的计数与清单摘要（可复算） |
| out5_dev_sysfs.txt | 实测输出 | /dev 列表、extcon/udc、misc dev 号、/proc/asound、/proc/partitions、leds |
| out6_driver_modules.txt | 实测输出 | 121 行 BUS\|DRIVER\|MODULE：97 无 module 链接、24 有 module 链接（18 个模块名） |
| EVIDENCE.md | 说明 | 本文件 |
| manifest.json | 索引 | E-<sha256[:12]> → sha256 → 文件 → 描述 |

## 脱敏与局限
- 已剔除：dmesg 中含 CPU Serial、Wi-Fi MAC/关联 AP 的行；复现命令与 manifest 用 `<pen-ip>`、`<key>`、`<rootfs_x_dir>` 占位；不含设备 SN、完整密钥、本机绝对路径、厂商构建路径、内网地址。
- 只读边界：未打开设备文件做读写/ioctl，未开流，未调用 miniapp API，未做音频放录/网络收发/触摸/传感器/NPU/解码的功能测试。因此本包证明的是“枚举/绑定/暴露/瞬时状态”，不证明各外设端到端功能。
- 时间：out1/out5/out6 为 SNAP-2026-12-15 设备运行态的一次只读抓取；动态值（温度、电量）随采集时刻变化，卡内引用时标注“采集瞬时”。
