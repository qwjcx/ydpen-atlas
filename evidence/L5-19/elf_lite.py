#!/usr/bin/env python3
"""Minimal ELF64 LSB reader (no external tools): sections, dynamic NEEDED/SONAME/RPATH, dynsym names.
用法: python3 elf_lite.py <file.so> [out.json]"""
import sys, struct, json, hashlib

def parse(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'\x7fELF' and b[4] == 2 and b[5] == 1, 'not ELF64 LSB'
    e_shoff = struct.unpack_from('<Q', b, 0x28)[0]
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x3a)
    e_type, e_machine = struct.unpack_from('<HH', b, 0x10)
    secs = []
    for i in range(e_shnum):
        o = e_shoff + i * e_shentsize
        name, stype, flags, addr, off, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', b, o)
        secs.append({'name_off': name, 'type': stype, 'flags': flags, 'addr': addr, 'off': off, 'size': size,
                     'link': link, 'info': info, 'entsize': entsize})
    shstr = b[secs[e_shstrndx]['off']:secs[e_shstrndx]['off'] + secs[e_shstrndx]['size']]
    def cstr(tab, off):
        e = tab.find(b'\x00', off)
        return tab[off:e].decode('utf-8', 'replace')
    for s in secs:
        s['name'] = cstr(shstr, s['name_off'])
    byname = {s['name']: s for s in secs}
    dynstr = b''
    if '.dynstr' in byname:
        ds = byname['.dynstr']; dynstr = b[ds['off']:ds['off'] + ds['size']]
    dyn = {'NEEDED': [], 'SONAME': [], 'RPATH': [], 'RUNPATH': []}
    if '.dynamic' in byname:
        d = byname['.dynamic']
        for o in range(d['off'], d['off'] + d['size'], 16):
            tag, val = struct.unpack_from('<qQ', b, o)
            if tag == 0: break
            if tag == 1: dyn['NEEDED'].append(cstr(dynstr, val))
            elif tag == 14: dyn['SONAME'].append(cstr(dynstr, val))
            elif tag == 15: dyn['RPATH'].append(cstr(dynstr, val))
            elif tag == 29: dyn['RUNPATH'].append(cstr(dynstr, val))
    syms = []
    if '.dynsym' in byname:
        s = byname['.dynsym']
        n = s['size'] // 24
        for i in range(n):
            o = s['off'] + i * 24
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', b, o)
            syms.append({'name': cstr(dynstr, st_name), 'type': st_info & 0xf, 'bind': st_info >> 4, 'ndx': st_shndx, 'size': st_size, 'value': st_value})
    TYPE = {0: 'NOTYPE', 1: 'OBJECT', 2: 'FUNC', 3: 'SECTION', 4: 'FILE'}
    for s in syms: s['type_name'] = TYPE.get(s['type'], str(s['type']))
    return {'file': os.path.basename(path), 'size': len(b), 'sha256': hashlib.sha256(b).hexdigest(), 'md5': hashlib.md5(b).hexdigest(),
            'e_type': e_type, 'e_machine': e_machine,
            'sections': [s['name'] for s in secs], 'has_symtab': '.symtab' in byname,
            'needed': dyn['NEEDED'], 'soname': dyn['SONAME'], 'rpath': dyn['RPATH'], 'runpath': dyn['RUNPATH'],
            'dynsym_count': len(syms), 'exported_count': sum(1 for s in syms if s['ndx'] != 0),
            'exported_func': sum(1 for s in syms if s['ndx'] != 0 and s['type'] == 2),
            'exported_object': sum(1 for s in syms if s['ndx'] != 0 and s['type'] == 1),
            'imported_count': sum(1 for s in syms if s['ndx'] == 0), 'dynsym': syms}

import os
if __name__ == '__main__':
    r = parse(sys.argv[1])
    if len(sys.argv) > 2:
        json.dump(r, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
    print(r['file'], r['size'], r['sha256'][:12], 'e_type', r['e_type'], 'e_machine', r['e_machine'], 'sections', len(r['sections']), 'symtab', r['has_symtab'])
    print(' soname', r['soname'], 'needed', len(r['needed']), 'rpath?', bool(r['rpath']), 'runpath?', bool(r['runpath']))
    print(' dynsym', r['dynsym_count'], 'exp', r['exported_count'], 'func', r['exported_func'], 'obj', r['exported_object'], 'imp', r['imported_count'])
