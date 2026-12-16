#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""so_strings.py - L5-25 包内两个 .so 的只读可打印字符串筛选（纯标准库，直接读 .amr zip）。
输出 so_strings.json。过滤：不输出 _Z 符号、NEEDED 库名、拼音串、以及任何厂商构建路径原值（仅计数）。"""
import os, re, json, hashlib, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
AMR = os.environ.get('L525_AMR') or os.path.normpath(os.path.join(HERE, '..', '..', '..', 'vault_evidence_raw', 'L5-25', '8001736586947101.amr'))
OUT = os.path.join(HERE, 'so_strings.json')
BUILD_MARKERS = ('/data1/', 'workspace', 'Orange_Package', '/app/dal/', '/app/yd-', '/app/output/', 'yd-gui-core', '/release/usr/lib', 'libbreakpad')
RX = re.compile(rb'[\x20-\x7e]{4,}')
out = {}
z = zipfile.ZipFile(AMR)
for n in sorted(x for x in z.namelist() if x.endswith('.so')):
    b = z.read(n)
    raw = [m.decode('latin1') for m in RX.findall(b)]
    keep = []; build_redacted = 0; pinyin_like = 0; libs = 0; syms = 0
    for s in raw:
        if any(mk in s for mk in BUILD_MARKERS):
            build_redacted += 1; continue
        if len(s) > 80: pinyin_like += 1; continue
        if s.startswith('_Z') or s in ('__bss_start','_edata','_end','__end__','__bss_start__','__bss_end__','_bss_end__'):
            syms += 1; continue
        if s.endswith('.so') or re.match(r'^lib[a-z0-9_.-]+\.so\.\d+$', s):
            libs += 1; continue
        if s.startswith('GLIBC_') or s.startswith('GLIBCXX_') or s.startswith('GCC_') or s.startswith('CXXABI_'):
            continue
        keep.append(s)
    out[os.path.basename(n)] = {
        'size': len(b), 'sha256': hashlib.sha256(b).hexdigest(),
        'strings_total': len(raw), 'strings_published': len(keep),
        'redacted': {'build_path_strings': build_redacted, 'long_strings': pinyin_like, 'symbols': syms, 'libnames': libs},
        'strings': sorted(set(keep)),
    }
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k, v in out.items():
    print('===', k, 'total', v['strings_total'], 'pub', v['strings_published'], v['redacted'])
    print(' | '.join(v['strings']))
