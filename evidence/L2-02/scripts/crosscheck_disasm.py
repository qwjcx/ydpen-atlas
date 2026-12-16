#!/usr/bin/env python3
"""crosscheck_disasm.py - cross-check the L2-02 re-disassembly against the W0 capture.

Compares instruction-by-instruction the .text dump produced by
analyze_guardian.py (evidence/L2-02/01_guardian_run_static.txt) with the W0
independent dump evidence/L2-04/08_guardian_disasm.txt (TEXT_DISASM section),
after stripping ';' annotations. Also compares the binary sha256 recorded in
the W0 header with the sha256 our analyzer recorded.
Usage: python evidence/L2-02/scripts/crosscheck_disasm.py
"""
import sys, re, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
w0 = os.path.join(ROOT, 'evidence', 'L2-04', '08_guardian_disasm.txt')
ours = os.path.join(ROOT, 'evidence', 'L2-02', '01_guardian_run_static.txt')

def parse_w0(path):
    out = {}; on = False
    for ln in open(path, encoding='utf-8', errors='ignore'):
        if ln.startswith('TEXT_DISASM:'): on = True; continue
        if not on: continue
        m = re.match(r'^([0-9a-f]+):\s+(\S+)\s*(.*)$', ln.rstrip('\n'))
        if m:
            out[int(m.group(1), 16)] = (m.group(2), m.group(3).split(';')[0].strip())
    return out

def parse_ours(path):
    out = {}; on = False
    for ln in open(path, encoding='utf-8-sig', errors='ignore'):
        if ln.startswith('## TEXT_DISASM'): on = True; continue
        if on and ln.startswith('## '): break
        if not on: continue
        m = re.match(r'^\s+0x([0-9a-f]+):\s+(\S+)\s*(.*)$', ln.rstrip('\n'))
        if m: out[int(m.group(1), 16)] = (m.group(2), m.group(3).split(';')[0].strip())
    return out

w = parse_w0(w0); o = parse_ours(ours)
common = sorted(set(w) & set(o))
mism = [(a, w[a], o[a]) for a in common if w[a] != o[a]]
print('# disassembly cross-check: L2-04/08_guardian_disasm.txt vs L2-02/01_guardian_run_static.txt')
print('w0_insns=%d l2_02_insns=%d common=%d only_w0=%d only_l2_02=%d' % (len(w), len(o), len(common), len(set(w) - set(o)), len(set(o) - set(w))))
print('mnemonic_operand_mismatches=%d' % len(mism))
for a, x, y in mism[:10]:
    print('  0x%04x w0=%s %s | l2_02=%s %s' % (a, x[0], x[1], y[0], y[1]))
sha_w0 = re.search(r'binary sha256 ([0-9a-f]{64})', open(w0, encoding='utf-8', errors='ignore').read())
sha_ours = re.search(r'sha256=([0-9a-f]{64})', open(ours, encoding='utf-8', errors='ignore').read())
print('w0_header_sha256=%s' % (sha_w0.group(1) if sha_w0 else 'NOT-FOUND'))
print('l2_02_sha256=%s' % (sha_ours.group(1) if sha_ours else 'NOT-FOUND'))
print('sha_match=%s' % bool(sha_w0 and sha_ours and sha_w0.group(1) == sha_ours.group(1)))
