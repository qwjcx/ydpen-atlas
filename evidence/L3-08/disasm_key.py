#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Targeted AArch64 disassembly + rodata xref report for L3-08 libs (needs capstone).
Usage: python disasm_key.py <libdir> <out.txt>   (libdir holds pulled .so copies)"""
import sys, os, struct
import capstone

def cstr(b, o):
    e = b.find(b'\x00', o)
    return b[o:e].decode('utf-8', 'replace')

def load(path):
    b = open(path, 'rb').read()
    shoff = struct.unpack_from('<Q', b, 40)[0]
    shent, shnum, shstr = struct.unpack_from('<HHH', b, 58)
    secs = []
    for i in range(shnum):
        o = shoff + i * shent
        nm, typ, fl, addr, off, size, link, info, al, en = struct.unpack_from('<IIQQQQIIQQ', b, o)
        secs.append(dict(nm=nm, typ=typ, addr=addr, off=off, size=size, link=link, en=en))
    sh = secs[shstr]
    for x in secs:
        x['name'] = cstr(b, sh['off'] + x['nm'])
    by = {x['name']: x for x in secs}
    syms = []
    ds = by['.dynsym']; st = by['.dynstr']
    for j in range(ds['size'] // ds['en']):
        o = ds['off'] + j * ds['en']
        nm, info, other, shn, val, sz = struct.unpack_from('<IBBHQQ', b, o)
        if nm and shn != 0 and (info & 0xf) == 2:
            syms.append((val, sz, cstr(b, st['off'] + nm)))
    syms.sort()
    return b, secs, by, syms

def v2o(secs, va):
    for s in secs:
        if s['typ'] != 8 and s['addr'] <= va < s['addr'] + s['size']:
            return s['off'] + (va - s['addr'])
    return None

def dis(b, secs, va, size, lines, maxn=400):
    o = v2o(secs, va)
    md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM); md.detail = True
    n = 0
    for ins in md.disasm(b[o:o + size], va):
        note = ''
        if ins.operands and ins.operands[0].type == capstone.arm64.ARM64_OP_IMM and ins.mnemonic in ('bl', 'b'):
            note = ' ; -> 0x%x' % ins.operands[0].imm
        lines.append('  0x%05x  %-7s %s%s' % (ins.address, ins.mnemonic, ins.op_str, note))
        n += 1
        if n >= maxn: break

def find_sym(syms, sub):
    c = [s for s in syms if sub in s[2]]
    return c[0] if c else None

def xrefs(b, secs, by, syms, targets):
    t = by['.text']
    md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM); md.detail = True
    pages = {}; hits = []
    for ins in md.disasm(b[t['off']:t['off'] + t['size']], t['addr']):
        if ins.mnemonic == 'adrp':
            pages[ins.reg_name(ins.operands[0].reg)] = ins.operands[1].imm
        elif ins.mnemonic == 'add' and len(ins.operands) == 3 and ins.operands[2].type == capstone.arm64.ARM64_OP_IMM:
            rn = ins.reg_name(ins.operands[1].reg)
            if rn in pages:
                va = pages[rn] + ins.operands[2].imm
                if va in targets:
                    prev = [s for s in syms if s[0] <= ins.address]
                    owner = prev[-1][2] if prev else '<no-dynsym-func>'
                    hits.append((targets[va], va, ins.address, owner))
    return hits

def main():
    libdir, out = sys.argv[1], sys.argv[2]
    L = []
    # ---- libfuzzy_search.so
    p = os.path.join(libdir, 'libfuzzy_search.so')
    b, secs, by, syms = load(p)
    L.append('==== libfuzzy_search.so')
    for sub, title, maxn in [('_Z20fuzzy_search_version', 'fuzzy_search_version (ret std::string, rodata 0x1b7e8)', 20),
                             ('_ZN11FuzzySearch6search', 'FuzzySearch::search head', 60)]:
        s = find_sym(syms, sub)
        L.append('### %s va=0x%x size=%d' % (title, s[0], s[1]))
        dis(b, secs, s[0], s[1], L, maxn)
    tg = {0x1b7e8: 'ro:version-string(0.0.7)', 0x1b7f0: 'ro:release-failure', 0x1b818: 'ro:release-success',
          0x1b840: 'ro:inited', 0x1b860: 'ro:init[cache]-failure', 0x1b8b0: 'ro:uninit', 0x1b8d0: 'ro:init-failure',
          0x1b910: 'ro:create-cache-failure', 0x1b970: 'ro:create-verify-failure'}
    L.append('### rodata xrefs (.text, ADRP+ADD)')
    for name, va, pc, owner in xrefs(b, secs, by, syms, tg):
        L.append('  %-28s va=0x%x <- pc=0x%x in %s' % (name, va, pc, owner))
    # ---- libyddal_base_dict.so
    p = os.path.join(libdir, 'libyddal_base_dict.so')
    b, secs, by, syms = load(p)
    L.append(''); L.append('==== libyddal_base_dict.so')
    for sub, title, maxn in [('_ZN18YOfflineDictParser16decodeXORDefault', 'YOfflineDictParser::decodeXORDefault', 40),
                             ('_ZN18YOfflineDictParser9decodeXOR', 'YOfflineDictParser::decodeXOR', 80),
                             ('_ZN16YFirstDictParser6decode', 'YFirstDictParser::decode', 40),
                             ('_ZN18YOfflineDictParser10readHeader', 'YOfflineDictParser::readHeader head', 70)]:
        s = find_sym(syms, sub)
        L.append('### %s va=0x%x size=%d' % (title, s[0], s[1]))
        dis(b, secs, s[0], s[1], L, maxn)
    # open() window around the 16-hex rodata compare
    s = find_sym(syms, '_ZN16YFirstDictParser4open')
    L.append('### YFirstDictParser::open window around rodata 0xd9ff compare (va=0x%x size=%d)' % (s[0], s[1]))
    dis(b, secs, 0x6ebc, 0x18, L, 12)
    tg2 = {0xd9ff: 'ro:16hex-const(redacted)', 0xdcbc: 'ro:pinyin-syllable-table', 0xe399: 'ro:pinYinPos',
           0xe3a3: 'ro:pinyinWithNum', 0xe6d9: 'ro:logtag-lookup-poemFuzzy-qsResult', 0xe6f5: 'ro:logtag-realFuzzyKey'}
    L.append('### rodata xrefs (.text, ADRP+ADD)')
    for name, va, pc, owner in xrefs(b, secs, by, syms, tg2):
        L.append('  %-36s va=0x%x <- pc=0x%x in %s' % (name, va, pc, owner))
    # ---- libopencc.so
    p = os.path.join(libdir, 'libopencc.so')
    b, secs, by, syms = load(p)
    L.append(''); L.append('==== libopencc.so')
    for sub, title, maxn in [('opencc_convert_utf8', 'opencc_convert_utf8 head', 40),
                             ('opencc_open', 'opencc_open (C API)', 8)]:
        c = [s for s in syms if s[2] == sub]
        if not c:
            L.append('### %s NOT FOUND' % title); continue
        s = c[0]
        L.append('### %s va=0x%x size=%d' % (title, s[0], s[1]))
        dis(b, secs, s[0], s[1], L, maxn)
    # ---- libpcre32.so.0.0.12
    p = os.path.join(libdir, 'libpcre32.so.0.0.12')
    b, secs, by, syms = load(p)
    L.append(''); L.append('==== libpcre32.so.0.0.12')
    for sub, title, maxn in [('pcre32_version', 'pcre32_version', 12), ('pcre32_exec', 'pcre32_exec head', 24)]:
        c = [s for s in syms if s[2] == sub]
        if not c:
            L.append('### %s NOT FOUND' % title); continue
        s = c[0]
        L.append('### %s va=0x%x size=%d' % (title, s[0], s[1]))
        dis(b, secs, s[0], s[1], L, maxn)
    open(out, 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
    print('wrote', out, 'lines', len(L))

if __name__ == '__main__':
    main()