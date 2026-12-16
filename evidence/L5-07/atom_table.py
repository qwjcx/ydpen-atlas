import sys, os, json
def leb(d, i):
    v = 0; sh = 0
    while True:
        b = d[i]; i += 1
        v |= (b & 0x7f) << sh
        if not (b & 0x80): break
        sh += 7
        if sh > 35: raise ValueError('leb too long')
    return v, i

def parse_atoms(path):
    d = open(path, 'rb').read()
    i = 0
    ver, i = leb(d, i)
    cnt, i = leb(d, i)
    atoms = []
    for k in range(cnt):
        h, i = leb(d, i)
        ln = h >> 1; wide = h & 1
        if wide:
            s = d[i:i+2*ln].decode('utf-16le', 'replace'); i += 2*ln
        else:
            s = d[i:i+ln].decode('utf-8', 'replace'); i += ln
        atoms.append(('W' if wide else 'A', s))
    return ver, cnt, atoms, i, len(d)

root = sys.argv[1]; out = sys.argv[2]
res = {}
all_files = []
for r, ds, fs in os.walk(root):
    for f in sorted(fs):
        if f.endswith('.js.bin'):
            all_files.append(os.path.join(r, f))
for p in sorted(all_files):
    rel = os.path.relpath(p, root).replace(os.sep, '/')
    try:
        ver, cnt, atoms, pos, size = parse_atoms(p)
    except Exception as e:
        print('FAIL', rel, e); continue
    wide = [s for k, s in atoms if k == 'W']
    res[rel] = {'version': ver, 'atom_count': cnt, 'atoms': [s for k, s in atoms], 'wide': wide, 'table_end': pos, 'file_size': size}
    print('%-42s ver=%d atoms=%d wide=%d end=%d size=%d' % (rel, ver, cnt, len(wide), pos, size))
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TOTAL modules=%d atoms=%d wide=%d' % (len(res), sum(v['atom_count'] for v in res.values()), sum(len(v['wide']) for v in res.values())))
