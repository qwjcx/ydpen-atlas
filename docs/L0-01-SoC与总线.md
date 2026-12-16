---
id: L0-01
layer: L0
title: SoC与总线
rubric: C
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: "硬件面：RK3562 SoC、4×Cortex-A53 CPU/时钟/互连、内存与 DMC、NPU/NPU 驱动、GPU 节点、IOMMU、外设控制器与驱动、对上层的 JS API 映射与能力边界"
owner: w1
reviewer: ""
evidence: evidence/L0-01/manifest.json
unknowns:
  - "NPU 实测算力/推理时延未测；debugfs load=0% 为单次采样"
  - "GPU 被 DT 置 disabled 的原因及 Mali 驱动是否编译进内核未确认"
  - "DT dmc-opp-table 仅见 1.56 GHz，与运行时 1272 MHz 上限的映射关系未验证"
  - "bus-soc 的 soc-bus-table 二进制未解码，busfreq 对带宽/时延的影响未实测"
  - "cpufreq governor=userspace 时由哪个进程写 scaling_setspeed 未定位"
  - "thermal_zone0 的 trip_point 阈值读回为空，阈值未取得"
  - "DDR 类型 LPDDR4 仅由板名 LP4 推断，DT/驱动无直接类型属性"
  - "JSLteProxy/JSTelProxy 的硬件通路（未发现对应 DT 节点）未定位；process.exec 能否触达 sysfs 未验证"
  - "CPU 缓存层级未取得（cacheinfo: Unable to detect cache hierarchy for CPU 0）"
updated_at: 2026-12-15
---

# L0-01 SoC与总线

> rubric C（驱动/硬件）｜深度 II（静态解剖 + 运行态只读实测；未做负载/动态实验，理由见 §2.4）｜快照 SNAP-2026-12-15

## 1. 结论摘要（TL;DR）

- 【确证】SoC 是 **Rockchip RK3562**：设备树根 `compatible = rockchip,rk3562-orange-v10 rockchip,rk3562`，板型 `Rockchip RK3562 ORANGE LP4 V10 Board`；rockchip-cpuinfo 读出 SoC ID `35621000`；内核 `Linux 5.10.160 #6 SMP aarch64`，四核在 EL2 启动，PSCI v1.1。[E-fd2fd354e0f7]
- 【确证】CPU 为 **4×ARM Cortex-A53**（/proc/cpuinfo：implementer 0x41、part 0xd03、variant 0x0、revision 4；DT `cpus/cpu@0..3` compatible `arm,cortex-a53`；四核 `cpu_capacity=1024`）。单 cpufreq policy0（`cpufreq-dt`），可用频点 408/600/816/1008/1200/1416 MHz；采集时 `scaling_governor=userspace`、`scaling_cur_freq=408000`。[E-b413054b694d][E-fd2fd354e0f7]
- 【确证】时钟由 CRU `clock-controller@ff100000`（`rockchip,rk3562-cru`）+ SCMI 时钟（`scmi_clk_cpu/ddr/npu/gpu`）组成，`clk_summary` 共 383 行。互连侧：`bus-soc`（`rockchip,rk3562-bus`，`rockchip,busfreq-policy=smc`，驱动 `rockchip,bus`）、**29** 个 `qos@fee…` syscon 节点、`dfi@ff4c0000`（`rockchip-dfi`）、DMC devfreq（324/528/780/1272 MHz）。中断控制器为 `arm,gic-400`（GICv2）。[E-b413054b694d][E-38e9bdbb6b0d][E-2e17c4e46f42]
- 【确证】NPU：DT `npu@ff300000`（`rockchip,rk3562-rknpu`，status okay），内置驱动 **RKNPU v0.9.1（20230712）**，IOMMU group 0，DRM 节点 `card1`/`renderD129`；devfreq 6 档 300–800 MHz；采集时 freq 300 MHz、volt 825000 µV、load 0%、power on；在盘 `librknnrt.so`（两处）。[E-2e17c4e46f42][E-b413054b694d][E-82747dae00a3]
- 【确证】GPU **未启用**：DT `gpu@ff320000` compatible `arm,mali-bifrost` 但 `status = disabled`；无平台设备、无驱动绑定、无 devfreq；PM 域 `gpu` 下无设备且 off；根文件系统无 libmali/libGLES/libEGL/libvulkan（只有 libdrm/librga/librknn/librk_mpp）。[E-2e17c4e46f42][E-b413054b694d][E-9b7a43a4a879]
- 【确证】内存 1 GiB：DT `memory/reg` 0x0/0x40000000；dmesg `1048576K` 总量、`884064K` 可用、`131072K cma-reserved`；`MemTotal 1016288 kB`；SwapTotal 524284 kB。保留区含 ISP 112 MiB CMA（reusable）、ramoops、atf-shm；另有 16 MiB 默认 CMA。[E-fd2fd354e0f7][E-2e17c4e46f42]
- 【确证】上层 16 个 `JS*Proxy` 类（`/etc/miniapp/jsapis/libjsapi_export_core.so`，sha256 `88ed844a…`）覆盖亮度/音量/声音/摄像头/传感器/无线/系统信息等，在这 16 个类的 `JQFunctionCallbackInfo` 形态方法名中**未见 CPU 调频、GPU、NPU 直调、总线或热管理的 JS API**；NPU 由原生库 `librknnrt.so` 使用，JS 只能经业务模块间接使用（【推断】基于符号面；其余方法形态未穷尽）。[E-6746945cfa76]
- 【推断】系统性能策略是“CPU 单 policy 用户态调频 + DMC 用户态调频 + NPU on-demand”，GPU 不参与；根因（省电/SKU/板级）本快照无文档。【未知】同 §11。

## 2. 范围、原料与方法

### 2.1 范围
- 【确证】本卡覆盖：SoC 身份、CPU/时钟/中断/定时器、互连与 QoS/DFI/DMC、内存布局、NPU（RKNPU）与 GPU 节点、IOMMU、媒体加速（RGA/JPEG/VDEC）与显示链、外设控制器/驱动总表、设备树与 `/proc/iomem` 映射、对上层的 JS API 对应、能力边界。
- 【确证】不展开：具体摄像头 sensor（L0-04/L0-05）、显示面板与亮度细节（L0-03）、WiFi/BT 协议栈（对应外设桶）、OCR 模型规格（L6-05）、签名与云（L7）。本卡对它们只到“控制器/驱动/节点存在”的粒度。

### 2.2 原料（仓库相对路径）

| 原料 / 证据 | 用途 | 证据 ID |
|---|---|---|
| `evidence/L0-01/out0_meta_excerpts.txt`（由 `fw_dump/meta/*` 汇编，Serial 行脱敏） | uname/version/cmdline/cpuinfo/meminfo/modules/devices/device_tree_ls/df/mounts | E-fd2fd354e0f7 |
| `evidence/L0-01/out1_live_soc_sysfs.txt` | 运行态只读：CPU/cpufreq/devfreq/thermal/opp_summary/platform→driver/i2c/clk_summary/interrupts/iomem/RKNPU/DRM/PM 域 | E-b413054b694d |
| `evidence/L0-01/out2_live_dt_npu.txt` | DT 节点属性、aliases、memory/reserved-memory、4 张 OPP 表、rknpu debugfs、DRM、IOMMU 列表、实时 dmesg 摘录 | E-2e17c4e46f42 |
| `evidence/L0-01/out4_dt_status.txt` | 顶层 DT 节点 status 全量（57 okay / 8 disabled） | E-9b7a43a4a879 |
| `evidence/L0-01/out5_dt_compat.txt` | DT compatible 全量 169 条（深度 1–3） | E-38e9bdbb6b0d |
| `evidence/L0-01/out6_jsapi_surface.txt` | `libjsapi_export_core.so` sha256、16 个 vtable 类、`JQFunctionCallbackInfo` 形态方法名 | E-6746945cfa76 |
| `evidence/L0-01/out3_derived.json` | 派生计数（模块数、compatible/QoS/IOMMU 数、OPP 表、关键库 size+sha256） | E-82747dae00a3 |
| `evidence/L0-01/collect_soc*.sh`、`collect_jsapi_surface.sh`、`digest_meta.py`、`analyze_soc.py`、`make_manifest.py` | 采集/复算/清单脚本 | E-08cdb1714f47 / E-4024c2470a8a / E-960deec074ce / E-ee1fd7df8cc2 / E-2fcb2d8034a6 / E-a4d76481e932 / E-3f2a8588876e / E-c55f77a0b281 |
| `evidence/L0-01/EVIDENCE.md` | 采集条件、复现命令、脱敏与局限 | E-99235427b30c |
| `fw_dump/meta/dmesg.txt`（快照原始） | 启动期日志（0–1680 s）；本卡引用行号均为该文件行号 | 不入 manifest（大文件，关键行在卡内直引） |
| `inventory.json` | 关键库 size/sha256、文件/链接总数 | E-82747dae00a3（复算记录） |
| `evidence/L3-01/jsapi_table.json`、`evidence/L0-04/out4_entities_libstrings.txt` | 上层 JS 运行时（falcon/jq 组）与 `JSGlobalProxy::setImageDataBuffer` 的旁证 | 仅作交叉引用（属 L3-01/L0-04 桶） |

