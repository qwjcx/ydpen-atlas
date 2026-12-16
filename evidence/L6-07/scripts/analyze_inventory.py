#!/usr/bin/env python3
# analyze_inventory.py - parse localdict probe outputs into inventory.tsv + summary.json
import os, re, json, struct, binascii, datetime
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
RAW = os.path.join(BASE, 'raw')
OUT = os.path.join(BASE, 'out')
os.makedirs(OUT, exist_ok=True)

ls_txt = open(os.path.join(RAW, 'ls_sha_2026-12-16.txt'), encoding='utf-8-sig', errors='replace').read()
heads_txt = open(os.path.join(RAW, 'heads_256B_2026-12-16.txt'), encoding='utf-8-sig', errors='replace').read()

probe_time = ls_txt.splitlines()[0].strip()
# parse ls -lan lines: perm links uid gid size Mon Day YearOrTime name
ls = {}
for m in re.finditer(r'^([-dl])[rwxsStT-]{9}\s+\d+\s+\d+\s+\d+\s+(\d+)\s+(\w+\s+\d+\s+[\d:]+)\s+(.+)$', ls_txt, re.M):
    kind, size, mtime, name = m.group(1), int(m.group(2)), m.group(3), m.group(4).strip()
    if name in ('.', '..'): continue
    ls[name] = {'size': size, 'mtime': re.sub(r'\s+', ' ', mtime), 'kind': kind}
sha = {}
for m in re.finditer(r'^([0-9a-f]{64})\s\s(.+)$', ls_txt, re.M):
    sha[m.group(2).strip()] = m.group(1)

heads = {}
for m in re.finditer(r'@@FILE ([^\r\n]+)\r?\n([0-9a-f\r\n]+)', heads_txt):
    name = m.group(1).strip()
    hx = re.sub(r'\s+', '', m.group(2))
    heads[name] = binascii.unhexlify(hx) if len(hx) % 2 == 0 else b''

def parse_dat_head(b):
    if len(b) < 40: return {}
    a, bid = struct.unpack_from('<QQ', b, 0)
    nl = b[16]
    if 17 + nl + 24 > len(b): return {}
    nm = b[17:17+nl].decode('utf-8', 'replace')
    o = 17 + nl
    c, D = struct.unpack_from('<QQ', b, o)
    e, f = struct.unpack_from('<II', b, o+16)
    cfg = b[o+24:o+24+f].decode('latin1', 'replace') if o+24+f <= len(b) else ''
    mm = re.match(r'index1Size=(\d+)&configInfo=\$configInfo\$_(\d+)$', cfg)
    return {
        'magic': a, 'dict_id': bid, 'title': nm, 'const_c': hex(c), 'D': D,
        'const_e': e, 'cfg_len': f, 'index1Size': int(mm.group(1)) if mm else None,
        'cfg_ms': int(mm.group(2)) if mm else None, 'cfg': cfg,
        'name_len': nl,
    }

rows = []
for name in sorted(ls):
    info = ls[name]; sz = info['size']
    kind = 'other'
    if name.endswith('.dat'): kind = 'dat_patch' if 'patch' in name.lower() else 'dat_full'
    elif name.endswith('.verify'): kind = 'verify'
    elif name.isdigit(): kind = 'numeric'
    hrec = {}
    if name.endswith('.dat') and name in heads: hrec = parse_dat_head(heads[name])
    extra = ''
    if kind == 'verify' and name in heads:
        try: extra = heads[name].decode('ascii')
        except Exception: extra = ''
    rows.append({
        'name': name, 'bytes': sz, 'mtime': info['mtime'], 'sha256': sha.get(name, ''),
        'kind': kind, 'title': hrec.get('title', ''), 'dict_id': hrec.get('dict_id', ''),
        'D': hrec.get('D', ''), 'index1Size': hrec.get('index1Size', ''),
        'cfg_ms': hrec.get('cfg_ms', ''), 'cfg_len': hrec.get('cfg_len', ''),
        'magic': hrec.get('magic', ''), 'const_c': hrec.get('const_c', ''),
        'const_e': hrec.get('const_e', ''), 'verify_digits': extra,
    })

