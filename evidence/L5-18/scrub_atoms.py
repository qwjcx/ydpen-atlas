#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mask credential-like atoms in atom_tables.json IN PLACE (prefix 2 chars + '****').
Rules (only credential shapes; minified identifiers with '$' are never touched):
 R1 hex16/32/64: token made only of [0-9a-f] with at least one a-f letter and length 16/32/64
 R2 near-key value: atom adjacent to keyId/keyid/secretKey/appKey/appSecret/STREAM_TTS/accessKey/secret
    (alnum/symbol token, 8..80 chars, contains a digit) -> mask
 R3 symbol-mix: 10+ chars, letters+digit+[@#$%^&*!], no '$' -> mask
 R4 long-random: 32+ chars pure alnum mixed-case+digit -> mask
Whitelist: getBase64StringDataFromFile
Usage: python scrub_atoms.py atom_tables.json"""
import json, sys, re

path = sys.argv[1]
a = json.load(open(path, encoding='utf-8'))
hex_tok = re.compile(r'^(?=[0-9a-fA-F]*[a-fA-F])[0-9a-fA-F]{16}$|^(?=[0-9a-fA-F]*[a-fA-F])[0-9a-fA-F]{32}$|^(?=[0-9a-fA-F]*[a-fA-F])[0-9a-fA-F]{64}$')
alnum_key = re.compile(r'^[A-Za-z0-9+/=@#$%^&*!_-]{8,80}$')
sym_mix = re.compile(r'^(?=.*[A-Za-z])(?=.*\d)(?=.*[@#$%^&*!])[A-Za-z0-9@#$%^&*!]{10,}$')
long_rand = re.compile(r'^[A-Za-z0-9]{32,}$')
nudge = {'STREAM_TTS', 'appKey', 'appSecret', 'secretKey', 'keyId', 'keyid', 'accessKey', 'secret'}
WHITELIST = {'getBase64StringDataFromFile'}
def mix(x):
    return any(c.isdigit() for c in x) and any(c.isupper() for c in x) and any(c.islower() for c in x)
n = 0
for fn, v in a.items():
    at = v['atoms']
    for i, s in enumerate(at):
        if '*' in s or '$' in s or s in WHITELIST:
            continue
        near = ((i > 0 and at[i - 1] in nudge) or (i + 1 < len(at) and at[i + 1] in nudge))
        hit = bool(hex_tok.match(s)) or (near and alnum_key.match(s) and any(c.isdigit() for c in s)) or bool(sym_mix.match(s)) or (bool(long_rand.match(s)) and mix(s))
        if hit:
            at[i] = s[:2] + '****'; n += 1
json.dump(a, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('masked', n, 'atoms (already-scrubbed atoms skipped)')