### 2.3 方法、条件与脱敏
- 【确证】静态基线：SNAP-2026-12-15 的 `fw_dump/meta/`（dmesg 3574 行，覆盖 uptime 0–1680 s）。运行态只读补采：root SSH（端口 2222，见 `evidence/L0-01/collect_soc*.sh` 首部）执行 `cat/ls/readlink/tr/od/sha256sum/grep` 与 `dmesg` 读取；**未写任何设备节点或 sysfs、未加载/卸载模块、未调用 miniapp API、未跑 NPU 推理**。
- 【确证】运行态采集时设备 uptime 已高于快照 dmesg（out2 的实时 dmesg 片段时间戳 5529–7164 s），因此**启动期事实引快照 dmesg 行号，运行态数值引 out1/out2/out4/out5**；两者为同一 snapshot 日期、同一内核/板型（uname 与 meta 一致）。
- 【确证】脱敏：不写完整 SN（dmesg 第 106 行与 cpuinfo 的 Serial 行均未收入，`out0` 中改写为 `<redacted>`）；不写 MAC；不写本机绝对路径（一律仓库相对或 `fw_dump/meta` 相对）；笔地址写 `<pen-ip>`。
- 【确证】本卡所有运行态数值（频率、电压、温度、负载、寄存器占用）均为**单次快照采样**，非持续观测。

### 2.4 深度取舍（为何 II）
- 【确证】rubric C 的“节点映射 / 驱动属性 / 实测输出”均有运行态只读证据；但“能力边界”的负载侧（NPU 推理时延、busfreq 带宽、governor 切换、GPU 是否可重开）没有受控运行实验（需写 sysfs、跑模型或调用 API，越出只读约束）。依 SPEC §2.1 取关键项最低值，**卡级深度 = II**。升级 III 所需实验见 §11。

## 3. SoC 身份与 CPU 子系统

### 3.1 身份

| 项 | 值 | 置信/证据 |
|---|---|---|
| SoC | Rockchip RK3562（SoC ID `35621000`） | 【确证】DT 根 compatible；dmesg L105；[E-fd2fd354e0f7] |
| 板型 model | `Rockchip RK3562 ORANGE LP4 V10 Board` | 【确证】DT `/model`；dmesg L3 |
| 板型版本（术语表） | `RK3562_Orange_V0`（`get_pcba_version` 实测） | 【确证】glossary.md |
| 内核 | `Linux 5.10.160 #6 SMP Thu Apr 16 19:42:14 CST 2026 aarch64` | 【确证】uname/version |
| 工具链 | `aarch64-none-linux-gnu-gcc 10.3.1 20210621` / GNU ld 2.36.1 | 【确证】meta/version.txt |
| 启动态 | 四核均 EL2；PSCI v1.1（SMC v1.2） | 【确证】dmesg L65/L25/L28 |
| cmdline | `earlycon=uart8250,mmio32,0xff210000 console=ttyFIQ0 ro rootwait loglevel=8 driver_async_probe=sdhci-dwcmshc,dwmmc_rockchip,rockchip-drm androidboot.slot_suffix=_a root=/dev/mmcblk0p9` | 【确证】meta/cmdline.txt |
| 根文件系统 | `/dev/mmcblk0p9` erofs（ro）；`/userdata`=p11 ext4；`/userdisk`=p12 ext4 | 【确证】meta/mounts.txt、df.txt |

### 3.2 CPU 拓扑（实测）

| 属性 | 值 | 置信/来源 |
|---|---|---|
| 核数 | 4（present/online/possible 均 `0-3`） | 【确证】[E-b413054b694d] |
| /proc/cpuinfo | implementer `0x41`、architecture 8、variant `0x0`、part `0xd03`、revision 4；BogoMIPS 48.00；Features `fp asimd aes pmull sha1 sha2 crc32 cpuid` | 【确证】[E-fd2fd354e0f7] |
| DT cpus | `cpus/cpu@0..3`：compatible `arm,cortex-a53`、enable-method `psci`、reg 0/1/2/3 | 【确证】[E-2e17c4e46f42] |
| topology | 每核 `core_id` 0..3、`thread_siblings_list` = 自身；`physical_package_id=0`、`core_siblings_list=0-3` | 【确证】[E-b413054b694d] |
| capacity | 4 核均 1024 → 同构，无大小核 | 【确证】[E-b413054b694d] |
| cpuidle | `psci-cpuidle`，2 个状态（state0/state1）；governor `menu` | 【确证】out1；dmesg L78 |
| 缓存 | `/sys/devices/system/cpu/cpu0/cache` 为空；dmesg L140 `cacheinfo: Unable to detect cache hierarchy for CPU 0` | 【未知】层级/容量未取得 |
| 中断 | GIC-400（GICv2），`arch_timer` 24.00 MHz，`arch_sys_counter` clocksource；`NR_IRQS: 64` | 【确证】dmesg L43–46；DT `arm,gic-400` |

### 3.3 cpufreq 与 CPU OPP

| 项 | 值 | 置信/来源 |
|---|---|---|
| policy | 仅 `policy0`；affected/related cpus `0 1 2 3`；`scaling_driver=cpufreq-dt` | 【确证】[E-b413054b694d] |
| 可用频点（kHz） | 408000 / 600000 / 816000 / 1008000 / 1200000 / 1416000 | 【确证】scaling_available_frequencies；DT OPP 表 6 项一致 |
| 采集时 | governor `userspace`；scaling_cur_freq 408000；scaling_setspeed 408000；min 408000；max 1416000 | 【确证】[E-b413054b694d] |
| 可用 governor | `ondemand userspace performance`（无 schedutil） | 【确证】[E-b413054b694d] |
| transition_latency | 95000 | 【确证】out1 |
| OPP 电压（runtime opp_summary，target=min µV） | 408/600/816→825000；1008→850000；1200→925000；1416→1000000（max 1150000） | 【确证】[E-b413054b694d] |
| DT OPP 微伏（nominal） | 与 runtime 一致（825000/850000/925000/1000000） | 【确证】[E-2e17c4e46f42] |
| PVTM/EM | dmesg：`cpu cpu0: leakage=18`、`pvtm = 1400, get from otp`、`pvtm-volt-sel=0`、`avs=0`；EM 判 600/408 MHz 为 inefficient，已建 perf domain | 【确证】dmesg L251–258 |

- 【推断】`governor=userspace` 且当前值停在最低档 408 MHz，说明调频由某个用户态进程/服务写入；写入者未定位（§11 U5）。

### 3.4 时钟（CRU + SCMI + 时钟门控）

| 项 | 值 | 置信/来源 |
|---|---|---|
| CRU | DT `clock-controller@ff100000`，compatible `rockchip,rk3562-cru`，`#clock-cells`/`#reset-cells` 存在 | 【确证】[E-38e9bdbb6b0d][E-2e17c4e46f42] |
| 门控链接 | 6 个 `clocks/*@ff1003xx` `rockchip,rk3562-clock-gate-link`（aclk_vi_isp、aclk_vdpu、aclk_vo、aclk_rga_jdec、aclk_vepu、hclk_vepu） | 【确证】[E-38e9bdbb6b0d] |
| SCMI | DT `firmware/scmi` `arm,scmi-smc`；dmesg：SCMI Protocol v2.0 `rockchip:`，protocol 17/22 not active | 【确证】out0；dmesg L102/L103/L133/L263 |
| clk_summary | 383 行（含门控/分支） | 【确证】[E-b413054b694d] |
| 关键速率（采集时） | `scmi_clk_ddr` 324 MHz（en 0）；`scmi_clk_npu` 300 MHz（en 1）；`scmi_clk_gpu` 500 MHz（en 0）；`scmi_clk_cpu` 408 MHz；`aclk_vi`/`aclk_isp` 500 MHz、`hclk_vi` 250 MHz；`clk_isp` 297 MHz；`aclk_vop` 396 MHz、`hclk_vop` 198 MHz、`dclk_vop` 31.263158 MHz；`clk_rga_core`/`aclk_rga` 396 MHz；`aclk_vdpu` 198 MHz；`aclk_vepu` 297 MHz；`cclk_emmc` 200 MHz；`cclk_sdmmc1` 100 MHz；`clk_gpu` 500 MHz（en 0） | 【确证】[E-b413054b694d] |
| 固定/外供时钟 | `xin24m`、`xin32k`、`mclkin-sai0..2` 为 fixed-clock；`mclkout-sai0..2` 为 `rockchip,clk-out` | 【确证】[E-38e9bdbb6b0d] |

### 3.5 电源管理、热与看门狗

