#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""compare_installed_libs.py — 对比 amr 包内 .so 与笔上已安装 .so（只读静态）。
用法: python compare_installed_libs.py <amr_jsapi.so> <installed_jsapi.so> <amr_business.so> <installed_business.so>
"""
import sys, os, hashlib
here = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(here, 'elf_dump.py'), encoding='utf-8').read().split('def main')[0])

def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
def md5(p): return hashlib.md5(open(p,'rb').read()).hexdigest()
def secbytes(r, n):
    s = [x for x in r['secs'] if x['name'] == n][0]
    b = open(r['path'], 'rb').read()
    return b[s['offset']:s['offset'] + s['size']]

pairs = [('jsapi', sys.argv[1], sys.argv[2]), ('business', sys.argv[3], sys.argv[4])]
for nm, a, b in pairs:
    A = parse(a); B = parse(b)
    print('==', nm)
    print('  amr       ', os.path.basename(a), os.path.getsize(a), 'sha256', sha(a), 'md5', md5(a))
    print('  installed ', os.path.basename(b), os.path.getsize(b), 'sha256', sha(b), 'md5', md5(b))
    print('  dynsym', len(A['dynsym']), 'vs', len(B['dynsym']), 'tuples_equal:',
          [(s['name'], s['type'], s['bind'], s['size']) for s in A['dynsym']] ==
          [(s['name'], s['type'], s['bind'], s['size']) for s in B['dynsym']])
    print('  needed', len(A['needed']), 'vs', len(B['needed']), 'same_set:', set(A['needed']) == set(B['needed']))
    print('  needed only_amr:', sorted(set(A['needed']) - set(B['needed'])))
    print('  needed only_installed:', sorted(set(B['needed']) - set(A['needed'])))
    print('  soname', A['soname'], '->', B['soname'])
    for sec in ['.text', '.rodata', '.data.rel.ro', '.eh_frame', '.hash', '.dynstr']:
        x = secbytes(A, sec); y = secbytes(B, sec)
        print('  %-14s %s %d/%d' % (sec, 'equal' if x == y else 'DIFF', len(x), len(y)))
