#!/usr/bin/env python3
"""Extract printable ASCII strings >= 4 from a binary. Emits JSON list with offsets.
Usage: python extract_strings.py <file> <out_json> [min_len]
"""
import sys, os, json, re
p, out = sys.argv[1], sys.argv[2]
mn = int(sys.argv[3]) if len(sys.argv) > 3 else 4
b = open(p, 'rb').read()
rx = re.compile(rb'[\x20-\x7e]{%d,}' % mn)
res = []
for m in rx.finditer(b):
    res.append({'off': m.start(), 's': m.group().decode('ascii')})
json.dump({'file': os.path.basename(p), 'bytes': len(b), 'count': len(res), 'strings': res}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('OK', os.path.basename(p), len(res))