| 项 | 值 | 置信/来源 |
|---|---|---|
| PMU | `power-management@ff258000` compatible `rockchip,rk3562-pmu syscon simple-mfd`；子节点 `power-controller` `rockchip,rk3562-power-controller`，driver `rockchip-pm-domain` | 【确证】[E-38e9bdbb6b0d]；out1 platform |
| 电源域（8） | php / rga / vo / vepu / vi / vdpu / npu / gpu（采集时 php、vi、npu 为 on，其余 off-0；gpu 下无设备） | 【确证】[E-b413054b694d] |
| 热 | `tsadc@ffa70000` compatible `rockchip,rk3562-tsadc`，driver `rockchip-thermal`，dmesg L117 probed；`thermal_zone0=soc-thermal 32500 m°C`，`thermal_zone1=battery 32000`；governor `step_wise`；`cooling_device0=thermal-cpufreq-0`（cur 0 / max 5） | 【确证】[E-b413054b694d]；dmesg L117 |
| 热 trip 点 | `thermal_zone0/trip_point_0..2_{type,temp,hyst}` 读回为空 | 【未知】§11 U6 |
| 看门狗 | `watchdog@ffa60000` compatible `snps,dw-wdt`，driver `dw_wdt`，GICv2 134 | 【确证】[E-b413054b694d][E-38e9bdbb6b0d] |
| RNG / OTP | `rng@ff8e0000`（`rockchip-rkrng`）/ `otp@ff930000`（`rockchip,rk3562-otp`，driver rockchip-otp） | 【确证】out1 |
| 重启模式 | `syscon@ff010000/reboot-mode` `syscon-reboot-mode` | 【确证】[E-38e9bdbb6b0d] |
| 休眠 | `rockchip-suspend`（`rockchip,pm-rk3562`）；dmesg `not set pwm-regulator-config` | 【确证】out1/out2 |

### 3.6 总线、互连、QoS 与 DMA

| 项 | 值 | 置信/来源 |
|---|---|---|
| 总线节点 | DT `bus-soc`：compatible `rockchip,rk3562-bus`，`rockchip,busfreq-policy = smc`，`rockchip,soc-bus-table`（二进制表）；platform 设备 `bus-soc -> rockchip,bus` | 【确证】[E-2e17c4e46f42]；out1 platform |
| QoS | 29 个 `qos@fee…` syscon 节点（0xfee03800、0xfee10000–10400、0xfee20000/20100、fee30000、fee40000、fee50000、fee60000、fee70000/70100、fee80000、fee90000/90100/90200、feea0000/0100、feeb0000–feeb0800） | 【确证】计数 [E-82747dae00a3]；节点 [E-38e9bdbb6b0d] |
| DFI | `dfi@ff4c0000` compatible `rockchip,rk3562-dfi`，driver `rockchip-dfi`，status okay | 【确证】out1 |
| DMC | DT `dmc` `rockchip,rk3562-dmc`，driver `rockchip-dmc`，status okay；devfreq 可用 324000000/528000000/780000000/1272000000 Hz；采集时 cur 324000000、governor `userspace`、polling 50 ms | 【确证】[E-b413054b694d] |
| DMC 驱动参数 | dmesg L314–325：ATF 0x101；normal 780 MHz；reboot 1272；suspend 324；video_4k 780；boost 1272；fixed(isp\|cif0\|cif1\|dualview) 1272；performance 1272；未找到 power_model | 【确证】dmesg L311–326 |
| DMC OPP 表 | DT `dmc-opp-table` 仅见 `opp-1560000000`（raw `5cfbb600`=1.56 GHz）；运行时上限 1272 MHz | 【未知】两者关系未验证（§11 U3） |
| DMA | `dma-controller@ff990000` `arm,pl330`（IRQ 143/142）；`dma-controller@ff9a0000` `rockchip,rk3562-dma` | 【确证】[E-38e9bdbb6b0d][E-b413054b694d] |
| 互连语义 | `busfreq-policy=smc` → 总线调频经 SMC 到 ATF/固件；驱动 `rockchip,bus` 仅注册 platform 驱动，用户态无可调 sysfs 证据 | 【推断】；【未知】实际带宽收益 |

## 4. 内存子系统

### 4.1 容量与占用（快照 meminfo）

| 项 | 值（kB） | 置信 |
|---|---|---|
| MemTotal | 1,016,288 | 【确证】[E-fd2fd354e0f7] |
| MemFree / MemAvailable | 11,016 / 475,496 | 【确证】同上 |
| Cached / Buffers | 639,568 / 3,552 | 【确证】同上 |
| SwapTotal / SwapFree | 524,284 / 523,516 | 【确证】同上 |
| CmaTotal / CmaAllocated / CmaReleased / CmaFree | 131,072 / 17,596 / 113,476 / 0 | 【确证】同上 |
| Unevictable / Shmem / Slab | 200,160 / 211,964 / 68,600 | 【确证】同上 |
| Committed_AS | 2,011,584 | 【确证】同上 |

- 【确证】dmesg L39：`Memory: 884064K/1048576K available (5374K kernel code, 1748K rwdata, 1864K rodata, 1152K init, 420K bss, 33440K reserved, 131072K cma-reserved)`；总物理内存 1 GiB。
- 【确证】DT `memory/reg` = base 0x0, size 0x40000000（1 GiB）；`/proc/iomem`：`00110000-3fffffff : System RAM`，`00308000-00a27fff : Kernel code`，`00b48000-00d77fff : Kernel data`。

### 4.2 保留内存（DT reserved-memory）

| 节点 | 区间 / 大小 | 属性 | 置信 |
|---|---|---|---|
| `isp@9000000` | 0x09000000，size 0x07000000（112 MiB） | reusable，`shared-dma-pool`（dmesg：created CMA memory pool 112 MiB） | 【确证】[E-2e17c4e46f42]；dmesg L9/L10 |
| 默认 CMA | 0x3dc00000，16 MiB | dmesg `cma: Reserved 16 MiB` | 【确证】dmesg L20 |
| `atf-shm@0` | base 0x0，size 0x110000 | no-map | 【确证】[E-2e17c4e46f42] |
| `ramoops@110000` | base 0x110000，size 0xe0000 | dmesg：dmesg-0/1、console、pmsg | 【确证】[E-2e17c4e46f42]；dmesg L79–84 |
| `drm-logo@0` / `drm-cubic-lut@0` | reg=0 size=0 | dmesg L7/L8：failed to reserve memory | 【确证】[E-2e17c4e46f42] |

- 【推断】内存类型 LPDDR4：仅来自板名 `ORANGE LP4 V10` 与术语表板型 `RK3562_Orange_V0`；DT/驱动未给出 DDR 类型属性（§11 U7）。

## 5. NPU（RKNN）与 GPU

### 5.1 NPU 节点与驱动

| 项 | 值 | 置信/来源 |
|---|---|---|
| DT | `npu@ff300000`：compatible `rockchip,rk3562-rknpu`，status okay，`reg`、`interrupts`、`power-domains`、`iommus`、`rknpu-supply`；clock-names `scmi_clk aclk hclk`，reset-names `srst_a srst_h` | 【确证】[E-2e17c4e46f42]；[E-38e9bdbb6b0d] |
| 驱动绑定 | `/sys/bus/platform/devices/ff300000.npu` → driver `RKNPU`（内置，不在 /proc/modules） | 【确证】out1 |
| 版本 | dmesg：`Initialized rknpu 0.9.1 20230712 for ff300000.npu on minor 1`；debugfs `version: RKNPU driver: v0.9.1` | 【确证】dmesg L474；[E-2e17c4e46f42] |
| IOMMU | `Adding to iommu group 0`；`rknpu iommu is enabled, using iommu mode` | 【确证】dmesg L471/L472 |
| 设备节点 | 无 `/dev/rknpu*`；经 DRM：`/dev/dri/card1`（226:1，device ff300000.npu）、`/dev/dri/renderD129`（226:129） | 【确证】out1/out2 |
| 启动期告警 | `can't request region for resource [mem 0xff300000-0xff30ffff]`；`failed to initialize power model`；`failed to get dynamic-coefficient` | 【确证】dmesg L473/L480/L481（不影响 probe 成功） |
| nbuf 区 | `[0x00000000fe400000, 0x00000000fe440000)`，size 0x40000（256 KiB） | 【确证】dmesg L482 |
| 启动期频率动作 | dmesg L701（2.436 s）`set rknpu freq: 800000000, volt: 900000`；L771–772 分配 iova 245760 / cache 122880 B（3.42 s） | 【确证】dmesg L701/L771/L772 |
| 中断 | GICv2 151（`ff30a000.iommu, ff300000.npu`），采集时计数 0 | 【确证】[E-b413054b694d] out1 interrupts |

### 5.2 NPU OPP 与运行态

| 频率 (Hz) | runtime target µV（opp_summary） | DT nominal µV | 置信 |
|---|---|---|---|
| 300000000 | 825000 | 825000 | 【确证】[E-b413054b694d][E-2e17c4e46f42] |
| 400000000 | 825000 | 825000 | 【确证】同上 |
| 500000000 | 825000 | 825000 | 【确证】同上 |
| 600000000 | 825000 | 875000 | 【确证】同上 |
| 700000000 | 850000 | 925000 | 【确证】同上 |
| 800000000 | 900000 | 975000 | 【确证】同上 |

