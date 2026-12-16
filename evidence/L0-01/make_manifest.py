#!/usr/bin/env python3
"""Build manifest.json for evidence/L0-01 (E-id = E-<sha256[:12]>)."""
import hashlib, json
from datetime import datetime
from pathlib import Path
EV = Path(__file__).resolve().parent
ROOT = EV.parents[1]
REPO = ROOT
desc = {
 'EVIDENCE.md': ('doc', 'recorded', '本桶证据说明：采集条件、文件清单、复现命令、脱敏与局限'),
 'collect_soc.sh': ('script', 'replayable', '设备端只读采集 #1：/proc/cpuinfo、cpufreq、topology、devfreq、thermal、opp_summary、platform devices/drivers、i2c、clk_summary、interrupts、iomem、RKNPU/DRM/PM domains'),
 'collect_soc2.sh': ('script', 'replayable', '设备端只读采集 #2：DT 关键节点属性、aliases、memory/reserved-memory、OPP 表、rknpu debugfs、DRM、IOMMU、实时 dmesg 摘录'),
 'collect_soc3.sh': ('script', 'replayable', '设备端只读采集 #3：/proc/device-tree 顶层 status'),
 'collect_soc4.sh': ('script', 'replayable', '设备端只读采集 #4：/proc/device-tree compatible 全量（深度1-3）'),
 'collect_jsapi_surface.sh': ('script', 'replayable', '只读提取 libjsapi_export_core.so 的 sha256、JS*Proxy vtable 类与方法符号'),
 'digest_meta.py': ('script', 'replayable', '由 fw_dump/meta 生成脱敏汇编 out0_meta_excerpts.txt'),
 'analyze_soc.py': ('script', 'replayable', '由采集输出与 inventory.json 复算派生计数 → out3_derived.json'),
 'out0_meta_excerpts.txt': ('excerpt', 'recorded', '快照 meta 脱敏汇编（uname/version/cmdline/cpuinfo/meminfo/modules/devices/device_tree_ls/df/mounts；Serial 行已改写，段头含原始 sha256）'),
 'out1_live_soc_sysfs.txt': ('output', 'replayable', '运行态只读输出 #1：SoC/CPU/时钟/互连/中断/IOMMU/外设驱动/PM 域（单次采样）'),
 'out2_live_dt_npu.txt': ('output', 'replayable', '运行态只读输出 #2：DT 节点属性、aliases、memory/reserved-memory、OPP 表、RKNPU debugfs、DRM、实时 dmesg 摘录'),
 'out3_derived.json': ('derived', 'replayable', '派生计数：42 模块、169 DT compatible、29 qos、8 iommu、57/8 status、CPU/NPU/DMC OPP、关键库 size+sha256'),
 'out4_dt_status.txt': ('output', 'replayable', '运行态只读输出 #4：DT 顶层节点 status（57 okay / 8 disabled）'),
 'out5_dt_compat.txt': ('output', 'replayable', '运行态只读输出 #5：DT compatible 全量 169 条'),
 'out6_jsapi_surface.txt': ('output', 'replayable', '运行态只读输出 #6：libjsapi_export_core.so sha256、16 个 vtable 类、方法符号摘录'),
 'make_manifest.py': ('script', 'replayable', '生成本 manifest（E-<sha256[:12]>）的脚本'),
}
order = ['EVIDENCE.md','out0_meta_excerpts.txt','collect_soc.sh','out1_live_soc_sysfs.txt','collect_soc2.sh','out2_live_dt_npu.txt','collect_soc3.sh','out4_dt_status.txt','collect_soc4.sh','out5_dt_compat.txt','collect_jsapi_surface.sh','out6_jsapi_surface.txt','digest_meta.py','analyze_soc.py','out3_derived.json','make_manifest.py']
entries = []
for name in order:
    p = EV / name
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    kind, replay, d = desc[name]
    entries.append({'id': 'E-' + h[:12], 'sha256': h, 'path': 'evidence/L0-01/' + name, 'kind': kind, 'tier': 'Tier1', 'replay': replay, 'description': d})
m = {
 'bucket': 'L0-01', 'title': 'SoC与总线', 'rubric': 'C', 'snapshot': 'SNAP-2026-12-15',
 'captured_at': datetime.now().astimezone().isoformat(timespec='seconds'),
 'capture_condition': '设备运行态，Linux 5.10.160 #6 SMP aarch64，RK3562 ORANGE LP4 V10；root 只读 SSH（2222）执行 collect_soc*.sh / collect_jsapi_surface.sh；只读 /proc /sys / debugfs / 设备树与 dmesg，未写任何设备节点或 sysfs，未调用 miniapp API；静态基线为 SNAP-2026-12-15 meta。',
 'replay_command': 'cmd /c "ssh -i <key> -p 2222 root@<pen-ip> sh -s < collect_soc.sh > out1_live_soc_sysfs.txt 2>&1" (cwd=evidence/L0-01)',
 'address_rule': '证据 ID = E-<sha256[:12]>；sha256 为对应文件整文件哈希；path 相对仓库根。',
 'redaction': '无设备 SN（Serial 行未收入/已改写）、无完整密钥、无本机绝对路径、无内网 IP 地址；笔地址一律写 <pen-ip>。',
 'entries': entries,
}
(EV / 'manifest.json').write_text(json.dumps(m, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
for e in entries: print(e['id'], e['path'].split('/')[-1])