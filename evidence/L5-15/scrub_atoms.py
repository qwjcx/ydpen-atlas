#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scrub_atoms.py - mask credential-like atoms in atom_tables.json (in place).
Rules (kept narrow to avoid masking page/module identifiers):
 R1 near-key alnum: atom adjacent to STREAM_TTS/appKey/appSecret/secretKey/keyId,
    len>=8 alnum mixed (digit+upper+lower).
 R2 near-key hex: adjacent 16-char lowercase hex.
 R3 symbol mix: len 10..40, alnum+digit+symbol [@#$%^&*!], no whitespace and no
    CSS punctuation '(' ')' ';' - e.g. a literal key with a symbol.
Appids (16 digits) and camelCase identifiers are never masked.
Usage: python3 scrub_atoms.py <atom_tables.json>"""
import json, sys, re
path = sys.argv[1]
a = json.load(open(path, encoding='utf-8'))
sym_mix = re.compile(r'^(?=.*[A-Za-z])(?=.*\d)(?=.*[@#$%^&*!])[A-Za-z0-9@#$%^&*!]{10,40}$')
alnum_mix = re.compile(r'^[A-Za-z0-9]{8,}$')
hex16 = re.compile(r'^[0-9a-f]{16}$')
nudge = {'STREAM_TTS','appKey','appSecret','secretKey','keyId'}
def mix(x):
    return any(c.isdigit() for c in x) and any(c.isupper() for c in x) and any(c.islower() for c in x)
def hit(s, prev, nxt):
    if '*' in s or re.fullmatch(r'[0-9]{16}', s): return False
    near = prev in nudge or nxt in nudge
    if near and ((alnum_mix.match(s) and mix(s)) or hex16.match(s)): return True
    if sym_mix.match(s) and '(' not in s and ')' not in s and ';' not in s: return True
    return False
n = 0
for fn, v in a.items():
    at = v['atoms']; kinds = v.get('atom_kinds') or ['A']*len(at)
    masked_idx = set()
    for i, s in enumerate(at):
        if hit(s, at[i-1] if i > 0 else '', at[i+1] if i+1 < len(at) else ''):
            at[i] = s[:2] + '****'; masked_idx.add(i); n += 1
    if isinstance(v.get('wide'), list) and kinds and len(v['wide']) == sum(1 for k in kinds if k == 'W'):
        j = 0
        for i, k in enumerate(kinds):
            if k == 'W':
                if i in masked_idx: v['wide'][j] = v['wide'][j][:2] + '****'
                j += 1
json.dump(a, open(path,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('masked', n, 'atoms (already-scrubbed skipped)')
