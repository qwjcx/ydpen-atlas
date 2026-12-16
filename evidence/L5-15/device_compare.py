#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""device_compare.py - compare preset .so against the installed (renamed/rebuilt) pair.
Usage: python3 device_compare.py <preset_elf_report.json> <device_elf_report.json> <out.json>"""
import sys, json, os
p = json.load(open(sys.argv[1], encoding='utf-8'))
d = json.load(open(sys.argv[2], encoding='utf-8'))
pk = sorted(p.keys()); dk = sorted(d.keys())
# pair jsapi with jsapi, business with business
def pick(dd, token):
    for k in dd:
        if token in k: return k
    return None
out = {'pairs': []}
for token in ('jsapi', 'business'):
    a = p[pick(p, token)]; b = d[pick(d, token)]
    an = set(s['name'] for s in a['dynsym']); bn = set(s['name'] for s in b['dynsym'])
    out['pairs'].append(dict(
        kind=token, preset=pick(p, token), device=pick(d, token),
        preset_bytes=a['size'], device_bytes=b['size'],
        preset_sha256=a['sha256'], device_sha256=b['sha256'],
        preset_summary=a['summary'], device_summary=b['summary'],
        preset_needed=len(a['needed']), device_needed=len(b['needed']),
        preset_soname=a.get('soname'), device_soname=b.get('soname'),
        preset_runpath=a.get('runpath'), device_runpath=b.get('runpath'),
        dynsym_names_only_preset=sorted(an-bn), dynsym_names_only_device=sorted(bn-an),
        jsapi_equal=(a.get('jsapi') == b.get('jsapi')),
        needed_only_preset=sorted(set(a['needed'])-set(b['needed'])),
        needed_only_device=sorted(set(b['needed'])-set(a['needed'])),
    ))
json.dump(out, open(sys.argv[3],'w',encoding='utf-8'), ensure_ascii=False, indent=1)
for x in out['pairs']:
    print(x['kind'], x['preset_bytes'], '->', x['device_bytes'], 'summary_equal', x['preset_summary']==x['device_summary'],
          'dynsym_diff', len(x['dynsym_names_only_preset'])+len(x['dynsym_names_only_device']), 'jsapi_equal', x['jsapi_equal'],
          'needed_diff', x['needed_only_preset'], x['needed_only_device'])
