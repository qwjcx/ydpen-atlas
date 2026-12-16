# L6-04 TTS · 证据包

- bucket: L6-04 TTS（rubric D）
- snapshot: SNAP-2026-12-15
- tier: Tier 1 公开脱敏摘录（全部 recorded/replay；不含模型权重、固件镜像、密钥、序列号）
- 采集对象（只读）：服务器解包树 `rootfs_x/oem/YoudaoDictPen/output/tts/`（101 文件）与 `output/libs/libytts.so`；笔上 `/oem/YoudaoDictPen/output/tts`、`/userdisk/uresource/localdict/tts.bin`、`/proc/343`（SoundPlayer）。
- 采集工具（服务器）：Python 3.12.3、GNU strings 2.42、GNU coreutils 9.4、uname 6.8.0-151-generic（解包树为 aarch64 目标文件）；客户端 PowerShell + OpenSSH，脚本一律经 stdin 传入只读执行。
- 采集时间：2026-12-16（设备时钟 07:11 CST 起）。

## 文件

| 文件 | 内容 |
|---|---|
| 01_inventory.tsv | 101 文件相对路径/字节/sha256（相对 `tts/`） |
| 01_inventory_summary.txt | 类别计数/字节、音色分组小计、重复 sha256 组 |
| 02_rknn_specs.json | 30 个 .rknn 的张量规格（名称/形状/dtype/layout/is_output）、quant_tab qtype、编译器版本、文件 sha256 |
| 03_conf_json.txt | conf.json 全文（8,647 B）与 sha256 |
| 04_formats_and_headers.txt | 关键文件头部 hexdump、mecab/matrix/char.bin 字段、文本行数、小文本样例、自定义表头与解释 |
| 05_npz_structure.json | 6 个 .npz 的全部 230 个 npy 成员（名称/形状/descr/fortran/字节） |
| 06_cipher_tables.txt | tts.bin（127 B）XOR 0x41 解码；patch.txt.bin（968 B）XOR 0x41 解码 |
| 07_ytts_strings.txt | libytts.so 关键字符串（配置键、模型名、rknn API、端点；构建路径已删） |
| 08_live_probe.txt | 笔上只读探针：tts.bin、conf.json md5/sha、/proc/343 maps 与 fd、进程、pkg 目录 |
| 09_scan_raw.json | 全量扫描原始 JSON（101 文件哈希、30 rknn attrs 解析、头部、npz、文本首部） |
| scripts/ | 采集与解析脚本（只读；解包根经 ROOTFS_X 环境变量传入，无主机/本机绝对路径） |

## 复现（占位符已脱敏）

```sh
# 远端先导出解包根：export ROOTFS_X=<rootfs_x 解包目录>
# 服务器解包树只读（脚本经 stdin 执行；不要内联管道或引号）
python3 - < scripts/rem_scan.py            # 101 文件 sha256 + rknn attrs + npz + 头部
sh -s < scripts/rem_headers.sh              # 头 hexdump、文本行数、样例
sh -s < scripts/rem_ytts_strings.sh         # libytts 路径/配置/端点字符串
sh -s < scripts/rem_ytts_strings2.sh
sh -s < scripts/rem_ytts_strings3.sh
python3 - < scripts/rem_patch_decode.py     # patch.txt.bin XOR 0x41 解码
# 笔：只读
sh -s < scripts/live_probe1.sh
sh -s < scripts/live_probe2.sh
```

## 口径与限制

- 哈希以 SNAP-2026-12-15 的 `inventory.json` 为准；本轮在服务器解包树重算 101/101 全部一致（0 不一致）。
- 目录口径：`oem/YoudaoDictPen/output/tts/` = 101 文件 = 30 `.rknn`（6 音色 × 5）+ 69 `Fontsyd/model/frontend/` 文件 + `conf.json` + `ko_youxiaoshan/file`，合计 424,073,714 B。
- 仅静态解剖 + 只读运行态；未运行 TTS 推理，无输入输出样例；量化位宽仅据 attrs.quant_tab 与文件名推断。
- 模型权重本体不入公开包（仅元数据、头部字节与 sha256）；tts.bin/patch.txt.bin 只保留解码后的音素表样例。
- 主机名、密钥/登录路径、内网 IP、构建绝对路径均已去除。