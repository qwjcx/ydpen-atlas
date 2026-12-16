# L3-06 音频前端 · 证据包（rubric B / 深度 II / SNAP-2026-12-15）

本目录是 `docs/L3-06-音频前端.md` 的 Tier 1 公开脱敏证据包。所有 `out*` 文件与 `raw/` 均由只读操作产生；固件二进制本体**不**收录，仅保留元数据、哈希、符号名与脱敏字符串摘录。

## 1. 目录与文件

| 文件 | 说明 |
|---|---|
| out1_audio_inventory.tsv | inventory.json 中按音频正则命中的 689 项（585 文件 + 104 链接）：type/size/mode/sha256/path/link_target |
| out2_elf_metadata.tsv | 服务器扫描：74 个音频路径 ELF 的 size/sha256/machine/etype/soname/needed/dynsym 计数（附 inventory 哈希一致性） |
| out3_reverse_deps.tsv | 59 个音频 SONAME 的反向依赖（按 DT_NEEDED 精确匹配 soname，路径去重） |
| out4_exports_summary.tsv | 本地解析的 69 个 ELF（62 个唯一 sha256，含插件别名副本）：导出/导入计数、weak 计数、NEEDED |
| out5_version_strings.txt | 69 个 ELF 的版本/版权相关字符串（构建路径已脱敏） |
| out6_key_strings.txt | 69 个 ELF 的音频相关关键字符串（限 160 条/文件；已脱敏） |
| out7_needed_graph.tsv | 74 个音频路径 ELF 的 NEEDED 音频子图 |
| out8_needed_detail.txt | 13 个关键二进制的完整 NEEDED 与 dynsym 计数 |
| out9_exports_groups.txt | libasound 导出按 snd_* 前缀分组计数；厂商小库全量导出；编解码库导出概览 |
| out10_import_usage.txt | 按导入符号看“谁调用谁”（snd_pcm_open/readi/writei、avcodec_*、opus_*、speex_*、FLAC__、mad_、rockaa_* 等） |
| out11_asound_custom_strings.txt | 定制 libasound 的 ALSA_LIB_* 等字符串 + speexrate 插件字符串 |
| out12_pen_runtime_maps.txt | 只读笔探针：SoundPlayer(343)/SoundRecord(780) 的 /proc/<pid>/maps 音频库、/proc/asound/pcm、三路 PCM status |
| out12b_pen_ps.txt | 只读笔探针：ps 中音频守护进程链 |
| out13_key_exports.txt | 关键库导出分组明细（speex/opus/FLAC/sndfile/mad/mpg123/LAME/sox/avcodec/avformat/swr/avutil/rockaa） |
| out14_audio_elf_list.txt | 74 个音频路径 ELF 清单（size/sha256/soname/是否本地解析） |
| raw/elfscan_all.tsv | 服务器端全树 1069 个 ELF 的 NEEDED/dynsym 计数（out2/out3/out7 的底表） |
| raw/audio_exports.json | 服务器端 74 个音频路径 ELF 的定义导出/导入/NEEDED 原样 JSON |
| exports/*.exports.tsv | 62 个唯一 sha256 的 ELF 的**完整定义导出表**：bind, type, shndx, value, size, name（69 个本地解析文件按内容去重，插件别名副本不重复登记；每库一文件） |
| *.py / probe_pen.sh | 采集/加工脚本（可重放；见 §2） |

## 2. 重放步骤

工具：Windows Python 3.14.6（本地）、服务器 Python 3.12.3（Linux 6.8）；只读访问服务器 erofs 解包树 `rootfs_x` 与笔。

1. **全树 ELF 扫描（服务器）**：`elfscan_server.py` 在服务器上以只读方式遍历 rootfs_x（读 ELF 头、SHT_DYNSYM、.dynamic）。用法：`python3 elfscan_server.py <rootfs_x 根目录>`（或设环境变量 `L306_ROOT`）；输出 `/tmp/l306_elfscan.tsv` 与 `/tmp/l306_audio_exports.json`；拷回为 `raw/elfscan_all.tsv`、`raw/audio_exports.json`。
2. **取回二进制到临时目录 `_work/`（不随仓库分发）**：usr/lib 下各音频相关 .so、`usr/lib/alsa-lib/` 整个目录、oem output 的 SoundPlayer/SoundRecord + 9 个 libs（ytts、youdao_afe_lim、youdao_player_lim、yddal_common_soundplayer、yddal_common_soundrecord、yddal_common_videoplayer、yddal_adapter、yddal_adapter_core、yddal_business_core，以及 libbf、libfspTst），另加 libydhal_devices.so、libyddal_base.so、usr/bin/hal-audio。清单与哈希以 out4/out14 与 inventory.json 为准。
3. **本地加工**（脚本从本目录运行，读取 `../../inventory.json` 与 `_work/`）：
   - `python scan_inventory.py` → out1_audio_inventory.tsv
   - `python build_outputs.py` → out2、out3、out4、exports/
   - `python extract_strings.py` → out5、out6（after redact）
   - `python dump_needed.py` → out8；`python summarize_exports.py` → out9；`python import_usage.py` → out10；`python asound_strings.py` → out11；`python key_exports.py` → out13；`python list_audio_elfs.py` → out14
   - 辅助：`dump_imports.py`、`dump_imports2.py`、`probe_extra.py`、`print_sets.py`、`query_inv2.py`
4. **运行态只读探针（笔）**：`probe_pen.sh` 经 stdin 交给笔上的 `sh -s` 执行（不内联引号/管道到 ssh 参数），只读 /proc；输出保存为 out12。out12b 为同法 ps 探针。

## 3. 脱敏与限制

- 已脱敏：无完整 SN、无密钥、无本机绝对路径、无内网 IP、无固件构建机路径。`extract_strings.py` 与 `asound_strings.py` 在写盘前用正则把构建机/主机路径替换为 `<build-path>`/`<server-path>`，并自检 residual=0。
- 脚本中的服务器/笔连接参数不在证据包内（仅在本会话命令中使用）；`probe_pen.sh` 本身只含设备侧只读命令。
- 限制：只做静态 ELF/dynsym/NEEDED/字符串与只读运行时 maps；未调用任何音频库 API，未做解码/重采样/限幅/波束成形实验（深度 II 的原因，见卡 §2.3、§11）。
- 版本：`FFmpeg version 4.4.1`、`reference libFLAC 1.3.3 20190804`、`libopus 1.3.1`、`libsndfile-1.0.31`、`MPEG Audio Decoder 0.15.1 (beta)`、Speex `1.2.0`、libasound `1.2.4` 均取自 out5/out11 的二进制内嵌字符串。
