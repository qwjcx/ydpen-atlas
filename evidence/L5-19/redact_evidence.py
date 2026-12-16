#!/usr/bin/env python3
"""L5-19 evidence redaction pass (generic, no secret literals): 
- atom_tables.json: mask credential-like atoms (dictpen_keyid/secretKey successors, 24+ hex, 20+ mixed alnum)
- ui_strings.json: re-derive from scrubbed atom tables
- *elf*.json: drop actual RPATH/RUNPATH strings (build paths)
- so_strings_filtered.txt / so_strings_probe.json: drop build-path lines
- device_probe.txt: drop camera filenames containing SN
"""
import json, re, os, sys
HERE = sys.argv[1]

def mask(s):
    return '[REDACTED]' if (re.fullmatch(r'[0-9a-fA-F]{24,}', s) or re.fullmatch(r'(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])[A-Za-z0-9]{20,}', s)) else s

at = json.load(open(os.path.join(HERE, 'atom_tables.json'), encoding='utf-8'))
SECRET_KEYS = {'dictpen_keyid', 'secretKey'}
masked = 0
for f, v in at.items():
    A = v['atoms']
    if len(A) > 33 and A[33] == '[REDACTED]' and A[32] == 'secretKey' and A[34] == 'timeout':
        A[33] = 'params'  # undo earlier wrong-direction mask
    for i, a in enumerate(A):
        if a in SECRET_KEYS and i > 0 and A[i-1] not in ('keyId', 'secretKey', 'params'):
            if A[i-1] != '[REDACTED]':
                A[i-1] = '[REDACTED]'; masked += 1
        elif mask(a) != a:
            A[i] = mask(a); masked += 1
    v['wide'] = [mask(s) for s in v['wide']]
json.dump(at, open(os.path.join(HERE, 'atom_tables.json'), 'w', encoding='utf-8'), ensure_ascii=False)

wide = {f: v['wide'] for f, v in at.items() if v['wide']}
uniq = []; seen = set()
for lst in wide.values():
    for s in lst:
        if s not in seen: seen.add(s); uniq.append(s)
json.dump({'wide_total': sum(len(v) for v in wide.values()), 'wide_unique': len(uniq), 'by_module': wide, 'unique': uniq},
          open(os.path.join(HERE, 'ui_strings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

for fn in os.listdir(HERE):
    if not fn.endswith('_elf.json') and fn != 'elf_report.json': continue
    p = os.path.join(HERE, fn)
    d = json.load(open(p, encoding='utf-8'))
    items = d.values() if fn == 'elf_report.json' else [d]
    for it in items:
        for k in ('rpath', 'runpath'):
            if k in it and it[k]:
                it[k] = ['<build-path-redacted>']
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False)

BAD = re.compile(r'data1|workspace|Orange_Package|/home/')
for fn in ('so_strings_filtered.txt',):
    p = os.path.join(HERE, fn); lines = open(p, encoding='utf-8').read().splitlines()
    keep = [l for l in lines if not (l.startswith('  ') and BAD.search(l))]
    open(p, 'w', encoding='utf-8').write('\n'.join(keep) + '\n')

p = os.path.join(HERE, 'so_strings_probe.json')
d = json.load(open(p, encoding='utf-8'))
for k, v in d.items():
    for key in ('urls', 'paths', 'key'):
        v[key] = [x for x in v[key] if not BAD.search(x)]
json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

p = os.path.join(HERE, 'device_probe.txt')
lines = open(p, encoding='utf-8', errors='replace').read().splitlines()
keep = []
skipped = 0
for l in lines:
    if 'IMG_' in l or re.search(r'MEB0[0-9A-Za-z]+', l):
        skipped += 1; continue
    keep.append(l)
open(p, 'w', encoding='utf-8').write('\n'.join(keep) + '\n')
print('masked atoms', masked, 'device lines dropped (SN filenames)', skipped)




# generic credential-pattern scrub over every text evidence file (no literals)
CRED = re.compile(r'[A-Za-z0-9]{3,}@[A-Za-z0-9]{3,}#[A-Za-z0-9]+')
for fn in os.listdir(HERE):
    p = os.path.join(HERE, fn)
    if not os.path.isfile(p) or os.path.splitext(fn)[1].lower() in ('.so', '.png', '.jpg', '.gif', '.mp3', '.wav'):
        continue
    try:
        t = open(p, encoding='utf-8', errors='ignore').read()
    except Exception:
        continue
    t2 = CRED.sub('[REDACTED]', t)
    if t2 != t:
        open(p, 'w', encoding='utf-8').write(t2)
        print('cred-scrubbed', fn)