- 【确证】devfreq `ff300000.npu`：min 300000000、max 800000000、available 6 档、governor `rknpu_ondemand`、`load: 100@300000000Hz`、polling 50 ms、cur 300000000（采集时）。
- 【确证】debugfs `/sys/kernel/debug/rknpu/`：`delayms 6000`、`freq 300000000`、`load NPU load: 0%`、`power on`、`reset on`、`version RKNPU driver: v0.9.1`、`volt 825000`。
- 【确证】dmesg 采集时片段：5529.77 s 与 7153.61 s 两次 `set rknpu freq: 800000000, volt: 900000`，5561.9 s `allocate iova ... size 401408`，5565.13 s / 7164.11 s 回落 `300000000, 825000` → NPU 被业务短时拉起过（与 governor on-demand 一致）。
- 【推断】DT nominal 与 runtime 的电压差（600/700/800 MHz 各低 50–75 mV）来自 OTP leakage 分档（dmesg `leakage=4`、`pvtm=853`、`pvtm-volt-sel=3`）。

### 5.3 用户态 RKNN 与模型入口

| 文件（inventory 路径） | 大小 (B) | sha256 | 置信 |
|---|---|---|---|
| `usr/lib/librknnrt.so` | 4,892,656 | `668b1e2e90690ff47995a372c160cf3f3d3c93c9de67f723328a156b67985c96` | 【确证】[E-82747dae00a3] |
| `usr/lib/librknn_api.so` | 12（symlink） | — | 【确证】inventory |
| `oem/YoudaoDictPen/output/libs/librknnrt.so` | 4,892,776 | `59f7b1a6f8acd952331954165f9a6f6e64d075914739885957c2b8e6d4849a3f` | 【确证】[E-82747dae00a3] |
| `usr/lib/librga.so.2.1.0` | 170,200 | `8935a536e27ec6a88b258a7886ab656076317d5aedfa9edd9aa0019a752ebc3c` | 【确证】同上 |
| `usr/lib/librockchip_mpp.so.0` | 1,622,048 | `354f692c2e0744328bd98056c54fc7860266ee1aa76c7393700447054f4371b9` | 【确证】同上 |
| `usr/lib/libdrm.so.2.4.0` | 79,664 | `529e85432ddc9b571282f265832102392118248121eea947e46211d93dfacffc` | 【确证】同上 |

- 【确证】两处 `librknnrt.so` 大小相差 120 B，哈希不同；【未知】miniapp/OCR 实际加载哪一份（§11）。
- 【确证】在盘 RKNN 模型：`oem/YoudaoDictPen/output/ocr/` 下 10 个 `*.rknn.encrypt`（OCR 规格归 L6-05）；`etc/models/ydScreenClass.rknn.encrypt` 2,665,884 B、`etc/module/ydScreenClass.rknn.encrypt` 2,561,112 B；`oem/.../vhuman/vhuman_96x96_fp16.rknn` 等（inventory 中 `rknn` 匹配 55 条，含目录内其他模型）。
- 【确证】根文件系统**无** libmali / libGLES / libEGL / libvulkan（inventory 全量匹配为 0；`mali` 仅命中 perl Unicode 文件）。

### 5.4 GPU（未启用）

| 项 | 值 | 置信/来源 |
|---|---|---|
| DT | `gpu@ff320000` compatible `arm,mali-bifrost`；**status = disabled**；clock-names `clk_mali clk_gpu clk_gpu_brg aclk_gpu`；interrupt-names `GPU MMU JOB`；`mali-supply`、`operating-points-v2` | 【确证】[E-2e17c4e46f42][E-9b7a43a4a879] |
| GPU OPP（DT） | 5 档：300/400/500/600/700 MHz（nominal µV：825000×4、900000） | 【确证】[E-2e17c4e46f42] |
| 平台设备 | `/sys/bus/platform/devices/ff320000.gpu` **不存在**；无驱动绑定、无 devfreq | 【确证】out2 platform_key |
| 电源域 | `gpu off-0`，域下无设备 | 【确证】[E-b413054b694d] |
| 时钟 | `scmi_clk_gpu` 500 MHz（enable 0）、`clk_gpu` 500 MHz（enable 0） | 【确证】[E-b413054b694d] |
| 用户态 | 无 libmali/GLES/EGL/Vulkan；DRM 节点只有 display（card0/renderD128）与 NPU（card1/renderD129） | 【确证】inventory；[E-2e17c4e46f42] |

- 【推断】本快照固件的 Mali GPU 不可用；渲染走 CPU（falcon/QuickJS 软件绘制）+ VOP2 显示。禁用原因（SKU/省电/板级）与 Mali 驱动是否编译进内核无法从只读证据确认（§11 U2）。

## 6. IOMMU 与媒体/显示加速

### 6.1 IOMMU（DT 8 个，okay 5 个）

| IOMMU 节点 | status | 归属（dmesg iommu group） | 置信 |
|---|---|---|---|
| `iommu@ff30a000` | okay | NPU `ff300000.npu`（group 0） | 【确证】dmesg L471 |
| `iommu@ff340800` | okay | VDEC `ff340100.rkvdec`（group 1） | 【确证】dmesg L861 |
| `iommu@ff36f000` | disabled | 【未知】客户设备未定位（未绑定） | 【确证】status |
| `iommu@ff3e0800` | disabled | 【推断】rkcif（地址前缀 ff3e 对应）；dmesg L181：rkcif `iommu is disabled, using non-iommu buffers` | 【确证】status；【推断】归属 |
| `iommu@ff3f7f00` | disabled | 【推断】rkisp（地址前缀 ff3f 对应）；dmesg L243：rkisp `iommu is disabled, using non-iommu buffers` | 【确证】status；【推断】归属 |
| `iommu@ff407e00` | okay | VOP `ff400000.vop`（group 2） | 【确证】dmesg L137 |
| `iommu@ff440f00` | okay | RGA `ff440000.rga`（group 3） | 【确证】dmesg L305 |
| `iommu@ff450480` | okay | JPEGD `ff450000.jpegd`（group 4） | 【确证】dmesg L858 |

- 【确证】`/proc/iomem` 中 `ff340900-ff34093f` 也挂在 `ff340800.iommu` 名下；`/sys/devices/platform/` 下 5 个 iommu 设备（ff30a000、ff340800、ff407e00、ff440f00、ff450480）。

### 6.2 RGA / JPEG / VDEC / MPP

| 块 | DT / 驱动 | 实测 | 置信 |
|---|---|---|---|
| RGA | `rga@ff440000` compatible `rockchip,rga2_core0`，driver `rga2`，status okay，iommu group 3 | dmesg：hw_version `3.6.92812`，module v1.2.25，virq 39 / hwirq 158，采集时计数 516 | 【确证】dmesg L305–310；out1 interrupts |
| JPEGD | `jpegd@ff450000` compatible `rockchip,rkv-jpeg-decoder-v1`，driver `mpp_jpgdec`，status okay，iommu group 4 | hwirq 153，计数 0 | 【确证】out1 |
| VDEC | `rkvdec@ff340100` compatible `rockchip,rkv-decoder-rk3562 rockchip,rkv-decoder-v2`，driver `mpp_rkvdec2`，status okay，iommu group 1 | hwirq 154，计数 0；dmesg 告警 `failed on clk_get clk_core/clk_cabac`、`No niu aclk/hclk reset resource define`；模块 `rk_vcodec` 已加载 | 【确证】dmesg L861–868；out1 |
| VEPU | 无独立 DT 设备；PM 域 `vepu off-0` | 无编码器节点 | 【确证】[E-b413054b694d] |
| MPP 服务 | `mpp-srv` compatible `rockchip,mpp-service`，status okay | 用户库 `librockchip_mpp.so.0`、`librockchip_vpu.so.0`（63,192 B，sha256 `c44fec9a…`） | 【确证】out1；[E-82747dae00a3] |

### 6.3 显示链（VOP2 → DSI → panel）

| 项 | 值 | 置信/来源 |
|---|---|---|
| VOP | `vop@ff400000` compatible `rockchip,rk3562-vop`，driver `rockchip-vop2`，iommu group 2，hwirq 167（计数 53,116） | 【确证】out1 |
| DSI | `dsi@ffb10000` `rockchip,rk3562-mipi-dsi`，driver `dw-mipi-dsi-rockchip`；`phy@ffb20000` `inno-dsidphy`；`dsi/panel@0` `simple-panel-dsi` | 【确证】[E-38e9bdbb6b0d]；out1 |
| 模式 | dmesg：`Update mode to 480x960p60 ... dclk: 31264000`；`final DSI-Link bandwidth: 420 x 2 Mbps` | 【确证】dmesg L502/L593 |
| DRM | `card0`（226:0，display-subsystem）、`renderD128`（226:128）；`/sys/kernel/debug/dri/0/name`=`rockchip dev=display-subsystem`；clients：`miniapp 222 dev 0 master y` | 【确证】[E-2e17c4e46f42]；[E-b413054b694d] |
| 背光 | DT `backlight` compatible `pwm-backlight`，dmesg：`supply power not found, using dummy regulator` | 【确证】out1/out2 |

