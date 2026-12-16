# L6-08 configs 与推理调用链 · 证据包 README

- 桶：L6-08（rubric D · 模型/数据）｜快照 SNAP-2026-12-15｜owner w8
- 范围：7 个模型的配置路径/字段、配置→加载库→引擎→rknn/rknnrt 的引用链、运行进程与线程/共享内存要点。
- 方式：服务器 `rootfs_x` 只读 + 笔上只读 `/proc` 采样 + 交叉引用 L0-01/L3-03/L3-04/L4-07/L6-01..07。
- 未执行任何推理；未修改设备状态；未调用引擎 API。深度按 SPEC §2.2/§2.1 取 II。

## 文件

| 文件 | 内容 |
|---|---|
| `01_config_inventory.tsv` | 26 个配置/数据入口：路径、字节、sha256、引用者、要点 |
| `02_config_contents.txt` | 配置原文（sha256 表、miniapp 资源、zlog×4、yd_dbus_session、poemrecite/speechasr（凭据已 [REDACTED]）、rk3562.cfg、两份 model.cfg、3 份 .bin 前 192 B hex、asr/tts/vhuman conf.json 全文） |
| `03_elf_config_refs.txt` | 670 个 ELF 的配置/模型/rknn 串命中表 + 17 个关键 ELF 的 DT_NEEDED 过滤 |
| `04_elf_config_strings.txt` | 配置相关可打印串上下文（构建源码路径已 [build-source-path-redacted]） |
| `05_pen_process_probe.txt` | 笔上只读：进程/线程名、引擎库映射、rknn 路径、SysV shm、/dev/shm sem |
| `06_model_config_summary.json` | 跨模型结构化汇总（7 引擎） |
| `scripts/` | 采集/扫描/归一/生成脚本（路径一律由 argv 或 __dirname 推导） |

## 口径与限制

- 服务器 sha256 为 rootfs_x 解包树实算值；与 L6-01..05 证据中已记录的哈希逐项一致。
- 笔上 `/proc` 为一次采样：pid/线程数随进程重启与负载变化；与 L4-07（另一时点 51/11/20）不可直接比较。
- 进程映射只证明库被加载，不证明调用过推理；本次未取得输入输出样例。
- `rk3562.cfg`/`model.cfg`/`conf.json` 的“引用者”来自 ELF 可打印串或文档中已有日志证据；`transformer_c2e`/`transformer_e2c` 目录名在任何 ELF 串中 0 命中，目录→库归属为推断。
- `yd_dbus_session.conf`、`env.json`、`local_deviceinfo.json` 在扫描集中未见引用；`configs/soundeffect/*.conf` 被 SoundPlayer 串引用但快照不在盘。
- `speechasr.json`/`poemrecite.json` 仅保留键名与 `[REDACTED]`；不含凭据值。
- 三份 `configs/*.bin` 均为单字节混淆候选，未解出明文，仅保留前 192 B hex。

## 复现（占位符：`<rootfs_x>`、`<key>`、`<server>`、`<pen-ip>`）

```text
# 1) 配置原文与哈希（服务器只读）
Get-Content -Raw evidence/L6-08/scripts/collect_configs.sh | ssh -i <key> -p 50964 <user>@<server> 'sudo sh -s -- <rootfs_x>'
# 2) ELF 配置串与 DT_NEEDED
Get-Content -Raw evidence/L6-08/scripts/scan_config_refs.py | ssh -i <key> -p 50964 <user>@<server> 'sudo python3 - <rootfs_x>'
# 3) ELF 配置串上下文
Get-Content -Raw evidence/L6-08/scripts/scan_config_strings.py | ssh -i <key> -p 50964 <user>@<server> 'sudo python3 - <rootfs_x>'
# 4) 笔上进程/线程/映射/shm（只读，stdin）
Get-Content -Raw evidence/L6-08/scripts/probe_pen.sh | ssh -i <key> -p 2222 root@<pen-ip> 'sh -s'
# 5) 归一与清单（本地，__dirname 相对）
node evidence/L6-08/scripts/normalize_evidence.js
node evidence/L6-08/scripts/build_evidence.js
```

## 脱敏

- 不含量器/固件/模型权重原始字节；`.bin` 仅截断 hex。
- 不含完整 SN、密钥/凭据值、主机 IP、本机或服务器绝对路径、构建机源码路径。
- 公开证据均为 Tier 1；Tier 0 原始采集输出（如需要）应留在 vault_evidence_raw/L6-08/（本包未落盘）。
