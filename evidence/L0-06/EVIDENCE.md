# EVIDENCE — L0-06 音频

## 采集条件
- snapshot：SNAP-2026-12-15；设备运行态（Linux 5.10.160 #6 SMP aarch64；DT model = Rockchip RK3562 ORANGE LP4 V10 Board；get_pcba_version = RK3562_Orange_V0）。
- 方式：root 只读 SSH（端口 2222）依次执行 `probe_audio.sh` … `probe_audio9.sh`（管道 `sh -s`）；仅 ls/cat/od/ps/grep/amixer -c 0 contents/aplay -l 等读取操作，未写设备、未开关流、未做放音/录音实验、未调用 miniapp API。
- 复现：`Get-Content -Raw probe_audioN.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s"`（cwd = evidence/L0-06；需 root）。多数脚本尾命令返回非 0（grep/head 无命中或末条命令），捕获的输出已完整入库。
- 采集时刻（设备时钟）：out1–out8 为 2026-12-16 00:38–01:07 CST（uptime 2:15–2:45）；out11 为 01:05 左右 CST；out9/out10 为离线复算（SNAP-2026-12-15 快照文件）。
- 静态输入：`fw_dump/rootfs.tar` 内 `./etc`、`./oem/YoudaoDictPen/output`、`./proc/asound`（procfs 占位 0 字节）；服务器 rootfs_x（system_a erofs 解包树）的 `usr/`（该 tar 不含 usr/）。服务器文件以 base64 原字节复制到临时目录后参与哈希复算。

## 证据文件索引
| 文件 | 类型 | 说明 |
|---|---|---|
| probe_audio.sh | 脚本 | /proc/asound、/dev/snd、/sys/class/sound、platform 设备/驱动、模块、工具、dmesg 过滤、/etc/asound.conf、asound.state、hal 配置头、/dev/shm |
| probe_audio2.sh | 脚本 | aplay/arecord -l、amixer scontrols/contents、ps、pcm hw_params/status、DT 音频节点、platform 绑定、debugfs asoc |
| probe_audio3.sh | 脚本 | SoundPlayer(343)/SoundRecord(780) 的 fd/maps/线程、debugfs asoc 明细、DT dai-link/rk817-codec/pdm |
| probe_audio4.sh | 脚本 | 板型、运行态文件 md5、vqefiles、pcm info、amixer 全量、DAPM、日志筛选 |
| probe_audio5.sh | 脚本 | 两个守护进程完整 environ、get_pcba_version、日志中原句筛选、守护进程链 |
| probe_audio6.sh | 脚本 | DT 数值属性（od）、sound/codec/sai/pdm sysfs 目录、模块参数、gpio |
| probe_audio7.sh | 脚本 | dai-link 子节点 phandle、模块参数值、asound sha256、amixer numid 计数、DAPM bias |
| probe_audio8.sh | 脚本 | 两个守护进程 maps 中 ALSA/HAL 组件、日志 open/close 行、内存/线程 |
| probe_audio9.sh | 脚本 | /etc/profile.d/bootenv.sh、S01systeminit/S22-app-launcher 的 Sound 启动行 |
| out1_alsa_proc_sys.txt | 实测输出 | 1 卡 / 3 PCM / /dev/snd / sysfs / platform / 模块 / dmesg 过滤（本机 ring 已无启动段）/ asound.conf / 头 |
| out2_proc_dt_mixer.txt | 实测输出 | aplay/arecord、amixer 控件的枚举、ps、hw_params、DT 顶层节点与平台绑定 |
| out3_proc_fd_maps_dt.txt | 实测输出 | 进程 fd、映射库、线程、debugfs asoc、DT dai-link/rk817-codec/pdm |
| out4_board_mixer_pcminfo.txt | 实测输出 | 板型/兼容串、md5、vqefiles、pcm info、amixer 全量 49 控件、DAPM、日志摘录 |
| out5_logs_env.txt | 实测输出 | 两个进程完整 environ（含 ALSA_LIB_*）、日志头与 Audio open 行 |
| out6_dt_values_sysfs.txt | 实测输出 | DT 数值（hp/spk volume、延时、mclk）、sysfs 目录、模块参数、gpio |
| out7_dailink_params_hash.txt | 实测输出 | dai-link 的 cpu/codec sound-dai phandle、模块参数值、asound sha256、控件数 |
| out8_maps_logs.txt | 实测输出 | 映射库中的 libasound/libydhal、SoundRecord open/close、SoundPlayer ubus 调用行 |
| out9_static_analysis.txt | 加工输出 | 从快照离线复算：sha256/ELF、asound.conf、asound.state、runSound* 原文、hal 配置 Orange 条目、lim 配置十六进制、字符串摘录、限幅库 API、JSSoundPlayerProxy 21 成员 |
| out10_dmesg_audio_snapshot.txt | 摘录 | fw_dump/meta/dmesg.txt 音频相关 9 行（带原行号） |
| out11_bootenv_init.txt | 实测输出 | bootenv.sh 原文、S01systeminit:584 与 S22-app-launcher:4 启动行及上下文 |
| elfutil.py | 脚本 | 最小 ELF64 解析（dynsym/NEEDED/soname）+ 字符串，供 out9 复算 |
| make_static_report.py | 脚本 | out9 生成器（读 TEMP/l006_extract、TEMP/l006_srv；见下） |
| extract_dmesg.py | 脚本 | out10 生成器（读 fw_dump/meta/dmesg.txt） |
| hexdumps.py | 脚本 | 三个 bin 配置的十六进制打印（从 rootfs.tar 解出的 configs） |
| plain_strings.py / grep_text.py | 脚本 | 字符串/文本过滤小工具 |
| EVIDENCE.md | 文档 | 本文件 |
| manifest.json | 索引 | E-<sha256[:12]> → sha256 → 文件 → 描述 |

