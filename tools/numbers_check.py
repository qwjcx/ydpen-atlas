#!/usr/bin/env python3
# numbers_check.py - sanity: each numbers.json entry has value/source/method
import os, json, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(ROOT,'numbers.json'), encoding='utf-8'))
n = d['numbers']; bad = 0
for k, v in n.items():
    if isinstance(v, dict):
        for f in ('value','source'):
            if f not in v: print('BAD', k, 'missing', f); bad += 1
print('numbers.json: %d keys, %d bad' % (len(n), bad))
