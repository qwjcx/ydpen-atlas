#!/usr/bin/env python3
"""L0-01 derived counts from collected evidence. Run: python evidence/L0-01/analyze_soc.py"""
import json, re, sys
from pathlib import Path
EV = Path(__file__).resolve().parent
ROOT = EV.parents[1]
META = ROOT.parent / 'fw_dump' / 'meta'
out = {}
def rd(p): return p.read_text(encoding='utf-8', errors='replace')
mods = [l.split()[0] for l in rd(META/'modules.txt').splitlines() if l.strip()]
out['modules_loaded'] = {'count': len(mods), 'names': mods}
dtc = rd(EV/'out5_dt_compat.txt')
compat = re.findall(r'^([^ |]+) \| (.+)$', dtc.split('===== dt_compat =====')[1], re.M)
top = [n for n,_ in compat if '/' not in n]
qos = [n for n,_ in compat if n.startswith('qos@')]
iommu_dt = [n for n,_ in compat if n.startswith('iommu@')]
out['dt_compat'] = {'total': len(compat), 'top_level': len(top), 'qos_syscon_nodes': len(qos)}
dtst = rd(EV/'out4_dt_status.txt')
status = dict(re.findall(r'^([^ |]+) \| (okay|disabled)\s*$', dtst.split('===== dt_top_status =====')[1], re.M))
out['dt_status'] = {'okay': sorted(k for k,v in status.items() if v=='okay'), 'disabled': sorted(k for k,v in status.items() if v=='disabled'), 'okay_count': sum(1 for v in status.values() if v=='okay'), 'disabled_count': sum(1 for v in status.values() if v=='disabled')}
out['dt_iommu_nodes'] = iommu_dt
o1 = rd(EV/'out1_live_soc_sysfs.txt')
out['cpufreq_available_khz'] = re.search(r'scaling_available_frequencies: ([0-9 ]+)', o1).group(1).split()
out['cpu_governor'] = re.search(r'scaling_governor: (\w+)', o1).group(1)
m = re.search(r'platform-ff300000\.npu\n((?:\s+\d+.*\n)+)', o1)
out['opp_summary_npu'] = [l.split()[:3] for l in m.group(1).strip().splitlines()]
m = re.search(r'cpu0\n((?:\s+\d+.*\n)+)', o1)
out['opp_summary_cpu'] = [l.split()[:3] for l in m.group(1).strip().splitlines()]
m = re.search(r'platform-dmc\n((?:\s+\d+.*\n)+)', o1)
out['opp_summary_dmc'] = [l.split()[:3] for l in m.group(1).strip().splitlines()]
inv = json.loads(rd(ROOT/'inventory.json'))
items = inv['items']
want = ['/librknnrt.so', '/librknn_api.so', 'librga.so.2.1.0', 'librockchip_mpp.so.0', 'libdrm.so.2.4.0', 'libjsapi_export_core.so', '/librockchip_vpu.so.0']
out['libs'] = {it['p']: {'s': it['s'], 'h': it.get('h'), 't': it['t']} for it in items if any(it['p'].endswith(w) for w in want)}
out['inventory_totals'] = {'files': inv.get('files'), 'links': inv.get('links'), 'bytes': inv.get('bytes')}
txt = json.dumps(out, ensure_ascii=False, indent=1)
(EV/'out3_derived.json').write_text(txt + '\n', encoding='utf-8')
print('modules_loaded:', out['modules_loaded']['count'])
print('dt_compat total/top:', out['dt_compat']['total'], out['dt_compat']['top_level'], 'qos:', out['dt_compat']['qos_syscon_nodes'])
print('dt status okay/disabled:', out['dt_status']['okay_count'], out['dt_status']['disabled_count'], out['dt_status']['disabled'])
print('cpufreq:', out['cpufreq_available_khz'], out['cpu_governor'])
print('npu opp:', out['opp_summary_npu'])
print('cpu opp:', out['opp_summary_cpu'])
print('dmc opp:', out['opp_summary_dmc'])
print('libs:', json.dumps(out['libs'], ensure_ascii=False, indent=1))