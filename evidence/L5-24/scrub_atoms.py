#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scrub_atoms.py — 对 atom_tables.json 做凭据脱敏（替换为 前2位+****），原地改写。
规则（仅命中凭据，不误伤模块名/标识符）：
 R1 symbol-mix: 10+ 字符、同时含字母+数字+[@#$%^&*!] → 掩码
 R2 alnum-near-key: 紧邻 STREAM_TTS/appKey/appSecret/secretKey/keyId 的 12+ 纯字母数字混合串 → 掩码
 R3 hex-near-key: 紧邻上述关键词的 16 位小写 hex 串 → 掩码
 R4 long-random: 24+ 位纯字母数字且同时含数字/大写/小写（白名单: getBase64StringDataFromFile）→ 掩码
用法: python scrub_atoms.py atom_tables.json"""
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
print('masked', n, 'atoms (already-scrubbed atoms skipped)')