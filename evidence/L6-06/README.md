# L6-06 vhuman 证据包（Tier 1 公开脱敏摘录）

- 桶：L6-06 vhuman（rubric D 模型/数据；Wave W7）。
- 快照：SNAP-2026-12-15（rootfs_x 解包树 + inventory.json）。探针为只读补采（笔上 /proc、md5、目录；日志未见 vhuman）。
- 内容：仅文本/JSON 摘录。**不含**模型权重、.rknn/.npz 原始文件、.so 二进制、密钥、完整 SN、内网 IP、本机路径、构建绝对路径。
- 脱敏：设备地址/主机以占位符描述；脚本不出现本机盘符（路径由 __dirname / 环境变量推导）。

## 文件
- `01_inventory.txt`：7 文件清单、sha256、md5 三方交叉、重复投放（cnnblock=asr）、相关库哈希。
- `02_conf_json.txt`：conf.json 全文与字段口径。
- `03_rknn_specs.json`：vhuman_96x96_fp16.rknn 头字段、编译器版本、attrs/quant_tab、尾部图 JSON 字段。
- `04_npz_model_weight.txt`：model-weight-hash.npz 容器/张量统计、与 asr NPZ 的 payload 比对、文件名混淆观察。
- `05_npz_frames.txt`：frames_weight_h256_w256.npz 75 组 coords/frames 规格与样本统计。
- `06_cnnblock_and_tmp.txt`：ncnn 图、与 asr 同哈希、scaling_frequency.sh.tmp 概况。
- `07_strings_and_callchain.txt`：两库关键字符串、JSProxyVHuman 符号、静态调用链与应用层可达性扫描。
- `08_live_probe.txt`：笔上只读探针记录。
- `scripts/remote_scan.sh`：服务器解包树只读采集（环境变量 ROOTFS_X 指向 rootfs_x）。
- `scripts/pad_probe.sh`：笔上只读探针（md5、/proc maps、/userdisk、日志关键字计数）。
- `scripts/build_manifest.py`：本包 manifest 生成（__dirname 相对路径、sha256 前 12 位为 E ID）。

## 复现要点
1. 解包树：`ROOTFS_X=<rootfs_x> sh scripts/remote_scan.sh`（需只读访问）。
2. 设备：只读 ssh 将 `scripts/pad_probe.sh` 经 stdin 交给 `sh -s`（地址/端口以占位符表示，不入库）。
3. 本地：`python3 scripts/build_manifest.py` 重新生成 `manifest.json`（E ID = E-<sha256前12位>）。

## 工具与口径
- 服务器 python3（无 numpy）：zipfile + struct + ast 手写解析 .npy 头；纯 Python 统计 uint8/int64。
- sha256 主锚；md5 仅作服务器/设备交叉核对。
- 所有证据条目 `replay` 标注见 manifest：`recorded` 为采集记录，脚本可重放。

## 局限
- 未执行 vhuman 推理或调用任意引擎 API；无音频→转写、音频+图像→帧的输入输出样例。
- 未解密/未解码权重数值；混淆文件名到原始张量名与 scale 的映射未验证。
- 设备日志当前无 vhuman 命中；不能据此推断历史上从未启用。
