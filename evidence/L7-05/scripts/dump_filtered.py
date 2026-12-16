#!/usr/bin/env python3
# Dump filtered printable strings (>=5 chars) + offset from selected rootfs files.
# Run with sudo on the analysis server; ROOTFS_X overrides the tree path.
import os, re, sys, json
ROOT = os.environ['ROOTFS_X']
OUT = os.environ['OUT']
os.makedirs(OUT, exist_ok=True)
RX = re.compile(rb'[\x20-\x7e]{5,}')
JOBS = {
 'libyddal_business_core_logrep': ('oem/YoudaoDictPen/output/libs/libyddal_business_core.so', r'log|report|upload|track|collect|monitor|statistic|spy|rlogs|ziplog|sdk-log'),
 'libyddal_business_logrep': ('oem/YoudaoDictPen/output/libs/libyddal_business.so', r'log|report|upload|track|collect|monitor|statistic|spy|rlogs|ziplog|sdk-log'),
 'libyddal_base_core_logrep': ('oem/YoudaoDictPen/output/libs/libyddal_base_core.so', r'log|report|upload|track|collect|monitor|statistic|spy|rlogs|ziplog|sdk-log'),
 'libjsapi_export_core_logrep': ('etc/miniapp/jsapis/libjsapi_export_core.so', r'log|report|upload|track|collect|monitor|statistic|spy|rlogs|ziplog'),
 'libydhal_logging': ('usr/lib/libydhal_logging.so', r'.'),
 'hal_log': ('usr/bin/hal-log', r'.'),
}
for name, (rel, pat) in JOBS.items():
    p = os.path.join(ROOT, rel)
    data = open(p, 'rb').read()
    kw = re.compile(pat, re.I)
    seen = {}
    for m in RX.finditer(data):
        s = m.group().decode('latin-1')
        if kw.search(s) and s not in seen: seen[s] = m.start()
    with open(os.path.join(OUT, name + '.txt'), 'w') as f:
        f.write('# file: {}  bytes: {}  unique_hits: {}\n'.format(rel, len(data), len(seen)))
        for s, off in sorted(seen.items(), key=lambda kv: kv[1]):
            f.write('{:08x} {}\n'.format(off, s))
    print(name, len(data), len(seen))