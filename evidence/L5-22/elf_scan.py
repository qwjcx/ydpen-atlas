#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""elf_scan.py — pure-stdlib ELF64 parser for the two native libs inside the .amr.
用法: python elf_scan.py <解包目录>   # 输出 elf_report.json 到本脚本目录
输出: ELF header, section summary, DT_NEEDED/SONAME, dynsym full table summary,
      JS*Proxy classes/members, imported API, exported named symbols.
脱敏: DT_RPATH/RUNPATH 值不导出（仅记段数 rpath_segments）。
"""
import struct, os, glob, json, hashlib, collections

HERE = os.path.dirname(os.path.abspath(__file__))
APPDIR = os.path.join(os.sys.argv[1] if len(os.sys.argv) > 1 else os.path.join(HERE, 'raw', 'pkg'))
STB = {0: 'LOCAL', 1: 'GLOBAL', 2: 'WEAK'}
STT = {0: 'NOTYPE', 1: 'OBJECT', 2: 'FUNC', 3: 'SECTION', 4: 'FILE', 6: 'TLS', 10: 'IFUNC'}

def cstr(b, off):
    e = b.index(b'\0', off)
    return b[off:e].decode('latin1')

def parse(path):
    b = open(path, 'rb').read()
    ident = b[:16]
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
    dynsym = []
    symtab_s = []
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
    rpath_segments = sum(len(x.split(':')) for x in rpath if x)
    return dict(size=len(b), sha256=hashlib.sha256(b).hexdigest(), md5=hashlib.md5(b).hexdigest(),
                ident=ident.hex(), e_type=e_type, e_machine=e_machine, secs=secs, dynsym=dynsym,
                symtab_count=len(symtab_s), needed=needed, soname=soname,
                rpath_redacted=True, rpath_segments=rpath_segments, runpath_redacted=True,
                runpath_segments=sum(len(x.split(':')) for x in runpath if x))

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
    files = sorted(glob.glob(os.path.join(APPDIR, 'libs', '*', '*.so')))
    report = {}
    for p in files:
        r = parse(p)
        ds = r['dynsym']
        classes = collections.defaultdict(set); others = collections.Counter()
        for s in ds:
            c = split_mangled(s['name'])
            if c:
                if len(c) >= 2 and c[0].startswith('JS'):
                    classes[c[0]].add(c[1])
                else:
                    others[c[0]] += 1
        exp = [s for s in ds if s['shndx'] != 0]
        und = [s for s in ds if s['shndx'] == 0 and s['name']]
        funcs = [s for s in exp if (s['type'] & 0xf) == 2]
        r['file'] = os.path.basename(p)
        r['summary'] = dict(dynsym=len(ds), exported=len(exp), exported_func=len(funcs), imported=len(und),
                            js_classes=len(classes), js_methods=sum(len(v) for v in classes.values()))
        r['jsapi'] = {c: sorted(m) for c, m in sorted(classes.items())}
        r['jsapi_nonJS_top'] = others.most_common(20)
        r['exported_named'] = [dict(name=s['name'], type=STT.get(s['type'] & 0xf, str(s['type'])),
                                     bind=STB.get(s['bind'], str(s['bind'])), size=s['size'],
                                     shndx=s['shndx']) for s in exp if s['name']]
        r['imported'] = sorted(set(s['name'] for s in und))
        r.pop('dynsym', None)
        r.pop('secs', None)
        report[r['file']] = r
        print('=== %s ===' % r['file'])
        print('  sha256 %s size %d summary %s' % (r['sha256'], r['size'], json.dumps(r['summary'])))
        print('  SONAME=%s NEEDED=%s' % (r['soname'], r['needed']))
        print('  rpath_segments=%d runpath_segments=%d' % (r['rpath_segments'], r['runpath_segments']))
        for c in sorted(r['jsapi']):
            print('    %s (%d): %s' % (c, len(r['jsapi'][c]), ', '.join(r['jsapi'][c])))
        top = [s['name'] for s in exp if not s['name'].startswith('_Z')][:40]
        print('  exported non-mangled sample:', top)
    json.dump(report, open(os.path.join(HERE, 'elf_report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('JSON -> elf_report.json')

if __name__ == '__main__':
    main()