cols = ['name','bytes','mtime','sha256','kind','title','dict_id','D','index1Size','cfg_ms','cfg_len','magic','const_c','const_e','verify_digits']
with open(os.path.join(OUT, 'inventory.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('\t'.join(cols) + '\n')
    for r in rows:
        f.write('\t'.join(str(r.get(c, '')) for c in cols) + '\n')

def utc(ts):
    return datetime.datetime.utcfromtimestamp(ts).strftime('%Y-%m-%dT%H:%M:%SZ')

dats = [r for r in rows if r['kind'].startswith('dat')]
patches = [r for r in rows if r['kind'] == 'dat_patch']
fulls = [r for r in rows if r['kind'] == 'dat_full']
verifies = [r for r in rows if r['kind'] == 'verify']
numerics = [r for r in rows if r['kind'] == 'numeric']
others = [r for r in rows if r['kind'] == 'other']

summ = {
    'snapshot': 'SNAP-2026-12-15',
    'probe_time_device': probe_time,
    'probe_method': 'device read-only: ls -lan; sha256sum *; od -An -v -tx1 -N256 each file',
    'counts': {
        'total_entries': len(rows), 'dat_total': len(dats), 'dat_patch': len(patches),
        'dat_full': len(fulls), 'verify': len(verifies), 'numeric': len(numerics), 'other': len(others),
    },
    'bytes': {
        'total_file_bytes': sum(r['bytes'] for r in rows),
        'dat_total': sum(r['bytes'] for r in dats),
        'dat_patch': sum(r['bytes'] for r in patches),
        'dat_full': sum(r['bytes'] for r in fulls),
        'verify': sum(r['bytes'] for r in verifies),
        'numeric': sum(r['bytes'] for r in numerics),
        'other': sum(r['bytes'] for r in others),
    },
    'dat_header_constants': {
        'magic': dict(Counter(r['magic'] for r in dats)),
        'const_c': dict(Counter(r['const_c'] for r in dats)),
        'const_e': dict(Counter(r['const_e'] for r in dats)),
        'cfg_len': dict(Counter(r['cfg_len'] for r in dats)),
    },
    'dat_ids': {'distinct': len(set(r['dict_id'] for r in dats)), 'min': min(r['dict_id'] for r in dats), 'max': max(r['dict_id'] for r in dats)},
    'D_stats': {
        'sum': sum(r['D'] for r in dats),
        'full': {'min': min(r['D'] for r in fulls), 'max': max(r['D'] for r in fulls), 'sum': sum(r['D'] for r in fulls)},
        'patch': {'min': min(r['D'] for r in patches), 'max': max(r['D'] for r in patches), 'sum': sum(r['D'] for r in patches)},
    },
    'index1Size_stats': {
        'distinct': len(set(r['index1Size'] for r in dats)),
        'min': min(r['index1Size'] for r in dats), 'max': max(r['index1Size'] for r in dats),
        'patch_values': dict(Counter(r['index1Size'] for r in patches)),
    },
    'cfg_ms_range': {
        'min': min(r['cfg_ms'] for r in dats), 'min_utc': utc(min(r['cfg_ms'] for r in dats)//1000),
        'max': max(r['cfg_ms'] for r in dats), 'max_utc': utc(max(r['cfg_ms'] for r in dats)//1000),
    },
    'verify_timestamps': [
        {'file': r['name'], 'digits': r['verify_digits'], 'utc': utc(int(r['verify_digits'])) if r['verify_digits'].isdigit() else None}
        for r in verifies
    ],
    'numeric_files': [{'name': r['name'], 'bytes': r['bytes'], 'mtime': r['mtime'], 'sha256': r['sha256']} for r in numerics],
    'other_files': [{'name': r['name'], 'bytes': r['bytes'], 'mtime': r['mtime'], 'sha256': r['sha256']} for r in others],
    'sha_distinct': {
        'dat': len(set(r['sha256'] for r in dats)),
        'verify': len(set(r['sha256'] for r in verifies)),
    },
    'patch_names': [r['name'] for r in patches],
    'entries': [[r['name'], r['bytes'], r['sha256']] for r in rows],
}
json.dump(summ, open(os.path.join(OUT, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries', len(rows), 'dat', len(dats), 'patch', len(patches), 'full', len(fulls), 'verify', len(verifies), 'numeric', len(numerics), 'other', len(others))
print('bytes total', summ['bytes']['total_file_bytes'], 'dat', summ['bytes']['dat_total'])
print('magic', summ['dat_header_constants']['magic'], 'const_c', summ['dat_header_constants']['const_c'], 'const_e', summ['dat_header_constants']['const_e'])
print('D', summ['D_stats'], 'index1', summ['index1Size_stats'])
print('cfg_ms range', summ['cfg_ms_range'])
print('verify', summ['verify_timestamps'])
print('others', [(r['name'], r['bytes']) for r in others])
print('ids distinct', summ['dat_ids'], 'sha distinct', summ['sha_distinct'])