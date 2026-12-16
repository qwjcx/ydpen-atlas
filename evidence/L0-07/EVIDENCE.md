# L0-07 传感器与按键 · 证据说明（EVIDENCE）

- 快照：`SNAP-2026-12-15`（rootfs_x 来自 system_a.img erofs 解包，见 inventory.json）。
- 运行态只读探针：**2026-12-16 00:54:45 CST**（`out1_pen_probe.txt` 首行 date 实测），板型 `RK3562_Orange_V0`（`/proc/device-tree/model` = `Rockchip RK3562 ORANGE LP4 V10 Board`），内核 `Linux 5.10.160 aarch64`，uptime 9116.23 s。
- 探针性质：root 只读 SSH（端口 2222）执行 `probe_inputs.sh`（`sh -s` 喂脚本），仅 cat/ls/od/readlink/grep 与 `/proc/<pid>/fd` 读取；**不写设备、不写 sysfs、不注入事件、不改配置**。
- 快照侧：`fw_dump/meta/dmesg.txt`（3574 行）关键字过滤 237 行 → `out2`；`inventory.json` 相关条目 → `out3`；配置/脚本原文 → `out4`/`out5`；二进制与内核模块 ASCII 字符串摘录 → `out6`。
- 脱敏：不含设备 SN、完整密钥、本机绝对路径、内网 IP；未采集主机名（使用 `uname -srmo`）；仓库内路径均为相对路径，设备侧路径保留原样。

## 文件清单

| 文件 | 内容 | 复现性 |
|---|---|---|
| `probe_inputs.sh` | 运行态只读探针脚本（本桶全部 live 命令） | replayable |
| `out1_pen_probe.txt` | `probe_inputs.sh` 在笔上的原始输出 | replayable（读数随时间变化） |
| `out2_snapshot_dmesg_filter.txt` | 快照 dmesg 过滤摘录（input/hyn/led/gsensor/充电，带原文件行号） | replayable（对快照文件） |
| `out3_inventory_relevant.txt` | inventory.json 相关文件 t/s/mode/sha256 | replayable |
| `out4_snapshot_configs_scripts.txt` | 快照配置/脚本逐字节原文（Orange conf、S99、input-event-handle、runGsorChger 等） | recorded |
| `out5_hal_config_excerpts.txt` | hal_key/hal_led/input_subsytem_monitor 的 Orange 条目与对照统计 | replayable |
| `out6_binary_strings.txt` | 10 个二进制/模块的 sha256 与过滤后字符串（与 inventory 比对均一致） | recorded |
| `gen_snapshot_outputs.py` | 生成 out2–out5 的脚本 | recorded（需 rawtree 副本） |
| `extract_strings.py` | 生成 out6 的脚本 | recorded（需 rawtree 副本） |
| `EVIDENCE.md` | 本文件 | — |
| `manifest.json` | E 编号 → sha256 → 描述 | — |

## 复现命令

```powershell
# 运行态只读探针（cwd = evidence/L0-07；输出即 out1，设备读数随时间变化）
Get-Content -Raw probe_inputs.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s" > out1_pen_probe.txt
# 快照 dmesg 摘录与 inventory 表 / 配置摘录
python gen_snapshot_outputs.py
# 二进制字符串摘录（需先从服务器 rootfs_x 取回 rawtree 副本，且与 inventory sha256 一致）
python extract_strings.py
```

- `rawtree` 中的厂商二进制/内核模块副本仅用于本地提取字符串与哈希核对，**未随证据目录保留**；`out3` 给出其快照 sha256，`out6` 每个文件均标注 `inventory_match=True`。
- 快照侧文件（`fw_dump/meta/dmesg.txt`、`inventory.json`）不在本目录内，属全项目共享原料。

## 局限与注意事项

1. **live dmesg 已回绕**：探针时 `dmesg` 首行为 `[ 6328.894965] rk817-bat: ...`，启动期 `input: ... as ...` 行已不在 ring buffer；启动期 input/hyn/gsensor 日志以快照 `meta/dmesg.txt` 过滤结果（out2）为准，live 仅保留 MIR3DA 运行时行。
2. **C_hw.txt 的 input 段是部分快照**：`evidence/pilot/atlas_sample/C_hw.txt` 只列 4 个输入设备（input0–3），而快照 dmesg 列出 input0–9、live `/proc/bus/input/devices` 也是 10 个（含 hyn_ts/Type-C/gsensor×3/fake-keys）。推断 C_hw.txt 采集于启动 4.894 s（fake-keys 注册）之前，未涵盖后注册设备；本卡以 dmesg + live /proc 为准。
3. **设备自带 `evtest --query` 不可靠**：负向对照 `evtest --query /dev/input/event0 EV_KEY 102` 返回 rc=0（该设备仅有 KEY_POWER 位），且对 event8（EV=9，无 EV_KEY）也返回 0；已从探针剔除，本卡不用它作结论。按键位图以 `/proc/bus/input/devices` 的 `B: KEY=` 与 DT/配置为准。
4. **只读边界**：未做按键注入、触摸事件读取/回放、充电插拔、休眠唤醒实验；`/sys/kernel/gsensor/axis_data` 的一次 `cat` 会触发驱动 I2C 读取（dmesg 有 `read gsensor raw data`），但未写入任何节点。
5. **读取到的数值为当时状态**：`battery/capacity=89`、`battery/voltage_now=4395000`、`battery/current_now=366000`、`ac/online=1`、`charge_cur=6`、`/tmp/.screen_state=screen_on=0` 均为 2026-12-16 00:54 CST 的瞬时值，不代表固定口径。
