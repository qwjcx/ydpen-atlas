#!/usr/bin/env python3
"""Minimal ELF64 little-endian inspector for L5-36 native libs (no third-party deps).
Usage: python analyze_elf.py <lib.so> <out_json> [<mangled_out.txt>]
"""
import sys, os, json, hashlib, struct, collections

def build_elf(p):
    b = open(p, 'rb').read()
    assert b[:4] == b'\x7fELF' and b[4] == 2 and b[5] == 1, 'expected ELF64 LE'
    e_shoff, = struct.unpack_from('<Q', b, 0x28)
    e_flags, = struct.unpack_from('<I', b, 0x30)
    e_ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHHHHH', b, 0x34)
    e_type, e_machine, e_version, e_entry, e_phoff = struct.unpack_from('<HHIQQ', b, 0x10)
    # program headers
    phdrs = []
    for i in range(e_phnum):
        off = e_phoff + i * e_phentsize
        p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack_from('<IIQQQQQQ', b, off)
        phdrs.append({'type': p_type, 'flags': p_flags, 'offset': p_offset, 'vaddr': p_vaddr, 'filesz': p_filesz, 'memsz': p_memsz})
    # section headers
    shs = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size, sh_link, sh_info, sh_addralign, sh_entsize = struct.unpack_from('<IIQQQQIIQQ', b, off)
        shs.append({'idx': i, 'name_off': sh_name, 'type': sh_type, 'flags': sh_flags, 'addr': sh_addr, 'offset': sh_offset, 'size': sh_size, 'link': sh_link, 'info': sh_info, 'entsize': sh_entsize})
    shstr = b[shs[e_shstrndx]['offset']:shs[e_shstrndx]['offset'] + shs[e_shstrndx]['size']]
    def cstr(tab, o):
        e = tab.find(b'\x00', o)
        return tab[o:e].decode('utf-8', 'replace')
    for s in shs:
        s['name'] = cstr(shstr, s['name_off'])
    # dynamic
    dyn = []
    dynsec = next((s for s in shs if s['type'] == 6), None)
    if dynsec:
        for o in range(0, dynsec['size'], 16):
            tag, val = struct.unpack_from('<qQ', b, dynsec['offset'] + o)
            dyn.append((tag, val))
    # dynstr/dynsym
    dynsym = next((s for s in shs if s['type'] == 11), None)
    strtab = b[shs[dynsym['link']]['offset']:shs[dynsym['link']]['offset'] + shs[dynsym['link']]['size']] if dynsym else b''
    syms = []
    if dynsym:
        ent = dynsym['entsize'] or 24
        for o in range(0, dynsym['size'], ent):
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', b, dynsym['offset'] + o)
            name = cstr(strtab, st_name) if st_name else ''
            bind = st_info >> 4; typ = st_info & 0xf; vis = st_other & 3
            syms.append({'name': name, 'bind': bind, 'type': typ, 'vis': vis, 'shndx': st_shndx, 'value': st_value, 'size': st_size})
    return b, {'e_type': e_type, 'e_machine': e_machine, 'e_flags': e_flags, 'e_entry': e_entry, 'phdrs': phdrs,
               'sections': shs, 'dynamic': dyn, 'dynsyms': syms}

BIND = {0:'LOCAL',1:'GLOBAL',2:'WEAK',10:'GNU_UNIQUE'}
TYPE = {0:'NOTYPE',1:'OBJECT',2:'FUNC',3:'SECTION',4:'FILE',5:'COMMON',6:'TLS',10:'IFUNC'}
DT = {0:'NULL',1:'NEEDED',2:'PLTRELSZ',3:'PLTGOT',4:'HASH',5:'STRTAB',6:'SYMTAB',7:'RELA',8:'RELASZ',9:'RELAENT',10:'STRSZ',11:'SYMENT',12:'INIT',13:'FINI',14:'SONAME',15:'RPATH',16:'SYMBOLIC',17:'REL',18:'RELSZ',19:'RELENT',20:'PLTREL',21:'DEBUG',22:'TEXTREL',23:'JMPREL',24:'BIND_NOW',25:'INIT_ARRAY',26:'FINI_ARRAY',27:'INIT_ARRAYSZ',28:'FINI_ARRAYSZ',29:'RUNPATH',30:'FLAGS',0x6ffffffb:'FLAGS_1'}

def main():
    p, out = sys.argv[1], sys.argv[2]
    b, e = build_elf(p)
    # dynamic tag table
    dt = collections.defaultdict(list)
    for tag, val in e['dynamic']:
        dt[DT.get(tag, hex(tag))].append(val)
    needed = []
    strsec = next((s for s in e['sections'] if s['name'] == '.dynstr'), None)
    if strsec:
        sb = b[strsec['offset']:strsec['offset'] + strsec['size']]
        for off in dt.get('NEEDED', []):
            en = sb.find(b'\x00', off); needed.append(sb[off:en].decode('utf-8', 'replace'))
    def one(tag):
        sec = next((s for s in e['sections'] if s['name'] == '.dynstr'), None)
        if not sec or tag not in dt: return None
        sb = b[sec['offset']:sec['offset'] + sec['size']]
        off = dt[tag][0]; en = sb.find(b'\x00', off)
        return sb[off:en].decode('utf-8', 'replace')
    defined = []; undef = []
    for s in e['dynsyms']:
        if not s['name']: continue
        rec = dict(s); rec['bind_s'] = BIND.get(s['bind'], str(s['bind'])); rec['type_s'] = TYPE.get(s['type'], str(s['type']))
        if s['shndx'] == 0: undef.append(rec)
        else: defined.append(rec)
    info = {
        'file': os.path.basename(p),
        'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest(), 'md5': hashlib.md5(b).hexdigest(),
        'elf': {'class': 'ELF64', 'data': 'LE', 'type': e['e_type'], 'machine': e['e_machine'], 'flags': e['e_flags'], 'entry': e['e_entry']},
        'needed': needed, 'soname': one('SONAME'), 'rpath_present': 'RPATH' in dt, 'runpath_present': 'RUNPATH' in dt,
        'rpath': None if 'RPATH' not in dt else '<redacted-for-card>',
        'sections': [{'name': s['name'], 'type': s['type'], 'addr': s['addr'], 'size': s['size'], 'entsize': s['entsize']} for s in e['sections']],
        'phdr_types': [{'type': p['type'], 'filesz': p['filesz'], 'memsz': p['memsz']} for p in e['phdrs']],
        'dynsym_total': len(e['dynsyms']),
        'dynsym_defined': len(defined), 'dynsym_undef': len(undef),
        'defined_global_func': sorted([s['name'] for s in defined if s['bind'] in (1,2) and s['type'] == 2]),
        'defined_other': sorted(['%s (%s/%s %dB)' % (s['name'], s['bind_s'], s['type_s'], s['size']) for s in defined if not (s['bind'] in (1,2) and s['type'] == 2)]),
        'undef': sorted([s['name'] for s in undef]),
        'defined_count_by_bind_type': dict(collections.Counter('%s/%s' % (s['bind_s'], s['type_s']) for s in defined)),
    }
    json.dump(info, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    mang = sorted({s['name'] for s in defined} | set(info['undef']))
    if len(sys.argv) > 3:
        open(sys.argv[3], 'w', encoding='utf-8').write('\n'.join(mang) + '\n')
    print('OK', info['file'], info['bytes'], 'defined', len(defined), 'undef', len(undef), 'needed', needed, 'soname', info['soname'])

main()
