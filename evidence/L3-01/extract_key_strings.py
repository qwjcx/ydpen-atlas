#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract exact NUL-terminated printable strings (with file/vaddr offset) containing given keywords."""
import sys, re, os, json
b=open(sys.argv[1],"rb").read()
keys=sys.argv[2:]
res={k:[] for k in keys}
# scan printable runs >=4 bytes
for m in re.finditer(rb"[ -~]{4,}", b):
    s=m.group(); o=m.start()
    try: t=s.decode("ascii")
    except: continue
    for k in keys:
        if k in t and len(res[k])<12:
            res[k].append([hex(o), t[:220]])
out=os.path.join(os.path.dirname(os.path.abspath(__file__)),"key_strings.json")
json.dump(res,open(out,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
for k in keys:
    print("##",k)
    for o,t in res[k][:8]: print("  ",o,repr(t[:160]))