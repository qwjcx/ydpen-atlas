#!/usr/bin/env python3
"""L5-33 elf_dump.py - pure-stdlib ELF64 parser (no readelf/nm/pyelftools needed).
Usage: python3 elf_dump.py <unpacked_dir> <out_dir>
Finds every *.so under <unpacked_dir>, writes elf_report.json, so_api.json, elf_summary.txt.
Report keys are unpacked-relative paths only."""
import os, sys, json, struct, hashlib, collections, glob, re

SHT = {0:'NULL',1:'PROGBITS',2:'SYMTAB',3:'STRTAB',4:'RELA',5:'HASH',6:'DYNAMIC',7:'NOTE',8:'NOBITS',9:'REL',11:'DYNSYM',14:'INIT_ARRAY',15:'FINI_ARRAY',16:'PREINIT_ARRAY'}
STB = {0:'LOCAL',1:'GLOBAL',2:'WEAK'}
STT = {0:'NOTYPE',1:'OBJECT',2:'FUNC',3:'SECTION',4:'FILE',6:'TLS',10:'IFUNC'}

def cstr(b, off):
    e = b.index(b'\0', off)
    return b[off:e].decode('latin1')

def parse(path):
    b = open(path, 'rb').read()
    ident = b[:16]
    ei_class, ei_data = b[4], b[5]
    e_type, e_machine = struct.unpack_from('<HH', b, 16)
    e_shoff, = struct.unpack_from('<Q', b, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x3A)
    secs = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        name, typ, flags, addr, offset, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', b, off)
        secs.append(dict(i=i, nameoff=name, typ=typ, flags=flags, addr=addr, offset=offset, size=size, link=link, info=info, align=align, entsize=entsize))
    shstr = secs[e_shstrndx]
    for s in secs:
        s['name'] = cstr(b, shstr['offset'] + s['nameoff'])
    def symtab(sec):
        out = []
        strsec = secs[sec['link']]
        for k in range(sec['size'] // sec['entsize']):
            o = sec['offset'] + k * sec['entsize']
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', b, o)
            name = cstr(b, strsec['offset'] + st_name) if st_name else ''
            out.append(dict(name=name, bind=st_info >> 4, type=st_info & 0xf, vis=st_other & 3, shndx=st_shndx, value=st_value, size=st_size))
        return out
    dynsym = []; symtab_s = []
    for s in secs:
        if s['typ'] == 11: dynsym = symtab(s)
        if s['typ'] == 2: symtab_s = symtab(s)
    dyn = []
    for s in secs:
        if s['typ'] == 6:
            for k in range(s['size'] // 16):
                tag, val = struct.unpack_from('<qQ', b, s['offset'] + k * 16)
                dyn.append((tag, val))
    strtab = next((s for s in secs if s['name'] == '.dynstr'), None)
    needed = []; soname = None; rpath = []; runpath = []
    for tag, val in dyn:
        if tag == 0: break
        if tag == 1 and strtab: needed.append(cstr(b, strtab['offset'] + val))
        if tag == 14 and strtab: soname = cstr(b, strtab['offset'] + val)
        if tag == 15 and strtab: rpath.append(cstr(b, strtab['offset'] + val))
        if tag == 29 and strtab: runpath.append(cstr(b, strtab['offset'] + val))
    return dict(size=len(b), sha256=hashlib.sha256(b).hexdigest(), md5=hashlib.md5(b).hexdigest(), ident=ident.hex(), ei_class=ei_class, ei_data=ei_data,
                e_type=e_type, e_machine=e_machine, sections=[{'name': s['name'], 'type': SHT.get(s['typ'], str(s['typ'])), 'size': s['size']} for s in secs],
                dynsym=dynsym, symtab_count=len(symtab_s), needed=needed, soname=soname, rpath_present=bool(rpath), runpath_present=bool(runpath))

def split_mangled(sym):
    if not sym.startswith('_ZN'): return None
    i, comps = 3, []
    while i < len(sym) and sym[i] != 'E':
        j = i
        while j < len(sym) and sym[j].isdigit(): j += 1
        if j == i: break
        ln = int(sym[i:j]); comps.append(sym[j:j + ln]); i = j + ln
    if len(comps) < 2: return None
    return comps

def main():
    src, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    files = sorted(os.path.relpath(p, src).replace(os.sep, '/') for p in glob.glob(os.path.join(src, '**', '*.so'), recursive=True))
    report = {}; apidoc = {}; lines = []; L = lines.append
    for rel in files:
        r = parse(os.path.join(src, rel))
        ds = r['dynsym']
        exp = [s for s in ds if s['shndx'] != 0]
        und = [s for s in ds if s['shndx'] == 0 and s['name']]
        funcs = [s for s in exp if (s['type'] & 0xf) == 2]
        prefix = collections.Counter(); classes = collections.defaultdict(set)
        for s in exp:
            c = split_mangled(s['name'])
            if c:
                prefix[c[0]] += 1
                if len(c) >= 2: classes[c[0]].add(c[1])
        r['summary'] = dict(dynsym=len(ds), exported=len(exp), exported_func=len(funcs), imported=len(set(s['name'] for s in und)),
                            mangled_classes=len(prefix), mangled_methods=sum(len(v) for v in classes.values()))
        r['exported_named'] = [dict(name=s['name'], type=STT.get(s['type'] & 0xf, str(s['type'])), bind=STB.get(s['bind'], str(s['bind'])), size=s['size'], value=s['value']) for s in exp if s['name']]
        r['imported'] = sorted(set(s['name'] for s in und))
        r['mangled_class_prefix_top'] = prefix.most_common(40)
        r['classes'] = {k: sorted(v) for k, v in sorted(classes.items())}
        nested = collections.defaultdict(set)
        for s in exp:
            c = split_mangled(s['name'])
            if c and all(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', x) for x in c):
                nested['::'.join(c[:-1])].add(c[-1])
        r['nested_groups'] = {k: sorted(v) for k, v in sorted(nested.items())}
        report[rel] = r
        apidoc[rel] = {'soname': r['soname'], 'needed': r['needed'], 'summary': r['summary'], 'classes': r['classes'], 'nested_groups': r['nested_groups'], 'imported': r['imported']}
        L('=== %s ===' % rel)
        L('  sha256 %s  size %d' % (r['sha256'], r['size']))
        L('  ELF class=%d data=%d type=%d machine=%d ident=%s' % (r['ei_class'], r['ei_data'], r['e_type'], r['e_machine'], r['ident']))
        L('  SONAME=%s NEEDED=%s RPATH_PRESENT=%s RUNPATH_PRESENT=%s' % (r['soname'], r['needed'], r['rpath_present'], r['runpath_present']))
        L('  sections=%d  .symtab syms=%d' % (len(r['sections']), r['symtab_count']))
        L('  dynsym=%d exported=%d exported_FUNC=%d imported=%d' % (len(ds), r['summary']['exported'], r['summary']['exported_func'], r['summary']['imported']))
        L('  mangled classes=%d methods=%d' % (r['summary']['mangled_classes'], r['summary']['mangled_methods']))
        L('  top mangled class prefixes: %s' % prefix.most_common(15))
        for c in sorted(classes):
            L('    %s (%d): %s' % (c, len(classes[c]), ', '.join(sorted(classes[c]))))
        L('  exported named (%d):' % len(r['exported_named']))
        for e in r['exported_named']:
            L('    %s  %s %s size=%d' % (e['name'], e['type'], e['bind'], e['size']))
        L('  imported (%d): %s' % (len(r['imported']), r['imported']))
        L('')
    json.dump(report, open(os.path.join(outdir, 'elf_report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(apidoc, open(os.path.join(outdir, 'so_api.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(os.path.join(outdir, 'elf_summary.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    for rel in files:
        s = report[rel]['summary']
        print(rel, 'dynsym', s['dynsym'], 'exp', s['exported'], 'func', s['exported_func'], 'imp', s['imported'], 'classes', s['mangled_classes'], 'methods', s['mangled_methods'])

if __name__ == '__main__':
    main()
