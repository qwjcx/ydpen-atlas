#!/usr/bin/env python3
"""L5-33: filtered printable strings of the bundled *.so (business + jsapi).
Usage: python3 so_strings.py <unpacked_dir> <out_txt>
Drops build-path strings, mangled symbols and binary noise; keeps API/feature tokens."""
import os, sys, re, glob

src, out = sys.argv[1], sys.argv[2]
PAT = re.compile(r'(?i)spell|phonic|phonetic|pinyin|pinYin|sound|speak|voice|xmlns|\.wav|\.mp3|dictpen|richContent|haveSpell|OnGC|replay|high_A|high_B|pinyinWithNum|content should|phonics should|queryPinYin|sResult|DICTQUERY|default')
lines = []
for p in sorted(glob.glob(os.path.join(src, '**', '*.so'), recursive=True)):
    rel = os.path.relpath(p, src).replace(os.sep, '/')
    b = open(p, 'rb').read()
    strs = [s.decode('latin1') for s in re.findall(rb'[ -~]{4,}', b)]
    keep = []
    seen = set()
    for s in strs:
        if 'workspace' in s or 'yd-dictpen' in s or s.startswith('_Z') or s.startswith('St') or s.startswith('ZN'):
            continue
        if len(s) > 240 or s in seen or 'invalid' in s or 'nlohmann' in s or s.startswith('N8') or 'json.exception' in s:
            continue
        if PAT.search(s):
            seen.add(s); keep.append(s)
    lines.append('=== %s (matched %d of %d printable strings) ===' % (rel, len(keep), len(strs)))
    lines.extend(keep)
    lines.append('')
open(out, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('wrote', out, 'lines', len(lines))
