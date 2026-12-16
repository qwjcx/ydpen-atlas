# L6-03 ASR 证据包（Tier 1 公开脱敏摘录）

- bucket: L6-03（ASR，rubric D 模型/数据）
- snapshot: SNAP-2026-12-15
- 采集对象：rootfs_x 解包树 `oem/YoudaoDictPen/output/asr/`（7 文件）、`output/libs/libyasr2.so`、`output/SoundRecord`、`output/configs/speechasr/speechasr.json`；39 个预设 .amr；笔上只读 `/oem`、`/userdata`、`/userdisk` 与 `SoundRecord.log`（仅 loader 生命周期行，不含用户语音/转写内容）。
- 公开边界：不含模型权重本体、固件镜像、完整 SN、设备 IP、本机绝对路径、构建路径。`speechasr.json` 只保留字段名，值全部脱敏（`03_speechasr_redacted.txt`）。`02_conf.json` 为模型配置原文，不含凭据。

## 文件

| 文件 | 说明 | 类型 |
|---|---|---|
| 01_inventory.txt | inventory.json 基线：asr/ 7 文件 + 相关 4 文件的 bytes/mode/sha256 | recorded |
| 02_conf.json | output/asr/conf.json 原文（2302 B） | recorded |
| 03_speechasr_redacted.txt | speechasr.json 的字段名（值脱敏） | recorded |
| 04_headers.txt | 4gram/onnx/npz/ncnn_bin 前 128 B hexdump + model.param 原文 | recorded |
| 05_npz_structure.json | model-weight.npz 全部 293 个 .npy 条目（name/dtype/shape/size）与汇总 | recorded |
| 06_onnx_graph.json | cnn.onnx 的 protobuf 解析（opset/输入输出/4 initializer/4 node/属性） | recorded |
| 07_ncnn_model.json | cnnblock/model.model 布局、与 ONNX initializer 的字节匹配、浮点统计 | recorded |
| 08_kenlm_header.txt | 4gram.bin 的 KenLM magic/头字段/计数/哈希段观察 | recorded |
| 09_words_txt.txt | words.txt 行数、id 连续性、特殊 token、首尾样本 | recorded |
| 10_libyasr2_strings.txt | libyasr2.so 的 NEEDED/dynsym(ydasroffline) 与脱敏后的配置/加载字符串 | recorded |
| 11_soundrecord_probe.txt | SoundRecord 的 NEEDED、导入的 12 个 yasr 符号、相关字符串 | recorded |
| 12_live_pen.txt | 笔上只读：目录/哈希/libyasr2 映射/SoundRecord.log loader 行/已安装树查找 | recorded |
| 13_amr_scan_summary.json | 39 个预设 .amr 的 ZIP 条目 ASR 模型/标记扫描汇总 | recorded |
| scripts/*.py,*.sh | 采集与解析脚本（replay；用环境变量传路径） | replay |
| README.md | 本说明 | recorded |

## 复现

脚本不含本机盘符路径、设备 IP 或密钥路径，全部通过环境变量取路径：

1. `gen_inventory.py`（本地，读取仓库 inventory.json）：
   `INVENTORY=<path>/inventory.json OUT=<out>/01_inventory.txt python3 scripts/gen_inventory.py`
2. `probe_asr_static.py`（服务器，读 rootfs_x 解包树）：
   `ROOTFS_X=<unpacked rootfs_x> OUT_DIR=<outdir> python3 scripts/probe_asr_static.py`
   产出 02–09。
3. `probe_elf_strings.sh`（服务器）：
   `ROOTFS_X=<unpacked rootfs_x> OUT_DIR=<outdir> sh scripts/probe_elf_strings.sh`
   产出 10–11；输出已剔除构建源码路径。
4. `scan_amr.py`（服务器）：
   `ROOTFS_X=<unpacked rootfs_x> OUT_DIR=<outdir> python3 scripts/scan_amr.py`
   产出 13。
5. `live_pen.sh`（笔上只读；stdin 方式）：
   `ssh -i "$SSH_KEY" -p "$PEN_PORT" root@"$PEN_HOST" 'sh -s' < scripts/live_pen.sh`
   产出 12；写入仅用本地重定向。仅执行 ls/stat/md5sum/ps/grep/find。
6. `gen_manifest.py`：扫描本目录文件，按 `E-<sha256[:12]>` 生成 manifest.json（不收录 manifest 自身）。

## 口径与限制

- 仅静态解析（II）：NPZ 只读 .npy 头（不解码数组元素统计），ONNX 用自写 protobuf 解析，KenLM 只读头与哈希段（计数/哈希段语义为按 KenLM 格式族的推断，未用 kenlm 加载器验证）。
- 运行面：记录到 SoundRecord.log 中一次 InitASR 加载链（LoadConf → InitASREngine → cnnblock → 4gram → decode_thread_func）与 5 行 `wenet input finished`、ASRStart×2/ASREnd×10 计数；未做受控输入/输出样例，不能据此给转写质量或时序结论。
- `cnnblock/model.model` 的 4 B 对齐填充位于 Conv_0 与 Conv_2 之间；与 ONNX 的 byte 匹配证明权重同源（见 07）。
- 39 个 .amr 未发现 ASR 模型文件（.npz/.onnx/.fst/4gram/model.model）；部分 JS 字节码含 asr/ASR 原子，34 个包的 .so 含构建期 speechasr 路径串（已按脱敏剔除，不计为运行时配置引用）。
- 笔上 `/userdata/local/tmp/find_asr.sh`、`deep_asr.sh` 为项目既有探针，不属于本包产出。