## 7. 外设控制器与驱动

### 7.1 平台设备 → 驱动（重点控制器）

| 类别 | DT 节点 / 基址 | 驱动（绑定） | 运行态实测 | 置信 |
|---|---|---|---|---|
| UART0 | `serial@ff210000` | —（DT **disabled**） | cmdline `earlycon=uart8250,mmio32,0xff210000`；控制台是 `ttyFIQ0`（fiq-debugger） | 【确证】[E-9b7a43a4a879]；cmdline |
| UART1 | `serial@ff670000` | `dw-apb-uart` → ttyS1 | hwirq 63，计数 102 | 【确证】out1 |
| I2C0 | `i2c@ff200000` | `rk3x-i2c` → i2c-0 | hwirq 44，计数 180,531 | 【确证】out1 |
| I2C1 | `i2c@ffa00000` | `rk3x-i2c` → i2c-1 | hwirq 45，计数 10,605 | 【确证】out1 |
| I2C2 | `i2c@ffa10000` | `rk3x-i2c` → i2c-2 | hwirq 46，计数 7,441 | 【确证】out1 |
| I2C3/I2C4 | `i2c@ffa20000` / `i2c@ffa30000` | —（DT **disabled**） | 无适配器 | 【确证】[E-9b7a43a4a879] |
| I2C5 | `i2c@ffa40000` | `rk3x-i2c` → i2c-5 | hwirq 49，计数 628 | 【确证】out1 |
| SPI0 | `spi@ff220000` | —（DT **disabled**） | `/sys/bus/spi/devices` 只有占位 `*`，无外设 | 【确证】[E-9b7a43a4a879]；out1 |
| eMMC | `mmc@ff870000` | `sdhci-dwcmshc` → mmc0 | dmesg：HS400 Enhanced strobe；hwirq 95，计数 256,803 | 【确证】dmesg L280；out1 |
| SDIO | `mmc@ff890000` | `dwmmc_rockchip` → mmc1 | dmesg：ultra high speed SDR50 SDIO；hwirq 89（`dw-mci`），计数 **47,746,876**（全表最高，bes2600 WiFi 走此路） | 【确证】dmesg L682；out1 |
| USB | `usbdrd/usb@fe500000`（`snps,dwc3`）、`usb2-phy@ff740000`（`rockchip-usb2phy`） | `dwc3-of-simple` → `dwc3`；`rockchip-usb2phy` | `php` 域 on，`fe500000.usb` active；模块 xhci_hcd/xhci_plat_hcd/dwc3/uvcvideo/usbhid 等已加载 | 【确证】out1；dmesg |
| GPIO | 5 个 bank：`gpio@ff260000`/`ff620000`/`ff630000`/`ffac0000`/`ffad0000` | `rockchip-gpio` | aliases gpio0–4 | 【确证】[E-38e9bdbb6b0d] |
| PWM/背光 | `pwm@ff230030`（`rockchip,rk3562-pwm`） | `rockchip-pwm`；`pwm-backlight` | dmesg `supply power not found` | 【确证】out1 |
| SARADC | `saradc@ff730000` | `rockchip-saradc` | hwirq 72，计数 141,700；dmesg L332 注册 `adc-keys` 输入设备 | 【确证】out1；dmesg L332 |
| 音频 | `sai@ff800000`、`pdm@ff830000`、`rk817-sound`（simple-audio-card）、`rk817-codec` | `rockchip-sai`、`rockchip-pdm`、`rk817-codec` | sai hwirq 110（计数 0）；`snd_usb_audio` 等模块已加载 | 【确证】out1；dmesg |
| PMIC | `i2c@ff200000/pmic@20` `rockchip,rk817` | `rk808`（多功 sub-driver：regulator/rtc/battery/charger/codec/pwrkey） | dmesg：chip id 0x8170；`rk808-rtc` 注册为 rtc0；`rk805-pwrkey` input0 | 【确证】out1；dmesg L147/L179 |

### 7.2 I2C 总线与外设（运行态）

| 总线（地址） | 7-bit 地址 | 设备名 | 驱动 | 置信 |
|---|---|---|---|---|
| i2c-0（ff200000） | 0x20 | rk817 | rk808（PMIC） | 【确证】out1 |
| i2c-0 | 0x21 | husb320 | husb320（Type-C PD/CC，模块 tcpc_husb320_cc/tcpci_core_cc） | 【确证】out1；modules |
| i2c-0 | 0x26 | gs_mir3da | mir3da（GSensor；DT `sensor@26` compatible `gs_mir3da`） | 【确证】out1 |
| i2c-1（ffa00000） | 0x1a | hyn_ts | hyn_ts（触摸，模块 hynitron_touch） | 【确证】out1 |
| i2c-2（ffa10000） | 0x0c | dw9714 | dw9714（VCM，模块 dw9714） | 【确证】out1 |
| i2c-2 | 0x37 | gc05a2 | gc05a2（后摄，模块 gc05a2；归 L0-05） | 【确证】out1 |
| i2c-5（ffa40000） | 0x30 | sc2356 | sc2356（扫描头；归 L0-04） | 【确证】out1 |

### 7.3 已加载模块（42，`/proc/modules`）

- 【确证】数量 **42**（快照 meta 与运行态 `/proc/modules` 一致）。分组：
  - USB/复合设备（21）：`usb_device_notify`、`xhci_plat_hcd`、`xhci_hcd`、`uvcvideo`、`usbmon`、`usbhid`、`dwc3`、`dwc3_of_simple`、`gspca_main`、`usb_f_uvc`、`usb_f_mtp`、`usb_f_fs`、`libcomposite`、`udc_core`、`usbcore`、`snd_usb_audio`、`snd_usbmidi_lib`、`snd_seq_midi`、`snd_seq_midi_event`、`snd_rawmidi`、`snd_hwdep`。
  - Type-C（4）：`tcpc_husb320_cc`、`tcpci_core_cc`、`roles`、`typec_displayport`、`typec`（5，含 typec 核心）。
  - WiFi（6）：`bes2600`、`mac80211`、`libarc4`、`cfg80211`、`rfkill_rk`、`rfkill`（rfkill 与 BT 共用）。
  - 蓝牙（3）：`hci_uart`、`rfcomm`、`bluetooth`。
  - 摄像头/马达（2）：`dw9714`、`gc05a2`。
  - 触摸（1）：`hynitron_touch`。
  - 视频（1）：`rk_vcodec`。
  - 运动传感器/杂项（3）：`gs_da267`、`dio4480`、`fake_keys`。
  - 分组相加按功能归类有交叉（rfkill 同属 WiFi 与 BT），模块名并集为 42。

### 7.4 关键中断（GICv2）与活跃度（单次采样）

| Linux IRQ | HWIRQ | 名称 | 计数 | 置信 |
|---|---|---|---|---|
| 23 | 151 | `ff30a000.iommu, ff300000.npu` | 0 | 【确证】[E-b413054b694d] |
| 24 | 154 | `ff340100.rkvdec` | 0 | 【确证】同上 |
| 38 | 167 | `ff407e00.iommu, ff400000.vop` | 53,116 | 【确证】同上 |
| 39 | 158 | `ff440f00.iommu, rga2` | 516 | 【确证】同上 |
| 40 | 153 | `ff450000.jpegd` | 0 | 【确证】同上 |
| 34 | 131 | `rkcifhw` | 1,121 | 【确证】同上 |
| 35–37 | 120–122 | `rkisp_hw` | 0 / 522 / 1,110 | 【确证】同上 |
| 19 | 150 | `dmc` | 11 | 【确证】同上 |
| 46 | 89 | `dw-mci`（mmc1 SDIO） | 47,746,876 | 【确证】同上 |
| 45 | 95 | `mmc0` | 256,803 | 【确证】同上 |
| 11 | 30 | `arch_timer`（4 CPU 列） | 900,551 / 805,213 / 867,239 / 775,803 | 【确证】同上 |
| 20/51/52/53 | 44/45/46/49 | i2c i2c-0/1/2/5 | 180,531 / 10,605 / 7,441 / 628 | 【确证】同上 |
| 43 | 72 | `ff730000.saradc` | 141,700 | 【确证】同上 |
| 42 | 63 | `ttyS1` | 102 | 【确证】同上 |
| 54 | 134 | `ffa60000.watchdog` | 0 | 【确证】同上 |
| 55 | 157 | `rockchip_thermal` | 0 | 【确证】同上 |

- 【推断】计数器分布说明采集时设备处于活跃使用态：WiFi SDIO 与 eMMC 是主要中断源，GPU 无中断（未启用），NPU/VDEC/JPEG 采样瞬间空闲。

## 8. 设备树总览与地址映射

### 8.1 统计

