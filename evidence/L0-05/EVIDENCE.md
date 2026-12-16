# EVIDENCE — L0-05 摄像头B·拍照

## 采集条件
- snapshot：SNAP-2026-12-15；设备运行态（内核 Linux 5.10.160 #6 SMP aarch64，Rockchip RK3562）。
- 设备侧：2026-12-16 00:39 CST 只读 SSH（root，端口 2222）执行 `probe_gc05a2.sh` / `probe_gc05a2_extra.sh` / `probe_gc05a2_apps.sh`（脚本经 base64 管道喂 `sh`，cwd 为设备根 `/`）。命令只读：ls/cat/readlink/od/media-ctl -p/v4l2-ctl 查询（--list-devices、--info、--list-formats-ext、--get-fmt-video、--all）/ps/fd 列表/tr-string 原子扫描。**未写设备文件、未开流、未调用 miniapp API**。
- 服务器侧：只读解包树 `rootfs_x`（cwd 设为解包根）；只做 strings/nm/readelf 与 capstone 反汇编（python3 + capstone 5.0.7）。
- 快照侧：`fw_dump/meta/dmesg.txt`（3574 行）只读过滤，未改动快照。
- 复现：`<rootfs_x> = 服务器解包根`；`scp`/管道执行脚本均不写设备。设备脚本：`ssh -i <key> -p 2222 root@<pen-ip> "base64 -d | sh" < <(base64 -w0 probe_gc05a2.sh)`；服务器脚本：`cd <rootfs_x> && python3 <script> <args>`。

## 文件索引
| 文件 | 类型 | 说明 |
|---|---|---|
| probe_gc05a2.sh | 脚本 | 设备只读探针 1：i2c 2-0037/2-000c、gc05a2/dw9714 DT、video11–21/29–35、media1/media3 拓扑、v4l2-ctl --list-devices、/proc/modules、platform/i2c 绑定、fd 占用、ps |
| probe_gc05a2_extra.sh | 脚本 | 设备只读探针 2：dmesg 实时环、DT 补充（port/endpoint/lens-focus/vcm）、video29/30/11 格式与默认帧、subdev7 控制、应用目录 |
| probe_gc05a2_apps.sh | 脚本 | 设备只读探针 3：38 个 pkg 目录 appName、含 camera manager atom 的 js.bin、AI拍照 camera atoms |
| disasm_camera_proxy.py | 脚本 | 服务器端 capstone：反汇编 libjsapi_export.so 的 camera_module_init_jsapis 并解析 adrp/add 字符串引用 |
| scan_ydal_camera.py | 脚本 | 服务器端：定位 YCcCameraModule/YCameraUtils 所在库，抽取 hal-camera/hal-ccamera 的 camera 相关字符串 |
| scan_ydal_camera2.py | 脚本 | 服务器端：hal-ccamera 全字符串、libyddal_business.so 的 camera 相关字符串与 NEEDED |
| out1_gc05a2_sysfs_dt_media_fd.txt | 实测输出 | probe_gc05a2.sh 输出（hostname 已替换为 `<pen-host>`；删除含本机路径的 ssh 报错行） |
| out2_dmesg_formats_dt_apps.txt | 实测输出 | probe_gc05a2_extra.sh 输出（去控制字符；截断于实时 dmesg 段之后，含格式/控制/应用目录） |
| out3_jscamera_disasm.txt | 实测输出 | disasm_camera_proxy.py 输出（已删除含厂商构建路径的字符串行） |
| out4_ydal_camera_scan.txt | 实测输出 | scan_ydal_camera.py 输出 |
| out5_halccamera_ydal_strings.txt | 实测输出 | scan_ydal_camera2.py 输出（已过滤含 `/data1/` 的行） |
| out6_dmesg_snapshot_gc05a2.txt | 摘录 | 快照 dmesg.txt 的 B 路关键词逐行摘录（72/3574 行） |
| out7_apps_camera_atoms.txt | 实测输出 | probe_gc05a2_apps.sh 输出：appName 清单、含 camera atom 的 js.bin、AI拍照 atoms |
| out8_binary_hashes.txt | 实测输出 | 6 个库/二进制（libjsapi_export.so、libjsapi_export_core.so、libyddal_business.so、libydhal_devices.so、hal-ccamera、hal-camera）的 size 与 sha256（服务器只读） |
| manifest.json | 索引 | E-<sha256[:12]> → sha256 → 文件 → 描述 |

## 脱敏与局限
- 已替换设备 hostname、删除含厂商构建路径的行与 ssh 报错中的本机路径；输出中无完整 SN、无密钥、无设备网段 IP、无本机绝对路径。
- 运行证据=运行态只读查询 + 快照 dmesg；未做任何开流/读帧/API 调用，因此不出帧率、JPEG 字节或画质结论。
- 实时 dmesg 环已回卷（仅余 2 行 dw9714 记录）；B 路启动与 1387–1391s 开流时间线取自快照 `fw_dump/meta/dmesg.txt`（out6）。
- out4/out5 的扫描对象是服务器 rootfs_x 解包树；应用 JS/lib 只做了 device 上的只读 strings/tr 扫描，未改应用文件。