#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# platform_ime_probe.py — 只读探测 rootfs_x 中承载输入法引擎/JSAPI 的平台库与拼音词典引用。
import sys, os, re, hashlib
from elftools.elf.elffile import ELFFile
root = sys.argv[1] if len(sys.argv) > 1 else 'rootfs_x'
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
for rel in ['usr/lib/libfalcon.so','etc/miniapp/jsapis/libjsapi_export_core.so','etc/miniapp/resources/ime_res/lib64/dict_pinyin.dat','etc/miniapp/resources/ime_res/lib/dict_pinyin.dat']:
    p=os.path.join(root,rel); print(rel, os.path.getsize(p), sha(p))
fal=os.path.join(root,'usr/lib/libfalcon.so')
b=open(fal,'rb').read()
for needle in [b'/etc/miniapp/resources/ime_res/lib64/dict_pinyin.dat', b'data/mini_app/user_dict.dat', b'ime_res/lib/dict_pinyin.dat']:
    idxs=[m.start() for m in re.finditer(re.escape(needle), b)]
    print('NEEDLE', needle.decode(), 'offsets', idxs[:5], 'count', len(idxs))
i=b.find(b'dict_pinyin.dat')
seg=b[max(0,i-1500):i+3000]
strs=[s.decode('latin1') for s in re.findall(rb'[\x20-\x7e]{4,}', seg)]
keys=('im.','dict','user_dict','InputMethod','IMPanel','ime_','FalconIM','InputConnection','supportChinese','greenui')
print('--- strings near dict_pinyin.dat (filtered) ---')
for s in strs:
    if any(k.lower() in s.lower() for k in keys): print('  ', s[:200])
print('--- dynsym counts ---')
with open(fal,'rb') as f:
    e=ELFFile(f); dyn=e.get_section_by_name('.dynsym'); names=[s.name for s in dyn.iter_symbols()]
print('libfalcon dynsym', len(names))
for pat in ['_ZN10ime_pinyin','ime_pinyin','_ZN2im13FalconIMPanel','_ZN2im11IMPanelRoot','_ZN2im11FalconIMApp','_ZN7greenui15InputMethodImpl','_ZN7greenui16InputMethodProxy','_ZN7greenui19GlobalGesture']:
    print(' ', pat, sum(1 for n in names if pat in n))
with open(os.path.join(root,'etc/miniapp/jsapis/libjsapi_export_core.so'),'rb') as f:
    e=ELFFile(f); dyn=e.get_section_by_name('.dynsym'); names=[s.name for s in dyn.iter_symbols()]
print('libjsapi_export_core dynsym', len(names))
for pat in ['JSGlobalProxy','JSBrightnessProxy','JSButtonEventModuleProxy','JSSoundPlayerProxy','JSVolumenessProxy','JSLogManagerProxy']:
    print(' ', pat, sum(1 for n in names if pat in n))
print('--- libfalcon referenced paths (ime) ---')
for s in strs:
    if '/' in s and ('ime' in s or 'dict' in s): print('  ', s[:200])