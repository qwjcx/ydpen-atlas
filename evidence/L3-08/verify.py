#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cross-check pulled L3-08 binaries against inventory.json and summarize counts.
Usage: python verify.py <libdir> <inventory.json> <outdir>"""
import sys, os, json, hashlib, re

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

def main():
    libdir, invp, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
    inv = json.load(open(invp, encoding='utf-8'))
    items = {i['p']: i for i in inv['items']}
    base = 'oem/YoudaoDictPen/output/libs/'
    checks = []
    for fn in ['libfuzzy_search.so', 'libyddal_base_dict.so', 'libopencc.so', 'libpcre32.so.0.0.12', 'libpcre32.so']:
        p = os.path.join(libdir, fn)
        if not os.path.exists(p):
            checks.append(dict(file=fn, status='MISSING_LOCAL')); continue
        key = base + fn
        it = items.get(key)
        s = sha(p); sz = os.path.getsize(p)
        ok = bool(it) and it['h'] == s and it['s'] == sz
        checks.append(dict(file=fn, inventory_path=key, bytes=sz, sha256=s, inventory_sha256=(it or {}).get('h'), inventory_bytes=(it or {}).get('s'), match=ok))
    res = dict(lib_checks=checks)
    res['inventory'] = dict(files=inv.get('files'), links=inv.get('links'), bytes=inv.get('bytes'), items=len(inv['items']))
    # meta counts
    metas = {}
    for fn in sorted(os.listdir(outdir)):
        if fn.endswith('.meta.json'):
            m = json.load(open(os.path.join(outdir, fn), encoding='utf-8'))
            metas[m['file']] = dict(sha256=m['sha256'], bytes=m['bytes'], soname=m['soname'], needed=len(m['needed']), dynsym=m['dynsym'], bind_now=m['bind_now'], flags_1=m['flags_1'])
    res['metas'] = metas
    # consumers from revdep file
    rp = os.path.join(outdir, 'revdep_needed_all.txt')
    cons = {}
    if os.path.exists(rp):
        cur = None
        for line in open(rp, encoding='utf-8'):
            line = line.rstrip('\n')
            if line.startswith('FILE '): cur = line[5:]
            elif line.startswith('  NEEDED ') and cur:
                for lib in eval(line[9:]):
                    cons.setdefault(lib, []).append(cur)
        for lib in list(cons): cons[lib] = sorted(set(cons[lib]))
        res['consumers'] = {k: dict(count=len(v), files=v) for k, v in sorted(cons.items())}
        res['consumer_total'] = len(set(x for v in cons.values() for x in v))
    # numbers.json existing keys relevant (read-only compare)
    nump = os.path.join(os.path.dirname(invp), 'numbers.json')
    nums = json.load(open(nump, encoding='utf-8'))['numbers'] if os.path.exists(nump) else {}
    res['numbers_crosscheck'] = {k: nums.get(k, {}).get('value') for k in ['inventory_files', 'inventory_symlinks', 'inventory_bytes', 'inventory_libs_files', 'engine_libs_file_entries', 'engine_libs_unique_names']}
    res['numbers_crosscheck']['inventory_json_files'] = inv.get('files')
    res['numbers_crosscheck']['inventory_json_links'] = inv.get('links')
    json.dump(res, open(os.path.join(outdir, 'verify.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    for c in checks:
        print(('OK  ' if c.get('match') else 'FAIL'), c['file'], c.get('bytes'), c.get('sha256', '')[:16])
    print('consumers:', {k: v['count'] for k, v in res.get('consumers', {}).items()})
    print('capability', res['metas'].get('libfuzzy_search.so', {}).get('dynsym'))

if __name__ == '__main__':
    main()