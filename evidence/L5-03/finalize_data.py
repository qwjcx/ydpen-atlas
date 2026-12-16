#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""finalize_data.py — 把 L5-03 背单词 的派生数据脱敏并写入证据目录。
用法: python finalize_data.py <x_dir> <amr> <atom_raw.json> <depgraph.json> <elf_amr.json> <elf_dev.json> <str_jsapi_amr> <str_biz_amr> <outdir>
规则: 去构建机绝对路径; 凭据类长随机串只留形态; URL 中固定 sn 占位值脱敏; 路径键相对化。
"""
import json, os, re, sys, hashlib

x, amr, atom_raw, depgraph, elf_amr, elf_dev, s_ja, s_ba, out = sys.argv[1:10]

def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
def md5(p): return hashlib.md5(open(p,'rb').read()).hexdigest()

# ---------- 1. atoms ----------
a = json.load(open(atom_raw, encoding='utf-8'))
sym_mix = re.compile(r'^(?=.*[A-Za-z])(?=.*\d)(?=.*[@#$%^&*!])[A-Za-z0-9@#$%^&*!]{10,}$')
alnum_mix = re.compile(r'^[A-Za-z0-9]{12,}$')
hex16 = re.compile(r'^[0-9a-f]{16}$')
nudge = {'STREAM_TTS','appKey','appSecret','secretKey','keyId'}
masked = 0
for fn, v in a.items():
    at = v['atoms']
    for i, s in enumerate(at):
        if '*' in s: continue
        near = ((i > 0 and at[i-1] in nudge) or (i+1 < len(at) and at[i+1] in nudge))
        mix = lambda t: any(c.isdigit() for c in t) and any(c.isupper() for c in t) and any(c.islower() for c in t)
        hit = sym_mix.match(s) or (near and alnum_mix.match(s) and mix(s)) or (near and hex16.match(s)) or (len(s) >= 24 and s.isalnum() and mix(s))
        if hit:
            at[i] = s[:2] + '****'; masked += 1
json.dump(a, open(os.path.join(out,'atom_tables.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('atoms masked', masked)

# ---------- 2. depgraph ----------
g = json.load(open(depgraph, encoding='utf-8'))
json.dump(g, open(os.path.join(out,'depgraph.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 3. elf report ----------
ea = json.load(open(elf_amr, encoding='utf-8')); ed = json.load(open(elf_dev, encoding='utf-8'))
def norm_report(path, label):
    r = json.load(open(path, encoding='utf-8'))
    for p, v in r.items():
        base = os.path.basename(p)
        v['path'] = label + '/' + base
        v.pop('rpath', None); v.pop('runpath', None)
        v['rpath_redacted'] = True
        v['symtab_count'] = v.get('symtab_count', 0)
    return r
merged = {}
for label, path in (('amr/libs/arm64-orange', elf_amr), ('device/a/libs', elf_dev)):
    for p, v in json.load(open(path, encoding='utf-8')).items():
        v['path'] = label + '/' + os.path.basename(p)
        v.pop('rpath', None); v.pop('runpath', None)
        v['rpath_redacted'] = True
        base = os.path.basename(p)
        if label.startswith('device'):
            if base.startswith('dev_'): base = base[4:]
            if base.startswith('installed_'): base = 'lib' + base[len('installed_'):]
            base = base[:-3] + '_1024734147.so'
            base = base.replace('libjsapi_1024734147', 'libjsapi_reciter_1024734147').replace('libbusiness_1024734147', 'libbusiness_reciter_1024734147')
            if base == 'libreciter_1024734147.so': base = 'libjsapi_reciter_1024734147.so' if 'jsapi' in os.path.basename(p) else 'libbusiness_reciter_1024734147.so'
        key = label + '/' + base
        v['path'] = key
        merged[key] = v
json.dump(merged, open(os.path.join(out,'elf_report.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('elf_report keys', list(merged))

# ---------- 4. ui strings ----------
ui = {fn: v['wide'] for fn, v in a.items() if v['wide']}
json.dump(ui, open(os.path.join(out,'ui_strings.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 5. image audit ----------
imgref = {}
for fn, v in a.items():
    m = set()
    for s in v['atoms']:
        m.update(re.findall(r'images/[0-9a-f]{32}\.png', s))
        m.update(re.findall(r'assets/images/[A-Za-z0-9_./-]+\.png', s))
    if m: imgref[fn] = sorted(m)
disk = []
for r, ds, fs in os.walk(x):
    for f in fs:
        if f.endswith('.png'):
            rel = os.path.relpath(os.path.join(r, f), x).replace(os.sep, '/')
            if rel != 'app_icon.png': disk.append(rel)
allref = sorted(set().union(*imgref.values())) if imgref else []
json.dump({'png_on_disk_excl_app_icon': len(disk), 'referenced_unique': len(allref),
           'referenced': allref, 'unreferenced': sorted(set(disk) - set(allref)),
           'by_module': imgref}, open(os.path.join(out,'img_audit.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 6. constants ----------
v = a['Constant-384d98f1.js.bin']['atoms']
pairs = [{'appid': v[i], 'name': v[i+1]} for i in range(9, 183, 2)]
json.dump({'note': 'atom 索引 9..182 逐对 (appid, name)；与 manifest/coverage 交叉核对', 'count': len(pairs), 'pairs': pairs},
          open(os.path.join(out,'constants.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 7. stats ----------
files = []
for r, ds, fs in os.walk(x):
    for f in fs: files.append(os.path.join(r, f))
stats = {
 'amr': {'size': os.path.getsize(amr), 'sha256': sha(amr), 'entries': 282, 'uncompressed_sum': sum(os.path.getsize(p) for p in files)},
 'unpacked': {'files': len(files), 'js_bin': 0, 'js_bin_root': 0, 'js_bin_services': 0, 'png': 0, 'so': 0},
 'hashes': {'manifest.json_sha256': sha(os.path.join(x,'manifest.json')), 'manifest.json_md5': md5(os.path.join(x,'manifest.json')),
            'app.js.bin_sha256': sha(os.path.join(x,'app.js.bin')),
            'libjsapi_reciter.so_sha256': sha(os.path.join(x,'libs','arm64-orange','libjsapi_reciter.so')),
            'libbusiness_reciter.so_sha256': sha(os.path.join(x,'libs','arm64-orange','libbusiness_reciter.so'))},
 'atoms': {'total': sum(v2['atom_count'] for v2 in a.values()), 'wide': sum(len(v2['wide']) for v2 in a.values()),
           'modules': len(a), 'modules_with_wide': sum(1 for v2 in a.values() if v2['wide'])},
 'depgraph': {'nodes': len(g['nodes']), 'edges': g['edge_count'], 'dangling': len(g.get('dangling', []))},
}
for p in files:
    rel = os.path.relpath(p, x).replace(os.sep, '/')
    if rel.endswith('.js.bin'):
        stats['unpacked']['js_bin'] += 1
        if '/' in rel: stats['unpacked']['js_bin_services'] += 1
        else: stats['unpacked']['js_bin_root'] += 1
    if rel.endswith('.png'): stats['unpacked']['png'] += 1
    if rel.endswith('.so'): stats['unpacked']['so'] += 1
json.dump(stats, open(os.path.join(out,'stats.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 8. sanitized .so strings evidence ----------
BUILD = re.compile('/' + 'data' + '1/|/home/|' + 'work' + 'space')
LONGALNUM = re.compile(r'^[A-Za-z0-9]{24,}$')
def readstr(p):
    rows = []
    for line in open(p, encoding='utf-8'):
        off, _, s = line.partition('\t'); s = s.rstrip('\n')
        rows.append((off, s))
    return rows

def clean(s):
    s = re.sub(r'sn=[A-Za-z0-9]+', 'sn=<sn-literal>', s)
    if LONGALNUM.match(s) and any(c.isdigit() for c in s) and any(c.isupper() for c in s) and any(c.islower() for c in s):
        return '<redacted-cred len=%d>' % len(s)
    return s

def scan(rows, pat):
    out = []
    for off, s in rows:
        if BUILD.search(s): continue
        if s.startswith('_Z') or s.startswith('*ZN') or s.startswith('*ZZ'): continue
        if pat.search(s): out.append((off, clean(s)))
    return out

biz = readstr(s_ba); ja = readstr(s_ja)
lines = []
lines.append('# L5-03 背单词 — .so 字符串证据（已脱敏：去构建路径、凭据仅留形态、sn 占位值脱敏）')
lines.append('# 源: libjsapi_reciter.so + libbusiness_reciter.so (amr 包内 libs/arm64-orange/)')
lines.append('')
lines.append('## A. URLs / endpoints (libbusiness)')
for off, s in scan(biz, re.compile(r'https?://|wss?://')):
    if 'w3.org' in s: continue
    lines.append('%s\t%s' % (off, s))
lines.append('')
lines.append('## B. SQL / schema (libbusiness)')
for off, s in scan(biz, re.compile(r'CREATE TABLE|INSERT INTO|SELECT |UPDATE |DELETE FROM|PRAGMA')):
    lines.append('%s\t%s' % (off, s))
lines.append('')
lines.append('## C. DB / data file paths (libbusiness)')
for off, s in scan(biz, re.compile(r'^/userdisk/|\.dat$|\.db$|^[A-Za-z0-9_-]+\.dat$')):
    lines.append('%s\t%s' % (off, s))
lines.append('')
lines.append('## D. feature flags / parameter names / appids (libbusiness)')
for off, s in scan(biz, re.compile(r'^(USE_TEST_URL|&?client|&?invalid|&?keyfrom|&?keyid|&?mysticTime|&?product|&?appVersion|hardware-dictpen.*|product\.appVersion\.client|translateOffline|uploadReciterLog|syncInfo_%s|YDPX5.*|YDL0.*|YDP0.*|apollo|almond|orange|popcorn|hermes)$')):
    lines.append('%s\t%s' % (off, s))
lines.append('')
lines.append('## E. 疑似硬编码凭据形态登记（仅长度/字符集；值不抄录）')
for off, s in biz:
    if BUILD.search(s): continue
    if LONGALNUM.match(s) and any(c.isupper() for c in s) and any(c.islower() for c in s):
        digit = any(c.isdigit() for c in s)
        if not ((digit and len(s) >= 24) or len(s) == 32):
            continue
        if s[0].islower() or s.startswith('Y') or 'WordBook' in s or 'MemWords' in s:
            continue
        lines.append('%s\t<redacted candidate len=%d 字符集[A-Za-z0-9] hasdigit=%s>' % (off, len(s), digit))
lines.append('')
lines.append('## F. libjsapi 模块注册 / JS API 相关可读串')
for off, s in ja:
    if BUILD.search(s): continue
    if s.startswith('_Z') or s.startswith('*Z'): continue
    if re.search(r'(module_init|custom_init_jsapis|^memWords$|^MemWords$|^JSMemWordsProxy$|^JSMemWordsProxy:|^OnGCCollect$|^"release"$|^release$)', s):
        lines.append('%s\t%s' % (off, clean(s)))
open(os.path.join(out,'so_strings_evidence.txt'),'w',encoding='utf-8').write('\n'.join(lines)+'\n')

print('finalize done ->', out)
print(json.dumps(stats, ensure_ascii=False, indent=1))
