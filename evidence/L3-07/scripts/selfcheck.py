#!/usr/bin/env python3
# selfcheck.py -- verify evidence/L3-07 manifest: hashes, E-ID, orphan files, forbidden tokens.
# Usage: python3 evidence/L3-07/scripts/selfcheck.py
import hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(HERE))
mf = os.path.join(HERE, 'manifest.json')

BAD = [
    re.compile(re.escape('C:' + chr(92))),
    re.compile('192' + r'\.168\.\d+\.\d+'),
    re.compile('/' + 'data1/'),
    re.compile('MEB0' + '[0-9A-Za-z]{8,}'),
    re.compile('BEGIN [A-Z ]*PRIVATE KEY'),
    re.compile('YoudaoDictionaryPen-' + r'\d+'),
]

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''): h.update(c)
    return h.hexdigest()

def main():
    d = json.load(open(mf, encoding='utf-8'))
    ents = d.get('entries') or []
    listed = set(); bad = 0
    for e in ents:
        p = os.path.join(ROOT, e['path'])
        if not os.path.isfile(p):
            print('MISSING', e['path']); bad += 1; continue
        listed.add(os.path.relpath(p, HERE).replace(os.sep, '/'))
        s = sha(p)
        if s != e['sha256']: print('HASH', e['path']); bad += 1
        if e['id'] != 'E-' + s[:12]: print('EID', e['path']); bad += 1
        if os.path.getsize(p) != e['bytes']: print('BYTES', e['path']); bad += 1
    orphans = []
    for dp, dn, fn in os.walk(HERE):
        dn[:] = [x for x in dn if x != '__pycache__']
        for f in fn:
            rel = os.path.relpath(os.path.join(dp, f), HERE).replace(os.sep, '/')
            if rel == 'manifest.json': continue
            if rel not in listed: orphans.append(rel)
    for o in orphans: print('ORPHAN', o)
    hits = 0
    for e in ents:
        p = os.path.join(ROOT, e['path'])
        try:
            t = open(p, encoding='utf-8', errors='replace').read()
        except Exception:
            continue
        for rx in BAD:
            for m in rx.finditer(t):
                print('TOKEN', e['path'], repr(m.group(0)[:40])); hits += 1
    print('entries=%d orphans=%d bad=%d tokens=%d' % (len(ents), len(orphans), bad, hits))
    print('RESULT', 'PASS' if not (orphans or bad or hits) else 'FAIL')
    return 1 if (orphans or bad or hits) else 0

if __name__ == '__main__':
    sys.exit(main())
