#!/usr/bin/env python3
# Summarize L0-10 probe output (out1_dt_buses.txt). Read-only analysis.
# Usage: python analyze_probe.py out1_dt_buses.txt > out4_summary.txt
import sys, collections, re
p = sys.argv[1]
lines = open(p, encoding='utf-8').read().splitlines()
sec = {}; cur = None
for ln in lines:
    if ln.startswith('## '): cur = ln[3:]; sec[cur] = []
    elif cur is not None: sec[cur].append(ln)
dt = [l.split('|') for l in sec['dt_nodes'][1:] if l]
bd = [l.split('|') for l in sec['bus_devices'][1:] if l]
drv = [l.split('|', 2) for l in sec['bus_drivers'][1:] if l]
print('== dt nodes:', len(dt))
print('status:', dict(collections.Counter(r[2] or '(none)' for r in dt)))
print('compatible first token:', dict(collections.Counter(r[1].split(';')[0].split(',')[0] for r in dt).most_common(12)))
print('== dt root:', sec['dt_root'])
print('== bus devices:')
by = collections.Counter(r[0] for r in bd); bound = collections.Counter(r[0] for r in bd if r[2])
for b in sorted(by): print('  %-14s devices=%-3d driven=%d' % (b, by[b], bound[b]))
print('  TOTAL devices=%d driven=%d' % (len(bd), sum(bound.values())))
print('== registered drivers per bus:')
dby = collections.Counter(r[0] for r in drv)
dbound = collections.Counter()
for r in drv:
    if r[2].strip(): dbound[r[0]] += 1
for b in sorted(dby): print('  %-14s registered=%-3d with_bound_device=%d' % (b, dby[b], dbound[b]))
print('  TOTAL registered=%d with_bound_device=%d' % (len(drv), sum(dbound.values())))
print('== platform devices without driver: %d' % sum(1 for r in bd if r[0]=='platform' and not r[2]))
for r in bd:
    if r[0]=='platform' and not r[2] and r[4] and 'syscon' not in (r[3] or '') and 'qos' not in r[4]:
        print('  ', r[1], r[4])
print('== i2c devices:')
for r in bd:
    if r[0]=='i2c': print('  ', r[1], '|', r[2] or '(adapter/none)', '|', r[4])
print('== sdio/usb/typec/mipi-dsi/mmc/gpio/amba/scmi driven:')
for r in bd:
    if r[0] in ('sdio','usb','typec','mipi-dsi','mmc','gpio','amba','scmi_protocol') and r[2]:
        print('  ', r[0], r[1], '->', r[2])
print('== disabled DT nodes:')
for r in dt:
    if r[2]=='disabled': print('  ', r[0].replace('/proc/device-tree',''), r[1])
matched = set(r[4] for r in bd if r[4])
infra = ('syscon','simple-bus','operating-points-v2','rockchip,rk3562-clock-gate-link','fixed-clock','rockchip,clk-out','arm,primecell','arm,idle-state','arm,psci-1.0','arm,gic-400','rockchip,rk3562-pinctrl','rockchip,gpio-bank','rockchip,rk3562-pmu','rockchip,rk3562-power-controller','rockchip,system-monitor','rockchip,rk3562-cru','rockchip,pm-rk3562','arm,scmi-smc','rockchip,debug','shared-dma-pool','ramoops','rockchip,drm-logo','rockchip,drm-cubic-lut','arm,cortex-a53-pmu','arm,armv8-timer','rockchip,rk3562-timer','rockchip,rk3562-orange-v10','rockchip,rk3562','arms,scmi-shmem','arm,scmi-shmem','rockchip,rk3562-bus','rockchip,rk3562-dfi','rockchip,rk3562-dmc','rockchip,rk3562-dma','rockchip,rk3562-uart','simple-audio-card','rockchip,rk3562-rkisp','rockchip,rkisp-vir')
print('== DT compatible nodes (not disabled) with no bus of_node match, infra filtered:')
for r in dt:
    path = r[0].replace('/proc/device-tree','')
    if r[2]=='disabled' or path in matched: continue
    if any(s in r[1] for s in infra): continue
    print('  ', path, '|', r[1], '| status=%s' % (r[2] or '(none)'))
print('== classes:')
for l in sec['classes']:
    parts = l.split('|', 2)
    print('  ', parts[1], ':', (parts[2].split()[:8] if len(parts)>2 else []), ('...(%d)' % len(parts[2].split()) if len(parts)>2 and len(parts[2].split())>8 else ''))