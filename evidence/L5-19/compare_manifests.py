#!/usr/bin/env python3
"""Compare installed (2.8.11, device manifest.json) with the preset snapshot (2.8.10, .amr manifest.json).
Reads temp working copies only (paths from TEMP env). Writes installed_manifest_compare.txt next to this script."""
import json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(os.environ.get('TEMP', ''), 'w6-l519')
inst = json.load(open(os.path.join(TMP, 'device_manifest.json'), encoding='utf-8'))
pre = json.load(open(os.path.join(TMP, 'unpacked', 'manifest.json'), encoding='utf-8'))
L = []
A = L.append
A('L5-19 小P老师: 预设包 2.8.10 (8001707294117702.amr) vs 设备已安装 b/ manifest.json')
A('top_keys installed=%s preset=%s' % (list(inst.keys()), list(pre.keys())))
for k in ('appName', 'version', 'appid', 'icon', 'quickjs', 'meta'):
    A('%s: installed=%s preset=%s' % (k, json.dumps(inst.get(k), ensure_ascii=False), json.dumps(pre.get(k), ensure_ascii=False)))
pi = inst.get('props', {}); pp = pre.get('props', {})
A('props_equal=%s keys=%s' % (pi == pp, list(pi.keys())))
for k in sorted(set(pi) | set(pp)):
    if pi.get(k) != pp.get(k):
        A('PROP_DIFF %s | installed=%s | preset=%s' % (k, json.dumps(pi.get(k), ensure_ascii=False)[:400], json.dumps(pp.get(k), ensure_ascii=False)[:400]))
ci = inst['cert']; cp = pre['cert']
A('cert_entries installed=%d preset=%d' % (len(ci), len(cp)))
only_i = sorted(set(ci) - set(cp)); only_p = sorted(set(cp) - set(ci))
A('only_installed=%d' % len(only_i))
for k in only_i: A('  + %s size=%d' % (k, ci[k]['size']))
A('only_preset=%d' % len(only_p))
for k in only_p: A('  - %s size=%d' % (k, cp[k]['size']))
changed = sorted(k for k in set(ci) & set(cp) if ci[k] != cp[k])
A('changed=%d' % len(changed))
for k in changed:
    A('  ~ %s preset=(size=%d md5=%s) installed=(size=%d md5=%s)' % (k, cp[k]['size'], cp[k]['md5'], ci[k]['size'], ci[k]['md5']))
A('cert_size_sum installed=%d preset=%d' % (sum(v['size'] for v in ci.values()), sum(v['size'] for v in cp.values())))
ext = lambda k: (k.rsplit('.', 1)[-1] if '.' in k.split('/')[-1] else '(noext)')
A('cert_ext installed=%s' % dict(collections.Counter(ext(k) for k in ci)))
A('cert_ext preset=%s' % dict(collections.Counter(ext(k) for k in cp)))
A('installed_manifest_bytes=%d preset_manifest_bytes=%d' % (os.path.getsize(os.path.join(TMP, 'device_manifest.json')), os.path.getsize(os.path.join(TMP, 'unpacked', 'manifest.json'))))
open(os.path.join(HERE, 'installed_manifest_compare.txt'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('OK lines', len(L))