| 项 | 值 | 置信/来源 |
|---|---|---|
| compatible 条目（深度 1–3） | 169 | 【确证】[E-38e9bdbb6b0d]；复算 [E-82747dae00a3] |
| 顶层带 status 的节点 | 65：okay 57 / disabled 8 | 【确证】[E-9b7a43a4a879] |
| disabled 8 个 | `gpu@ff320000`、`i2c@ffa20000`、`i2c@ffa30000`、`iommu@ff36f000`、`iommu@ff3e0800`、`iommu@ff3f7f00`、`serial@ff210000`、`spi@ff220000` | 【确证】同上 |
| qos 节点 | 29（compatible 均 `syscon`） | 【确证】[E-38e9bdbb6b0d] |
| iommu 节点 | 8（okay 5 / disabled 3） | 【确证】同上 |
| 加载模块 | 42 | 【确证】[E-fd2fd354e0f7] |
| clk_summary 行 | 383 | 【确证】[E-b413054b694d] |
| 电源域 | 8 | 【确证】[E-b413054b694d] |

### 8.2 顶层节点按功能分组（全量 169 条 compatible 见 out5）

| 功能 | 顶层 DT 节点（节选） | 置信 |
|---|---|---|
| CPU/PM | `cpus`、`cpu0-opp-table`、`psci`、`arm-pmu`、`idle-states`、`clock-controller@ff100000`、`power-management@ff258000`、`syscon@ff010000/ff030000/ff040000/ff060000/ff090000/ff098000`、`rockchip-suspend`、`rockchip-system-monitor`、`firmware/scmi` | 【确证】[E-38e9bdbb6b0d] |
| 内存/总线 | `memory`、`reserved-memory`、`dmc`、`dmc-opp-table`、`dfi@ff4c0000`、`bus-soc`、29×`qos@fee…`、`dma-controller@ff990000/ff9a0000` | 【确证】同上 |
| 加速器 | `npu@ff300000`、`npu-opp-table`、`gpu@ff320000`（disabled）、`gpu-opp-table`、`rga@ff440000`、`rkvdec@ff340100`、`jpegd@ff450000`、`mpp-srv`、`iommu@…`×8 | 【确证】同上 |
| 显示/摄像 | `vop@ff400000`、`dsi@ffb10000`、`phy@ffb20000`、`display-subsystem`、`backlight`、`isp@ff3f0000`、`rkcif@ff3e0000`、`csi2-dphy*`、`mipi*-csi2*`、`rkcif-mipi-lvds*`、`rkisp-vir0/1` | 【确证】同上 |
| 外设 | `i2c@ff200000/ffa00000/ffa10000/ffa20000/ffa30000/ffa40000`、`spi@ff220000`、`serial@ff210000/ff670000`、`pwm@ff230030`、`saradc@ff730000`、`tsadc@ffa70000`、`watchdog@ffa60000`、`rng@ff8e0000`、`otp@ff930000`、`sai@ff800000`、`pdm@ff830000`、`usb2-phy@ff740000`、`usbdrd`、`mmc@ff870000/ff890000`、`pinctrl`（5×gpio）、`adc-keys`、`led_control` | 【确证】同上 |
| 无线/其他 | `wireless-wlan`、`wireless-bluetooth`、`adb_mtp_notify`、`charge-animation`、`fiq-debugger`、`debug@fed90000`、`interrupt-controller@fe901000`、`timer@ffa50000`、`scmi-shmem@10f000` | 【确证】同上 |

### 8.3 `/proc/iomem` 关键区间（运行态）

| 区间 | 归属 | 置信 |
|---|---|---|
| `00110000-3fffffff` | System RAM（1 GiB 扣除低端保留） | 【确证】[E-b413054b694d] |
| `00308000-00a27fff` / `00b48000-00d77fff` | Kernel code / Kernel data | 【确证】同上 |
| `09000000-0fffffff` | reserved（ISP CMA 112 MiB） | 【确证】同上 |
| `3db80000-3fbfffff`、`3fc44000-3fffffff` 等 | reserved（含 CMA/ramoops/其他） | 【确证】同上 |
| `fe50c100-fe8fffff` | `fe500000.usb usb@fe500000` | 【确证】同上 |
| `ff200000-ff200fff` | i2c@ff200000 | 【确证】同上 |
| `ff300000` 区间 | **未出现**（dmesg：NPU `can't request region`） | 【确证】同上；dmesg L473 |
| `ff3e0000-ff3e07ff` / `ff3f0000-ff3f7eff` | rkcif / isp | 【确证】同上 |
| `ff400000-ff401fff`（+`ff405000-ff405fff` gamma_lut） | vop | 【确证】同上 |
| `ff670000-ff67001f` | serial（ttyS1） | 【确证】同上 |
| `ff870000-ff87ffff` / `ff890000-ff89ffff` | mmc0 / mmc1 | 【确证】同上 |
| `ffa70000-ffa703ff` | tsadc | 【确证】同上 |
| `ffb10000-ffb1ffff` / `ffb20000-ffb2ffff` | dsi / phy | 【确证】同上 |

- 【确证】`ff300000.npu`、`ff340100.rkvdec`、`ff440000.rga`、`ff450000.jpegd` 的寄存器区未出现在 `/proc/iomem`（驱动未 request_region；NPU 有显式 `can't request region` 日志）。

## 9. 对上层的 API 对应与能力边界

### 9.1 `libjsapi_export_core.so` 的 JS 类（16 个 vtable 类）

- 【确证】文件：`etc/miniapp/jsapis/libjsapi_export_core.so`，1,210,280 B，sha256 `88ed844a911d7c0b318808fb6109fd8159563ebfba36978ecab678167c572535`；`_ZTV<len>JS*Proxy` 共 **16** 个类（与 numbers.json `jsapi_core_classes=16` 一致）；纯字符串另见 `JSUserCenterProxy`（无独立 vtable，【推断】为别名/基类引用）。

| 类 | 本卡符号 grep 方法数（`JQFunctionCallbackInfo` 形态） | 与 SoC/外设的关系（节选方法名） | 置信 |
|---|---|---|---|
| `JSGlobalProxy` | 119 | 全局：`getPlatform`、`isLowMemoryPlatform`、`feedWatchdog`、`md5sum`、`execShell`、`reboot`、`powerOff`、`setBrightness`、`screenOnOff`、`keepScreenOn`、`getEnvValue`、`captureAndSaveToPath` 等 | 【确证】方法名来自 [E-6746945cfa76]；语义映射为【推断】 |
| `JSTelProxy` | 37 | 通话/网络制式/OTG：`answer`、`call`、`getTelNetWorkType`、`getOtgMode`、`setVolume`、`vts` 等 | 【确证】符号；硬件通路【未知】 |
| `JSystemInfoProxy` | 29 | 系统信息：`getAvailableSpace`、`getStorageInfo`、`getSystemFlashSize`、`getSystemTime`、`feedWatchdog`、`getDeviceName`、`getSNInfo`、`getMacInfo`、`getVersion`、`getAdbEnable` 等 | 【确证】符号 |
| `JSBlueToothProxy` | 20 | BT/BLE：`open`、`scanStart`、`connect`、`bleWrite`、`btGetBattery`、`btStatus` 等 | 【确证】符号 |
| `JSWifiProxy` | 14 | WiFi：`open`、`connect`、`getIP`、`getState`、`scan`、`isConnected` 等 | 【确证】符号 |
| `JSLteProxy` | 12 | LTE：`open`、`getLteImei`、`getLteQual`、`getIccid`、`entryAirplaneMode` 等 | 【确证】符号；硬件通路【未知】 |
| `JSSoundPlayerProxy` | 12 | 播放/TTS：`play`、`playFile`、`playTts`、`playStreamTts`、`stop`、`quickStop` 等 | 【确证】符号 |
| `JSUserCenterCommonProxy` | 11 | 账号：`isLogin`、`queryUserInfo`、`userId` 等（非硬件） | 【确证】符号 |
| `JSGsensornessProxy` | 10 | 加速度/姿态：`reportEnable`、`reportGetAngle`、`startTest`、`wakeupEnable`、`setShakeStatus` 等 | 【确证】符号 |
| `JSLogManagerProxy` | 9 | 日志：`writeToFile`、`writeErrorLog`、`uploadStartupLog` 等 | 【确证】符号 |
| `JSBrightnessProxy` | 8 | 背光/屏幕：`setBrightness`、`getBrightness`、`screenOnOff`、`getScreenState`、`keepScreenOn`、`startAlwaysScreenOn` 等 | 【确证】符号 |
| `JSHeadCameraProxy` | 7 | 扫描头：`startCaptureHeadCamera`、`stopCaptureHeadCamera`、`controlCameraPreview`、`setImageDataBuffer`、`releaseImageDataBuffer`、`getOIDWidth/Height`（归 L0-04） | 【确证】符号 |
| `JSVolumenessProxy` | 5 | 音量：`getVolume`、`setVolume`、`startVolumeThread`、`stopVolumeThread` | 【确证】符号 |
| `JSButtonEventModuleProxy` | 4 | 按键：`softButtonEvent`、`isHeadButtonPressed`、`emitBottomSwipeBackEvent`、`setButtonEventReady` | 【确证】符号 |
| `JSStrUtilsProxy` | 3 | 字符串：`createUuid`、`guessTextLanguage`、`trimPunctuation`（非硬件） | 【确证】符号 |
| `JSHttpBridgeProxy` | 0 | 未匹配到 `JQFunctionCallbackInfo` 形态符号（可能为信号/回调形态，【未知】方法全表） | 【确证】0 匹配；【未知】语义 |

