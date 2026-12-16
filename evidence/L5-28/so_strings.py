#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract readable strings / endpoints from the two native libs (libs/arm64-orange/*.so).
Input : $PKG_RAW or raw/pkg   Output: so_strings.txt, so_endpoints.json
Redaction: build-path lines dropped; keyid= values masked; SN-like tokens masked."""
import os, re, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('PKG_RAW') or os.path.join(HERE, 'raw', 'pkg')
KW = re.compile(r'(textbook|TextBook|module_init|registerCModule|baseUrl|book|Book|unit|Unit|block|Block|word|Word|pay|Pay|price|Price|download|Download|unzip|lrc|Lrc|score|Score|listen|Listen|dictpen|http|ws://|wss://|keyid|userId|appVersion|client=|keyfrom|imei|grade|Grade|search|Search|import|Import|migrat|EntranceExam|json|\.so$|/userdisk|/userdata|privacy|token|Token|cookie|Cookie|sign|Sign)', re.I)
URL = re.compile(r'(?:https?|wss?)://[^\s"\']{4,200}')
DOMAIN = re.compile(r'[a-z0-9.-]+\.(?:youdao\.com|163\.com|qq\.com|w3\.org|yinxiang\.com|ydstatic\.com)', re.I)
BUILD = re.compile(r'/data' + '1/' + r'|/home/' + r'ydpen/' + r'|workspace/[A-Za-z_]+_Package|/root/' + r'|/mnt/[a-z]/')
def scrub(s):
    if BUILD.search(s): return None
    s = re.sub(r'(keyid=)[^&\s]+', r'\1p****', s)
    s = re.sub(r'MEB0[0-9A-Za-z]+', 'MEB0...', s)
    s = re.sub(r'(?<![0-9a-fA-F])[0-9a-f]{32,64}(?![0-9a-fA-F])', lambda m: m.group(0)[:4] + '****', s)
    return s
def read_strings(p):
    d = open(p, 'rb').read()
    return [m.group().decode('latin1') for m in re.finditer(rb'[\x20-\x7e]{4,}', d)]
out_lines = []
endpoints = {'libs': {}}
for nm in sorted(os.listdir(os.path.join(ROOT, 'libs', 'arm64-orange'))):
    if not nm.endswith('.so'): continue
    p = os.path.join(ROOT, 'libs', 'arm64-orange', nm)
    if nm.startswith('libbusiness'): key = nm
    else: key = nm
    ss = read_strings(p)
    human = []; seen = set()
    for s in ss:
        if s in seen: continue
        if s.startswith(('_Z', 'ZN', 'NSt', 'St', '__', 'ZNK', 'ZT', 'ZTS')) or 'template' in s or 'basic_string' in s or 'placeholders' in s: continue
        if len(s) > 220: continue
        if not (KW.search(s) or s.startswith(('lib', 'http', '/', '%', 'IMG_'))): continue
        s2 = scrub(s)
        if s2 is None or s2 in seen: continue
        seen.add(s2); human.append(s2)
    urls = sorted(set(u.group(0) for s in ss for u in URL.finditer(s)))
    doms = sorted(set(m.group(0) for s in ss for m in DOMAIN.finditer(s)))
    paths = sorted(set(s for s in ss if re.match(r'^/[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)+$', s) and not BUILD.search(s) and ('/data' + '1/') not in s and ('work' + 'space/') not in s))
    endpoints['libs'][key] = {'strings': len(ss), 'filtered': len(human), 'urls': [scrub(u) for u in urls if scrub(u)],
        'domains': doms, 'api_paths': paths[:200],
        'log_markers': [x for x in human if x.startswith(('JSTextbook', 'YTextbook', 'textbook', 'YTextBook', 'JS_'))][:60]}
    endpoints['libs'][key]['api_endpoints'] = sorted(set(s for s in ss if re.match(r'^(?:/?front)/[a-z]+/[A-Za-z0-9_]+$', s)))
    endpoints['libs'][key]['sql_tables'] = sorted(set(m.group(1) for s in ss for m in [re.search(r'CREATE TABLE IF NOT EXISTS (\w+)', s)] if m))
    out_lines.append('===== %s (ascii4+ %d, filtered %d) =====' % (nm, len(ss), len(human)))
    out_lines.extend('  ' + h for h in human)
atp = os.path.join(HERE, 'atom_tables.json')
js_api = []
if os.path.exists(atp):
    at = json.load(open(atp, encoding='utf-8'))
    for m, v in at.items():
        for a in v['atoms']:
            if isinstance(a, str) and (a.startswith('/') or a.startswith('http') or a.startswith('ws')) and len(a) > 2:
                js_api.append([m, a])
endpoints['js_api_paths'] = js_api
json.dump(endpoints, open(os.path.join(HERE, 'so_endpoints.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(HERE, 'so_strings.txt'), 'w', encoding='utf-8').write('\n'.join(out_lines) + '\n')
print('wrote so_strings.txt lines=%d' % len(out_lines))
for k, v in endpoints['libs'].items(): print(k, 'urls', len(v['urls']), 'domains', v['domains'], 'paths', len(v['api_paths']))
print('js_api_paths', len(js_api))
