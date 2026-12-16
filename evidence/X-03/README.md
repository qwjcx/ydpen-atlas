# X-03 资源与本地化 — 证据包（Tier 1，公开脱敏）

对象：词典笔资源面与本地化：`/userdisk/uresource`（localdict + localsound）、`/oem` 只读资源区（模型/字体/小程序预设包/音频服务二进制）、系统时区与 locale、资源下载更新链（ResourceManager）。
快照：SNAP-2026-12-15；对应卡片：`docs/X-03-资源与本地化.md`（rubric D，depth II）。

## 1. 原料、口径与边界

- 静态原料：`inventory.json`（rootfs_x，4035 文件 / 1114 链接 / 2,308,723,547 B）+ 服务器 `rootfs_x` 只读 `strings`/`readelf`/`grep` 探针（2026-12-16）。
- 运行原料：`/userdisk` 在 system_a 快照之外；2026-12-16 设备只读 SSH 探针（`date -u` 09:08–09:11Z）：find/stat/sha256sum/od/ps/df，无写入、无进程启停。
- 全量哈希：`out/uresource_manifest.tsv` 收录 `/userdisk/uresource` 288 个普通文件的路径/字节/mtime/权限/属主/sha256（3,907,283,267 B，去重 279 哈希）。
- 格式验证：19 个语音 `.dat` 逐个取 160 B 头（`out/voice_dat_headers.json`）；2 个 254–260 B 小 patch 全量十六进制（`out/voice_small_hex.txt`）+ 60,119 B `dictpen-soundeffect-dict-voiceV2.dat` 在分析机离线按 L6-07 的 XOR+zlib 算法解码（`out/voice_dat_samples.json`）。
- 字体与包索引：`out/fonts.xml`、`out/local_packages.json` 为服务器只读原字节下载（sha256 与 inventory 对账见 `out/static_resource_index.json`）；`out/fonts.xml` 引用一致性由 `build_evidence.py` 复算。
- 不采内容：`test.json` 只记字节/条数/键统计（不发布原文与译文）；`test*.mp3`、`5add8.pcm` 只登记名/大小/哈希/头部样本；音频未播放。
- `ResourceManager.log` 仅在设备上过滤读取，未落公开文件：其中含设备 SN/MAC 的原始行不进入本证据包；卡片只引启动/状态机/结论行。
- 无私有 vault 原始件；本桶公开产物均为 Tier 1（recorded 探针 + 可 replay 脚本）。

## 2. 产物与别名（详见 manifest.json）

| 别名 | 文件 | 模式 | 内容 |
|---|---|---|---|
| X-03#1 | out/uresource_manifest.tsv | recorded | `/userdisk/uresource` 288 文件全量清单（字节/mtime/权限/属主/sha256） |
| X-03#2 | out/uresource_summary.json | recorded | 分类/字节/扩展名/时间分布/去重哈希/明细拆分（语音 dat、MP3、PCM、test.json） |
| X-03#3 | out/static_resource_index.json | recorded | rootfs_x 资源域 316 项清单（305 文件 + 11 软链）与哈希、fonts/local_packages 对账 |
| X-03#4 | out/voice_dat_headers.json | recorded | 19 个语音 `.dat` 头 160 B 解析（magic/id/名/flag/D/cfg） |
| X-03#5 | out/voice_dat_samples.json | recorded | 语音 dat 解码样例：2 个 patch 的 datVersion+空记录；soundeffect 的 datVersion+base64 RIFF/WAVE 头 |
| X-03#6 | out/headers_live.txt | recorded | 设备只读头探针输出（日期/df/voice dat 头/MP3 头/PCM/样例统计/进程/zoneinfo） |
| X-03#7 | out/server_detail.txt | recorded | rootfs_x 只读：ResourceManager 关键串、加载者串、run* 包装器、init 引用、目录计数、locale/tz |
| X-03#8 | out/server_fonts.txt | recorded | fonts.xml 全文、LICENSE/OFL 头、local_packages 统计 |
| X-03#9 | out/fonts.xml | recorded | 字体索引原字节（6,459 B，sha256 与 inventory 一致） |
| X-03#10 | out/local_packages.json | recorded | 预设包索引原字节（8,594 B，33 条） |
| X-03#11 | out/voice_small_hex.txt | recorded | collins/multiPhone 两个小 voice patch 全量十六进制（260/254 B） |
| X-03#12–#27、#32 | probe_*.sh | replay | 设备/服务器只读探针脚本（清单见 manifest） |
| X-03#31 | out/live_extra.txt | recorded | 设备只读补充：.cache 缺失、/uresource 空目录非挂载、/userdisk/resource 缺失、时区文件 |
| X-03#33 | out/logs_live.txt | recorded | ResourceManager 启动/状态/退出日志与 SoundPlayer/SoundRecord 头（SN/MAC 行整行剔除） |
| X-03#34 | out/server_loaders.txt | recorded | libfalcon 字体与 local_packages 加载串 |
| X-03#35 | out/server_jsapi.txt | recorded | JSAPI Resource/Sound 代理与 NEEDED 串 |
| X-03#28 | build_evidence.py | replay | 由 inventory + 探针输出生成 #2–#5（__file__ 相对路径） |
| X-03#29 | make_manifest.py | replay | 生成本 manifest（E 编号 = sha256[:12]） |

## 3. 复现

```sh
# 设备（只读）
ssh -p 2222 root@<pen-ip> 'sh -s' < evidence/X-03/probe_02_manifest.sh > out/uresource_manifest.tsv
ssh -p 2222 root@<pen-ip> 'sh -s' < evidence/X-03/probe_03_headers.sh > out/headers_live.txt
# 服务器（只读 rootfs_x）
ssh ydpen@<srv> 'sh -s' < evidence/X-03/probe_server_01_detail.sh > out/server_detail.txt
# 派生
python3 evidence/X-03/build_evidence.py
```

## 4. 限制

- 运行态探针为 2026-12-16 单次观测；`/userdisk/uresource` 不在快照内，无法与 SNAP-2026-12-15 逐字节对齐。
- 仅解码 3 个 `.dat` 样本（2 个空 patch、1 个单条音效），其余 16 个语音包与全部 localdict 大包未逐块解码（localdict 4 样本见 L6-07）。
- 未执行资源下载/更新（设备无测试包、无写入）；ResourceManager 端点/字段为静态串 + 一次启动日志记录。
- 未反编译 JS 字节码；i18n/主题/字体名结论引用既有 L5/L4 卡与 numbers.json，本卡只做资源域汇总。