## 离线复算的输入准备（不随仓库分发固件/二进制）
1. `tar -xf fw_dump/rootfs.tar -C "$TEMP/l006_extract" ./etc/asound.conf ./etc/asound.state ./etc/miniapp/jsapis/libjsapi_export_core.so ./oem/YoudaoDictPen/output/SoundPlayer ./oem/YoudaoDictPen/output/SoundRecord ./oem/YoudaoDictPen/output/configs/... ./oem/YoudaoDictPen/output/libs/libyddal_common_sound*.so ./oem/YoudaoDictPen/output/libs/libyoudao_*_lim.so`（以及 libyddal_* 若干）。
2. 服务器 rootfs_x 的 usr 文件以 `sudo base64 -w0 <server-rootfs>/usr/<path>` 取回，按 `usr_lib_libasound.so.2.0.0`（路径 / 换 _）命名放入 `$TEMP/l006_srv`：runSoundPlayer、runSoundRecord、configs/youdao_hal_audio_config.json、libasound.so.2.0.0、librockaa.so、alsa-lib/libasound_module_pcm_rockaa.so、alsa-lib/libasound_module_rate_speexrate.so、vqefiles/rkaudio_effect_eqdrc_48000hz_2ch.bin、libydhal_{comm,devices,base,logging}.so。
3. `python make_static_report.py out9_static_analysis.txt`。

## 脱敏与局限
- 已对全部输出做行级替换：设备 hostname → `<pen-host>`；sysconfig-manager 的全量 SN → `MEB0...`；不含设备 IP、密钥、本机绝对路径、厂商构建路径、MAC。
- 原始日志只在 out4/out5/out8 引用 hal-audio、ALSA、ubus、SoundPlayer/SoundRecord 自身行；未收录识别文本、用户内容。
- 只读运行态，未放音/未录音/未切通路：音频输出声压、麦克风灵敏度、实际采样格式/速率与 DRC 效果未验证。
