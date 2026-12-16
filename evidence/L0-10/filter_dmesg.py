#!/usr/bin/env python3
# Filter boot-time driver probe lines from a recorded dmesg; drop sensitive identifiers.
# Usage: python filter_dmesg.py <dmesg.txt> <out.txt>
import re, sys
src, dst = sys.argv[1], sys.argv[2]
lines = open(src, encoding='utf-8', errors='replace').read().splitlines()
ts_re = re.compile(r'^\[\s*([0-9.]+)\]')
def ts(l):
    m = ts_re.match(l)
    return float(m.group(1)) if m else 1e9
drop = re.compile(r'(rk817-bat:|wlan0:|rk817_bat|rkcif_update_sensor_info|rkcif_scale_set_fmt|MAC|mac_addr|mac address|Serial\s*:|serialno|crng|random:|(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2})', re.I)
kw = re.compile(r'(probe|driver|registered|initiali[sz]ed|bound|attached|created|found|detected|version|compatible|failed|error|warning|denied|not found|missing|setup|rk8|bes2600|hyn|gc05a2|sc2356|dw9714|husb320|rfkill|mmc|panel|backlight|asoc|sai|dwc3|xhci|typec|tcpci|rga|rkvdec|jpeg|npu|isp|rkcif|mipi|iommu|pinctrl|regulator|input:|thermal|watchdog|usb)', re.I)
out = []
for l in lines:
    if ts(l) > 12.0: continue
    if drop.search(l): continue
    if not kw.search(l): continue
    out.append(l)
open(dst, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
print('input_lines=%d selected=%d' % (len(lines), len(out)))