- 【确证】上表“方法数”仅统计 `_ZN<len>JS<类><len><方法>ER22JQFunctionCallbackInfo` 形态的符号：合计 300 条、去重方法名 281 个。同一名字可被多类共享。`numbers.json` 的 `jsapi_core_methods=493` 采用“dynsym 去重方法名”口径，与本卡口径不同，不可直接比较（§10 Proposal）。
- 【确证】另一支：`oem/secondary/etc/miniapp/jsapis/libjsapi_export.so`（575,416 B）与 `usr/lib/libjsapi_proxy.so`（657,304 B）存在（numbers.json：10 类 / 122 方法）；本卡未展开。
- 【确证】L0-04 已记录 `JSGlobalProxy::setImageDataBuffer %zu`、`releaseImageDataBuffer`、`notifyHeadCameraViewStatus` 字符串（共享帧缓冲相关）；其底层缓冲机制（dma-buf/ION/共享内存段名）本卡未见直接证据 → 【未知】。

### 9.2 SoC 块 → 内核 → 用户态 → 上层 API 映射

| SoC 块 | 内核驱动/节点 | 用户态库（在盘） | 上层 API（JS/native） | 置信 |
|---|---|---|---|---|
| CPU 4×A53 | `cpufreq-dt`（policy0）/`psci-cpuidle` | glibc/QuickJS（falcon） | 无独立 JS 调频 API；JS 逻辑本身运行在 A53；falcon jq 组存在 `process.exec`（`evidence/L3-01/jsapi_table.json`）→ 若启用可触达 shell/sysfs | 【确证】各组件；【推断】触达路径；【未知】是否对小程序开放 |
| NPU | RKNPU v0.9.1（/dev/dri/card1） | `librknnrt.so`（两处）、`librknn_api.so` | 无 JS 直调；由 OCR/识别等 native 服务/库调用（模型与调用链归 L6-05）；`JSHeadCameraProxy` 仅到摄像头 | 【确证】节点/库；【推断】调用归属；【未知】完整调用链 |
| GPU | DT disabled；无驱动 | 无 libmali/GLES/EGL/Vulkan | 无 | 【确证】 |
| 显示（VOP2/DSI） | `rockchip-vop2`、`dw-mipi-dsi-rockchip`、DRM `card0` | libdrm；miniapp 为 DRM master（dri clients：miniapp 222） | `JSBrightnessProxy`（setBrightness/screenOnOff/keepScreenOn…）、`JSGlobalProxy` 的亮度/熄屏方法 | 【确证】节点/库/符号；【推断】brightness 走 backlight/sysfs、screenOnOff 走 DRM |
| 音频（SAI/PDM/CODEC） | `rockchip-sai`、`rockchip-pdm`、`rk817-codec`、ALSA | ALSA libs | `JSSoundPlayerProxy`（12）、`JSVolumenessProxy`（5） | 【确证】节点/符号；【推断】经 ALSA |
| 摄像头链路 | rkcif/rkisp/csi2-dphy（see L0-04） | — | `JSHeadCameraProxy`（见 L0-04） | 【确证】符号；详见 L0-04 |
| GSensor | i2c-0 0x26 `gs_mir3da`（driver mir3da；模块 `gs_da267`） | — | `JSGsensornessProxy`（10） | 【确证】总线设备/符号；【推断】对应关系 |
| WiFi | `mmc@ff890000` SDIO → `bes2600`（模块 bes2600/mac80211/cfg80211） | wpa_supplicant 等 | `JSWifiProxy`（14） | 【确证】驱动/模块/符号；【推断】API→wpa |
| 蓝牙 | `hci_uart`、`rfcomm`、`bluetooth` 模块（UART 通道未在 DT 单列） | BlueZ | `JSBlueToothProxy`（20） | 【确证】模块/符号；【推断】 |
| 运动/按键/电源键 | rk817-pwrkey、adc-keys、led_control 输入设备 | — | `JSButtonEventModuleProxy`（4） | 【确证】输入设备；【推断】 |
| 系统信息/看门狗 | `dw_wdt`、sysfs、`/proc` | — | `JSystemInfoProxy`（29）、`JSGlobalProxy.feedWatchdog` | 【确证】符号；【推断】 |
| LTE/Telephony | 未发现对应 DT 节点/驱动 | — | `JSLteProxy`（12）、`JSTelProxy`（37） | 【未知】硬件通路 |

### 9.3 能力边界

- 【确证】能做（本卡范围内有证据）：
  - 4 核 Cortex-A53，6 档频点至 1416 MHz（`cpufreq-dt`，用户态可写 `scaling_setspeed`，当前 governor=userspace）；
  - NPU 6 档 300–800 MHz，RKNPU v0.9.1，IOMMU 开启，DRM card1/renderD129，debugfs 可观测 power/reset/freq/volt/load（采集时已见业务拉起至 800 MHz / 900 mV 后回落）；
  - DMC 4 档 324–1272 MHz、DFI、29 个 QoS syscon、`rockchip,bus`（SMC busfreq）；
  - RGA2（hw 3.6.92812）、JPEGD、VDEC（rkvdec2）、VOP2+DSI 显示（480x960p60，miniapp 为 DRM master）、5 个 IOMMU；
  - 42 个已加载模块与 57 个 status=okay 的 DT 节点（I2C×4、UART1、eMMC、SDIO、USB、GPIO×5、SARADC、TSADC、PWM、SAI、PDM 等）。
- 【确证】受限/不可用：
  - GPU：DT disabled、无设备/驱动/PM 域设备/用户态 GL 栈 → 不可用；
  - VEPU：无独立 DT 设备，PM 域 `vepu` off-0 → 无硬件编码器节点；
  - rkcif/rkisp 的 IOMMU 被禁用（dmesg：iommu is disabled, using non-iommu buffers）；
  - DT disabled：`serial@ff210000`（但被 earlycon 引用）、`spi@ff220000`、`i2c@ffa20000`、`i2c@ffa30000`、`iommu@ff36f000/ff3e0800/ff3f7f00`、`gpu@ff320000`；
  - 热管理只有 `step_wise` + `thermal-cpufreq-0`（无 GPU 冷却设备）；trip 点未取到；
  - 内存 1 GiB，其中 CMA 128 MiB（112 MiB ISP 专用 + 16 MiB 默认）、ramoops/atf-shm 保留；Swap 512 MiB；
  - DMC 运行时上限 1272 MHz（DT OPP 表只有 1.56 GHz 条目，二者关系未知）。
- 【确证】JS 侧边界（限定于已扫描的 16 个类、`JQFunctionCallbackInfo` 形态方法名）：未见 CPU 调频、GPU、NPU 直调、总线/IOMMU/热管理的 JS API；能触达的是亮度/声音/摄像头/传感器/无线/系统信息这类封装接口（【推断】）。`JSGlobalProxy` 有 `execShell`、`feedWatchdog`、`reboot`、`powerOff` 等方法名（权限与可用性【未知】）；falcon jq 组有 `process.exec`（`evidence/L3-01/jsapi_table.json`），若小程序可调用则构成“JS → 任意 shell → sysfs”的高风险路径，本卡未验证其开放条件 → 【未知】。

## 10. 数字口径（与 numbers.json 核对）与 Proposal

