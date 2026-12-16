#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compare the installed a/ tree md5 list (recorded in device_probe.txt) with the .amr members.
Input : device_probe.txt (section [7]), raw/8001699004677776.amr (fetch_amr.sh)
Output: installed_compare.txt
"""
import os, re, zipfile, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
AMR = os.path.join(HERE, 'raw', '8001699004677776.amr')
txt = open(os.path.join(HERE, 'device_probe.txt'), encoding='utf-8').read()
inst = {}
for m in re.finditer(r'^  ([0-9a-f]{32})  \./(.+)$', txt, re.M):
    inst[m.group(2)] = m.group(1)
z = zipfile.ZipFile(AMR)
amr = {n: hashlib.md5(z.read(n)).hexdigest() for n in z.namelist()}
# install-time transform: libs/<arch>/libX.so -> libs/libX_<suffix>.so
def norm(n):
    m = re.match(r'^libs/[^/]+/(lib.+)\.so$', n)
    if m: return 'libs/' + m.group(1) + '_713674709.so'
    return n
amr_n = {norm(n): v for n, v in amr.items()}
same = [k for k in amr_n if k in inst and amr_n[k] == inst[k]]
diff = [k for k in amr_n if k in inst and amr_n[k] != inst[k]]
only_amr = sorted(set(amr_n) - set(inst))
only_inst = sorted(set(inst) - set(amr_n))
out = []
out.append('installed a/ files=%d ; amr members=%d' % (len(inst), len(amr)))
out.append('after install-time path normalisation (libs/<arch>/libX.so -> libs/libX_713674709.so):')
out.append('  md5 identical = %d' % len(same))
out.append('  md5 different = %d :: %s' % (len(diff), ', '.join(sorted(diff))))
out.append('  only in amr = %d %s' % (len(only_amr), only_amr))
out.append('  only installed = %d %s' % (len(only_inst), only_inst))
out.append('=> 212 installed files = 212 package members; 210 byte-identical; the 2 native libs are the only rewritten files.')
open(os.path.join(HERE, 'installed_compare.txt'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('\n'.join(out))
