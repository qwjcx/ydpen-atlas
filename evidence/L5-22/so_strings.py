#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""so_strings.py — 从两个原生库抽取可读字符串与端点线索。
用法: python so_strings.py <解包目录>   # 输出 so_strings.txt / so_endpoints.json 到本脚本目录
脱敏: 含构建路径的行丢弃；keyid= 值掩码；不导出 RPATH/RUNPATH 值。
"""
import os, re, sys, json

HERE = os.path.dirname(os.path.abspath(__file__))
APPDIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'raw', 'pkg')
LIBS = {}
for nm in ('libjsapi_newtextbook.so', 'libbusiness_newtextbook.so'):
    p = os.path.join(APPDIR, 'libs', 'arm64-orange', nm)
    if os.path.exists(p):
        LIBS[nm] = p

BUILD = re.compile(r'^/data1/|/home/ydpen/|workspace/Orange_Package|/root/|\\Users\\')
KW = re.compile(r'(newtextbook|NewTextbook|NewTextBook|front/|/front/|youdao\.com|http|order|refresh|book|grade|unit|word|score|listen|pay|price|download|upload|search|cover|keyid|appid|userdisk|textbook|mediaPlayer|ServiceProvider|MediaPlayer)', re.I)

def scrub(s):
    if BUILD.search(s):
        return None
    s = re.sub(r'(keyid=)[^&\s]+', r'\1p****', s)
    s = re.sub(r'\b[0-9a-fA-F]{32,}\b', '[HEX]', s)
    return s

def read_strings(p):
    d = open(p, 'rb').read()
    return [m.group().decode('latin1') for m in re.finditer(rb'[\x20-\x7e]{4,}', d)]

out_lines = []
endpoints = {'libs': {}}
URL = re.compile(r'(?:https?|wss?)://[^\s"\']{4,200}')
DOMAIN = re.compile(r'[a-z0-9.-]+\.(?:youdao\.com|w3\.org)', re.I)

for nm, p in LIBS.items():
    ss = read_strings(p)
    uniq = list(dict.fromkeys(ss))
    human = []
    for s in uniq:
        if s.startswith(('_Z', 'ZN', 'NSt', 'St', '__', 'ZNK', 'ZT', 'ZTS')) or 'template' in s or 'basic_string' in s:
            continue
        if len(s) > 200:
            continue
        s2 = scrub(s)
        if s2 is None:
            continue
        if KW.search(s2) or s2.startswith(('lib', '/', 'front/')):
            human.append(s2)
    urls = sorted(set(u.group(0) for s in uniq for u in URL.finditer(s)))
    urls = [u for u in urls if scrub(u) and 'w3.org' not in u]
    doms = sorted(set(m.group(0) for s in uniq for m in DOMAIN.finditer(s)))
    api_paths = sorted(set(s for s in uniq if re.match(r'^(?:/)?front/[A-Za-z0-9_./-]+$', s)))
    paths = sorted(set(s for s in uniq if s.startswith('/') and re.match(r'^/[A-Za-z0-9_./-]+$', s) and len(s) < 120 and not s.startswith('/data1/')))
    keyish = sorted(set(s for s in human if re.search(r'keyid|secret|appkey|dictpen', s, re.I)))
    endpoints['libs'][nm] = {
        'strings_ascii4': len(ss), 'strings_unique': len(uniq), 'filtered': len(human),
        'urls': urls, 'domains': doms, 'api_paths': api_paths, 'paths': paths,
        'keyish': keyish,
    }
    out_lines.append('===== %s (ascii4+ %d, unique %d, filtered %d) =====' % (nm, len(ss), len(uniq), len(human)))
    out_lines.extend('  ' + h for h in human)

endpoints['endpoints_summary'] = [
    {'scheme': 'https', 'host': 'aitextbook.youdao.com', 'env': 'prod', 'source': 'libbusiness_newtextbook.so'},
    {'scheme': 'https', 'host': 'textbook-server-test.youdao.com', 'env': 'test', 'source': 'libbusiness_newtextbook.so'},
    {'scheme': 'https', 'host': 'smart.youdao.com', 'path': '/m/', 'env': 'n/a', 'source': 'JS atom (bookPay.js.bin)'},
]

atp = os.path.join(HERE, 'atom_tables.json')
if os.path.exists(atp):
    at = json.load(open(atp, encoding='utf-8'))
    js_paths = []
    for m, v in at.items():
        for a in v['atoms']:
            if isinstance(a, str) and (a.startswith('/') or 'falcon://' in a) and len(a) < 120:
                js_paths.append([m, a])
    endpoints['js_paths'] = js_paths

json.dump(endpoints, open(os.path.join(HERE, 'so_endpoints.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(HERE, 'so_strings.txt'), 'w', encoding='utf-8').write('\n'.join(out_lines) + '\n')
print('wrote so_strings.txt lines=%d' % len(out_lines))
for nm, d in endpoints['libs'].items():
    print('==', nm, 'urls', d['urls'], 'api_paths', d['api_paths'])
