#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# platform_jsapi.py — 只读解析 rootfs_x 中 libjsapi_export_core.so 的 dynsym，按本 app 使用的 6 个 JSAPI 类分组并 demangle。
import sys, json, re, subprocess
from elftools.elf.elffile import ELFFile
root = sys.argv[1] if len(sys.argv) > 1 else 'rootfs_x'
so = root + '/etc/miniapp/jsapis/libjsapi_export_core.so'
classes = ['JSGlobalProxy','JSBrightnessProxy','JSButtonEventModuleProxy','JSSoundPlayerProxy','JSVolumenessProxy','JSLogManagerProxy']
with open(so,'rb') as f:
    e = ELFFile(f)
    dyn = e.get_section_by_name('.dynsym')
    syms = [s for s in dyn.iter_symbols() if s.name]
raw = [s.name for s in syms if any(('_ZN'+str(len(c))+c) in s.name for c in classes)]
dem = subprocess.run(['c++filt'], input='\n'.join(raw).encode(), stdout=subprocess.PIPE).stdout.decode('utf-8','replace').splitlines()
out = {}
for c in classes:
    hits = sorted(set(d for d in dem if d.startswith(c+'::')))
    methods = sorted(set(re.sub(r'^.*?'+re.escape(c)+r'::', '', d).split('(')[0] for d in hits if c+'::' in d))
    out[c] = {'demangled_symbols': len(hits), 'methods': methods}
# raw evidence pairs kept compact (demangled, filtered to class::method forms)
out['_symbol_counts'] = {'dynsym_total': len(syms), 'class_related_raw': len(raw), 'classes': len(classes)}
print(json.dumps(out, ensure_ascii=False, indent=1))