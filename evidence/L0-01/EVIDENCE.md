# L0-01 SoC与总线 · 证据说明（Tier 1 公开脱敏）

> 快照 SNAP-2026-12-15 ｜ 桶 L0-01 ｜ rubric C（驱动/硬件）｜ 深度 II

## 1. 采集条件

- 静态基线：`fw_dump/meta/` 的 uname/version/cmdline/cpuinfo/meminfo/modules/devices/device_tree_ls/df/mounts 与 dmesg（快照 dmesg 覆盖上电 0–1680 s）。`out0_meta_excerpts.txt` 是这些文件的脱敏汇编（Serial 行改写为 `<redacted>`，原文件 sha256 逐段记在段头）。
- 运行态只读补采：root SSH 到笔（端口 2222，命令见各 `collect_*.sh` 首部），只执行 `cat/ls/readlink/tr/od/sha256sum/grep` 与 `dmesg` 读取，未写 sysfs、未加载/卸载模块、未调用 miniapp API、未跑 NPU 推理。采集时设备 uptime 与快照 dmesg 不同（out2 的 dmesg 片段为采集时实时 dmesg，时间戳 5529–7164 s），因此**运行时数值以 out1/out2/out4/out5 为准，启动期日志以 out0 的 dmesg 摘录与快照 dmesg 为准**。
- NPU `load: 0%`、devfreq `cur_freq: 300000000`、CPUFreq `scaling_cur_freq: 408000` 均为**单次采样**，不代表负载下行为。

## 2. 文件清单

| 文件 | 来源/用途 | 备注 |
|---|---|---|
| `collect_soc.sh` | 设备端只读采集脚本 #1（CPU/cpufreq/topology/devfreq/thermal/opp_summary/platform/clock/interrupt/iomem） | 经 `ssh ... 'sh -s'` 喂入 |
| `out1_live_soc_sysfs.txt` | #1 输出（已去除 NUL 与控制字符，bus-soc 二进制表行已替换为占位） | 897 行 |
| `collect_soc2.sh` / `out2_live_dt_npu.txt` | 设备树关键节点属性、aliases、memory/reserved-memory、4 张 OPP 表、rknpu debugfs、DRM、IOMMU、关键平台设备驱动绑定、实时 dmesg 摘录 | 二进制属性用 `tr -cd ' -~'` 只留可打印字符 |
| `collect_soc3.sh` / `out4_dt_status.txt` | /proc/device-tree 顶层节点的 status 全量（57 okay / 8 disabled） | — |
| `collect_soc4.sh` / `out5_dt_compat.txt` | /proc/device-tree 深度 1–3 的 compatible 全量（169 条） | — |
| `collect_jsapi_surface.sh` / `out6_jsapi_surface.txt` | `/etc/miniapp/jsapis/libjsapi_export_core.so` 的 sha256、`_ZTV...JS*Proxy` 类（16）与 `JQFunctionCallbackInfo` 形态方法名 | 仅列上层映证，不替代 L3 桶的 API 全表 |
| `digest_meta.py` / `out0_meta_excerpts.txt` | 快照 meta 脱敏汇编 | 段头含各原始文件 sha256 |
| `analyze_soc.py` / `out3_derived.json` | 由 out1/out2/out4/out5 与 `inventory.json` 复算的派生计数（模块数、DT compatible 数、QoS/IOMMU 节点数、OPP 表、关键库 size/sha256） | 可重跑 |
| `make_manifest.py` / `manifest.json` | 由本目录文件生成内容寻址 manifest（E-<sha256[:12]>） | 可重跑 |

## 3. 复现

```powershell
# 设备端只读补采（cwd=evidence/L0-01；<key> 为私钥文件，<pen-ip> 为笔地址）
cmd /c "ssh -i <key> -p 2222 root@<pen-ip> sh -s < collect_soc.sh > out1_live_soc_sysfs.txt 2>&1"
cmd /c "ssh -i <key> -p 2222 root@<pen-ip> sh -s < collect_soc2.sh > out2_live_dt_npu.txt 2>&1"
cmd /c "ssh -i <key> -p 2222 root@<pen-ip> sh -s < collect_soc3.sh > out4_dt_status.txt 2>&1"
cmd /c "ssh -i <key> -p 2222 root@<pen-ip> sh -s < collect_soc4.sh > out5_dt_compat.txt 2>&1"
cmd /c "ssh -i <key> -p 2222 root@<pen-ip> sh -s < collect_jsapi_surface.sh > out6_jsapi_surface.txt 2>&1"
# 派生计数（仓库根）
python evidence/L0-01/digest_meta.py
python evidence/L0-01/analyze_soc.py
```

## 4. 脱敏与已知局限

- 无设备序列号（/proc/cpuinfo 与 dmesg 的 Serial 行均未收入）；无完整密钥；无本机绝对路径（一律相对路径）；无 `<pen-ip>` 以外的地址。
- `out6_jsapi_surface.txt` 的方法名列表是符号级抽样（`JQFunctionCallbackInfo` 形态），不是完整 API 全表（全表归 L3/L5）；其中 `JSHttpBridgeProxy` 未匹配到该形态方法符号，`JSUserCenterProxy` 仅见字符串、无独立 vtable。
- 未做任何写入/负载实验：NPU 推理时延与算力、GPU 可否被重新启用、cpufreq/dmc governor 切换、busfreq 带宽影响均未实测。