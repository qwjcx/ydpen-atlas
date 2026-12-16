# L6-02 Transformer NMT · 证据包

- bucket: L6-02（Transformer NMT，rubric D）
- snapshot: SNAP-2026-12-15
- tier: Tier 1 公开脱敏摘录（全部 recorded；不含模型权重、固件镜像、密钥、序列号）
- 采集对象：服务器解包树 rootfs_x（`oem/YoudaoDictPen/output/nmt/` 与 `output/libs/`）只读；笔上 `/oem/.../nmt` 与 `/userdata`、`/userdisk`、`/mnt` 只读核对。
- 采集工具版本（服务器）：Python 3.12.3、GNU readelf 2.42、GNU coreutils md5sum 9.4；主机 uname 6.8.0-151-generic x86_64（解包树为 aarch64 目标文件）。

## 文件

| 文件 | 内容 |
|---|---|
| 01_inventory.txt | 29 条目（nmt 27 文件 + 2 库）：相对路径/类型/字节/权限/sha256；子目录计数与字节合计 |
| 02_config_and_text.txt | c2e model.cfg 全键、20 行 checklist 全文、bpe_exclude.voc、e2c checklist、e2c 无 cfg、lang_resource 14 文件字节与首部预览、llmModel 边界 |
| 03_headers.txt | 关键文件前 64 B hex/ascii、magic 与 tag 偏移、YBB 容器对比、payload 熵抽样 |
| 04_vocab_structure.json | en.vocab.bin / truecase.vocab.bin / cnen.codec.bin 的偏移表与样本 token |
| 05_md5_checklist.txt | 服务器解包树与笔上 `/oem` 的 md5sum -c 输出（c2e 20/20 OK；e2c 2/2 OK） |
| 06_libs_symbols_strings.txt | libmini-nmt.so / libyddal_base_nmt.so 的 NEEDED、SONAME、dynsym、关键字符串、反向 NEEDED；已去构建绝对路径 |
| 07_live_pen.txt | 笔上只读探针：挂载、/userdata 顶层、nmt 类文件查找、/oem nmt 文件大小、映射三库的进程 |
| scripts/ | 生成上述文件的脚本（gen_vocab_json.py、gen_config_text.sh、gen_headers.py、gen_libs.sh、gen_md5_server.sh、gen_md5_pen.sh、gen_live_pen.sh） |

## 复现（占位符已脱敏）

```sh
# 先导出解包树路径：export ROOTFS_X=<rootfs_x 解包目录>
# 服务器：解包树只读
python3 -s < scripts/gen_vocab_json.py
# 实际命令经 ssh 标准输入执行，示例：
# Get-Content -Raw scripts/gen_headers.py | ssh -i <KEY> -p <PORT> <USER>@<SERVER> "sudo python3 -s"

# 笔：只读，脚本走 stdin（勿把管道/引号内联进 ssh 参数）
# Get-Content -Raw scripts/gen_md5_pen.sh | ssh -i <KEY> -p 2222 root@<pen-ip> "sh -s"
```

## 口径与限制

- 哈希以 SNAP-2026-12-15 的 `inventory.json`（rootfs_x erofs 解包树）为准；本轮另在服务器解包树与笔上重跑 md5 checklist，两者全部 OK。
- YBB 容器（`\x88YBB` + 类型标签串）的偏移表可解析并得到词表条目数；权重 payload（c2e model-*.bin、e2c model.bin/model.dat）未解码为张量，张量名/形状/量化位宽未知。
- 调用链只据 ELF NEEDED/导入导出与字符串证据；没有运行翻译推理，没有输入输出样例。
- 未执行任何写设备操作；笔上 `/userdata`、`/userdisk`、`/mnt` 未发现 nmt 模型（仅有既有 4 个探针脚本在 `/userdata/local/tmp`）。
- 本包不含任何本机绝对路径、设备 IP、完整 SN、密钥/凭据值或构建路径；源码内若出现构建路径一律剔除。
