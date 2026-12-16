#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scrub_atoms.py - mask credential-shaped atoms (keep first 2 chars + ****)."""
import json,sys,re
path=sys.argv[1]
a=json.load(open(path,encoding='utf-8'))
sym_mix=re.compile(r'^(?=.*[A-Za-z])(?=.*\d)(?=.*[@#$%^&*!])[A-Za-z0-9@#$%^&*!]{10,}$')
alnum_mix=re.compile(r'^[A-Za-z0-9]{12,}$')
hex16=re.compile(r'^[0-9a-f]{16}$')
nudge={'STREAM_TTS','appKey','appSecret','secretKey','keyId'}
WHITELIST={'getBase64StringDataFromFile'}
n=0
for fn,v in a.items():
    at=v['atoms']
    for i,s in enumerate(at):
        if '*' in s: continue
        near=((i>0 and at[i-1] in nudge) or (i+1<len(at) and at[i+1] in nudge))
        mix=lambda x: any(c.isdigit() for c in x) and any(c.isupper() for c in x) and any(c.islower() for c in x)
        hit = sym_mix.match(s) or (near and alnum_mix.match(s) and mix(s)) or (near and hex16.match(s)) or (s not in WHITELIST and len(s)>=24 and s.isalnum() and mix(s))
        if hit:
            at[i]=s[:2]+'****'; n+=1
json.dump(a, open(path,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('masked', n, 'atoms')