| token | 值 | 来源 | 复算方法 | 备注 |
|---|---|---|---|---|
| `inventory_files` | 4035 | numbers.json verified-m1 | inventory.json items（t=f） | 一致 |
| `inventory_symlinks` | 1114 | numbers.json verified-m1 | inventory.json links | 一致 |
| `inventory_bytes` | 2308723547 | numbers.json verified-m1 | sum s | 一致 |
| `jsapi_core_classes` | 16 | numbers.json seed | `grep -aoE '_ZTV[0-9]+JS[A-Za-z]+Proxy'` 去重 = 16 | 一致（纯字符串另见 JSUserCenterProxy） |
| `jsapi_core_methods` | 493 | numbers.json seed | 本卡仅符号抽样：`JQFunctionCallbackInfo` 形态 300 条 / 281 去重名 | 口径不同，不可比 |
| `l0_01_modules_loaded`（提案） | 42 | meta/modules.txt 与运行态 `/proc/modules` | `grep -c . /proc/modules` = 42 | 新增 |
| `l0_01_clk_summary_rows`（提案） | 383 | out1 | `wc -l < /sys/kernel/debug/clk/clk_summary` | 新增 |
| `l0_01_dt_compat_entries`（提案） | 169 | out5 | 深度 1–3 compatible 行数 | 新增 |
| `l0_01_dt_status_nodes`（提案） | 65（57 okay / 8 disabled） | out4 | 顶层带 status 节点计数 | 新增 |
| `l0_01_qos_nodes`（提案） | 29 | out5 | `qos@` 前缀计数 | 新增 |
| `l0_01_iommu_nodes`（提案） | 8（okay 5 / disabled 3） | out5/out4 | `iommu@` 计数 + status | 新增 |
| `l0_01_pm_domains`（提案） | 8 | out1 pm_genpd_summary | 域行计数 | 新增 |
| `l0_01_cpu_cores`（提案） | 4 | cpuinfo / DT | `nproc` = 4；cpus/cpu@0..3 | 新增 |
| `l0_01_cpu_opp_freqs_khz`（提案） | 6 档（408000…1416000） | out1 cpufreq | scaling_available_frequencies | 新增 |
| `l0_01_npu_opp_freqs_hz`（提案） | 6 档（300000000…800000000） | out1 devfreq | available_frequencies | 新增 |
| `l0_01_dmc_freqs_hz`（提案） | 4 档（324000000…1272000000） | out1 devfreq | available_frequencies | 新增 |
| `l0_01_gpu_opp_freqs_hz`（提案） | 5 档（300000000…700000000，DT only） | out2 gpu-opp-table | opp-hz 解码 | 新增；GPU disabled |
| `l0_01_thermal_zones`（提案） | 2（soc-thermal / battery） | out1 | /sys/class/thermal/thermal_zone* | 新增 |

- 【确证】本卡实测的 `inventory_files/links/bytes`、`jsapi_core_classes` 与 numbers.json 一致；未发现数值冲突需要登记。
- Proposal: numbers.json 新增 `l0_01_cpu_cores = 4`、`l0_01_cpu_opp_freqs_khz = [408000,600000,816000,1008000,1200000,1416000]`（source: evidence/L0-01/out1_live_soc_sysfs.txt；method: /sys/devices/system/cpu/cpufreq/policy0/*；snapshot: SNAP-2026-12-15）。
- Proposal: numbers.json 新增 `l0_01_npu_opp_freqs_hz = [300000000,400000000,500000000,600000000,700000000,800000000]`、`l0_01_dmc_freqs_hz = [324000000,528000000,780000000,1272000000]`、`l0_01_gpu_opp_freqs_hz = [300000000,400000000,500000000,600000000,700000000]`（GPU OPP 仅 DT，status=disabled；source: evidence/L0-01/out1、out2；same snapshot）。
- Proposal: numbers.json 新增 `l0_01_modules_loaded = 42`、`l0_01_clk_summary_rows = 383`、`l0_01_pm_domains = 8`、`l0_01_thermal_zones = 2`（source: evidence/L0-01；method: wc -l / 域行计数；same snapshot）。
- Proposal: numbers.json 新增 `l0_01_dt_compat_entries = 169`、`l0_01_dt_status_nodes = 65`（okay 57 / disabled 8）、`l0_01_qos_nodes = 29`、`l0_01_iommu_nodes = 8`（okay 5 / disabled 3）（source: evidence/L0-01/out4、out5、out3_derived.json；method: DT 深度 1–3 路径展开计数；same snapshot）。
- Proposal: numbers.json `jsapi_core_methods = 493` 建议在 source/method 注明口径为「libjsapi_export_core.so dynsym 去重方法名」；本卡按 `JQFunctionCallbackInfo` 符号形态抽样得 300 条符号 / 281 个去重名，两者不可直接比对（非数值冲突）。
- Proposal: numbers.json 新增 `l0_01_gpu_enabled = false`（或术语表条目）——`gpu@ff320000` DT status=disabled、无驱动绑定、无用户态 GL 栈；source: evidence/L0-01/out2、out4、out6；same snapshot。
- Proposal: conflicts.md 可选登记（open，供整合编辑裁定）：①DT `dmc-opp-table` 仅 `opp-1560000000`，而运行时 devfreq 上限 1272000000 Hz；②`gpu@ff320000` 节点存在且带 5 档 OPP，但 status=disabled。两项均为“静态配置 vs 运行态”不一致，本卡标为【未知】。

## 11. 未确认清单（unknowns）

| # | 未知项 | 为何未确认 | 关闭方式 |
|---|---|---|---|
| U1 | NPU 实测算力/推理时延；两处 `librknnrt.so` 哪份被加载 | 只读快照，未跑模型；debugfs load=0% 为单次采样 | 受控跑模型并同时 perf/debugfs 采样；`/proc/<pid>/maps` 查实际映射 |
| U2 | GPU 被 DT 置 disabled 的原因；Mali 驱动是否编译进内核 | 无板级文档；DT disabled 节点不出 platform device | 反汇编 vmlinux/boot_a；或厂商配置；受控写 DT overlay 不适用本快照 |
| U3 | DT `dmc-opp-table` 仅 1.56 GHz vs 运行时 1272 MHz 上限的映射关系 | DMC 速率来自驱动/ATF，DT 表未含运行档 | 读 rockchip-dmc 源码/反汇编；查 ATF 交互 |
| U4 | `rockchip,soc-bus-table` 二进制内容；busfreq 实际带宽/时延收益 | 仅见节点属性；未解码；未做带宽实验 | 解码表 + 受控带宽/时延实验 |
| U5 | `cpufreq governor=userspace` 由哪个进程写 `scaling_setspeed`；`dmc` governor=userspace 同问 | ps 快照未见明显调频服务；未 strace | strace/inotify 监听 sysfs 写入；或全量 ps+fd |
| U6 | thermal_zone0 的 trip_point 阈值 | sysfs 读回为空 | 查 DT thermal-zones 二进制节点或驱动源码 |
| U7 | DDR 类型 LPDDR4 | 仅板名 `ORANGE LP4 V10` 与术语表板型可推；DT/驱动无类型属性 | 查 DDR 控制器寄存器/ATF 日志或 BOM |
| U8 | `JSLteProxy`/`JSTelProxy` 的硬件通路；`process.exec`/`execShell` 是否对小程序开放 | 未见 modem 的 DT 节点/驱动；未调用 API | 调用测试/权限审计；L3/L8 桶配合 |
| U9 | CPU 缓存层级与容量 | `/sys/.../cpu0/cache` 为空；dmesg 报 Unable to detect cache hierarchy | 读 CTR/CLIDR 寄存器或内核源码 |
| — | 覆盖说明（非未知） | — | 已覆盖：SNAP-2026-12-15 的 DT（compat 169、status 65、关键节点属性）、/proc/cpuinfo、/proc/interrupts、/proc/iomem、/proc/modules、/sys cpufreq/devfreq/thermal、debugfs(rknpu/clk/pm_genpd/opp/dri)、platform 设备-驱动绑定、i2c/spi、inventory 关键库。未覆盖：负载与写入实验、驱动源码、bootloader/ATF 内部。 |

## 12. 证据索引（完整 sha256 见 `evidence/L0-01/manifest.json`）

| 证据 ID | 文件 | 说明 |
|---|---|---|
| E-99235427b30c | `evidence/L0-01/EVIDENCE.md` | 采集条件/复现/脱敏/局限 |
| E-fd2fd354e0f7 | `evidence/L0-01/out0_meta_excerpts.txt` | 快照 meta 脱敏汇编（段头含原始 sha256） |
| E-b413054b694d | `evidence/L0-01/out1_live_soc_sysfs.txt` | 运行态只读输出 #1（CPU/时钟/互连/外设/中断/PM） |
| E-2e17c4e46f42 | `evidence/L0-01/out2_live_dt_npu.txt` | DT 属性/OPP/RKNPU debugfs/DRM/IOMMU |
| E-82747dae00a3 | `evidence/L0-01/out3_derived.json` | 派生计数与关键库哈希 |
| E-9b7a43a4a879 | `evidence/L0-01/out4_dt_status.txt` | DT status 57 okay / 8 disabled |
| E-38e9bdbb6b0d | `evidence/L0-01/out5_dt_compat.txt` | DT compatible 全量 169 |
| E-6746945cfa76 | `evidence/L0-01/out6_jsapi_surface.txt` | libjsapi_export_core.so sha256、16 类、方法符号 |
| E-08cdb1714f47 / E-4024c2470a8a / E-960deec074ce / E-ee1fd7df8cc2 | `collect_soc.sh` / `collect_soc2.sh` / `collect_soc3.sh` / `collect_soc4.sh` | 采集脚本 |
| E-2fcb2d8034a6 | `collect_jsapi_surface.sh` | JS 类/方法符号采集脚本 |
| E-a4d76481e932 / E-3f2a8588876e / E-c55f77a0b281 | `digest_meta.py` / `analyze_soc.py` / `make_manifest.py` | 复算与清单脚本 |

- 【确证】运行态采集以 `evidence/L0-01/EVIDENCE.md` 的复现命令重放；`fw_dump/meta/dmesg.txt` 为快照原始日志（本卡引用其行号，未复制进证据目录）。