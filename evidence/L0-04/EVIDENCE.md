# EVIDENCE — L0-04 摄像头A·扫描头

## 采集条件
- snapshot：SNAP-2026-12-15；设备运行态（内核 Linux 5.10.160 #6 SMP aarch64，Rockchip RK3562 ORANGE LP4 V10）。
- 方式：只读 SSH（端口 2222）执行 `probe_camera*.sh`；未写设备文件、未开关流、未调用 miniapp API。
- 复现：`Get-Content -Raw probe_cameraN.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s"`；命令退出码 0。
- 采集窗口：预检 2026-12-15 21:23 CST（report/preflight.txt）；本桶补采 ~21:40 CST。

## 文件索引
| 文件 | 类型 | 说明 |
|---|---|---|
| probe_camera.sh | 脚本 | v4l2 节点→platform/驱动/dev 号、i2c 设备、media、工具可用性、模块、dmesg、DT |
| probe_camera2.sh | 脚本 | DT 属性、sysfs 模块、v4l2-ctl --list-devices、media-ctl 拓扑、进程打开的视频节点 fd |
| probe_camera3.sh | 脚本 | sc2356 DT 字符串属性、window_stat、media 拓扑实体、库目录 |
| probe_camera4.sh | 脚本 | media0/media2 实体→节点、libjsapi_export_core.so 符号与字符串、runtime PM |
| probe_camera5.sh | 脚本 | runCapFrame、CaptureFrame 元数据/哈希/字符串、gc05a2 DT facing |
| probe_camera6.sh | 脚本 | CaptureFrame 与 libjsapi 共享内存/桥接相关字符串检索（输出见 out6，已脱敏） |
| probe_camera7.sh | 脚本 | CaptureFrame 已映射库、字符串中 IPC/共享资源线索 |
| out1_v4l_sysfs.txt | 实测输出 | probe_camera.sh 原始 stdout |
| out2_media_dt_fd.txt | 实测输出 | probe_camera2.sh 原始 stdout |
| out3_dt_entities_libdir.txt | 实测输出 | probe_camera3.sh 原始 stdout |
| out4_entities_libstrings.txt | 实测输出 | probe_camera4.sh 原始 stdout（已删 1 行厂商构建路径） |
| out5_captureframe_sensor.txt | 实测输出 | probe_camera5.sh 原始 stdout |
| out6_lib_strings_sanitized.txt | 脱敏摘录 | probe_camera6.sh 输出摘录（删 1 行厂商构建路径） |
| out7_captureframe_libs_ipc.txt | 实测输出 | probe_camera7.sh 原始 stdout |
| manifest.json | 索引 | E-<sha256[:12]> → sha256 → 文件 → 描述 |

## 脱敏与局限
- 本目录不含设备 SN、密钥、本机绝对路径、厂商构建路径；`out4` 与 `out6` 已做行级过滤。
- 所有命令均为读取（ls/cat/readlink/media-ctl -p/v4l2-ctl --list-devices/strings/nm/ps/fd 列表）；未执行写设备或开流操作，因此“运行证据”仅覆盖静态运行态，不覆盖出帧。
