#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""elf_scan.py - L5-25 YoudaoOpenEar 包内两个 .so 的只读 ELF64 解析（纯标准库）。
输入: 默认从 __file__ 上溯 ../../../vault_evidence_raw/L5-25/8001736586947101.amr 读取 zip 内 *.so
      （可用环境变量 L525_AMR 覆盖；不落盘原始二进制）。
输出: elf_report.json（ELF 头/section 摘要/DT_NEEDED/dynsym 全表/JS*Proxy 类成员/导入/导出）。
脱敏: DT_RPATH（厂商构建路径）仅记录段数不落原值；DT_RUNPATH 同。"""
import struct, os, json, hashlib, collections, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
AMR = os.environ.get('L525_AMR') or os.path.normpath(os.path.join(HERE, '..', '..', '..', 'vault_evidence_raw', 'L5-25', '8001736586947101.amr'))
OUT = os.path.join(HERE, 'elf_report.json')
STB = {0: 'LOCAL', 1: 'GLOBAL', 2: 'WEAK'}
STT = {0: 'NOTYPE', 1: 'OBJECT', 2: 'FUNC', 3: 'SECTION', 4: 'FILE', 6: 'TLS', 10: 'IFUNC'}

def cstr(b, off):
    e = b.index(b'\0', off)
    return b[off:e].decode('latin1')

def parse(b):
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
    for s in secs:
        if s['typ'] == 11:
            dynsym = symtab(s)
    dyn = []
    for s in secs:
        if s['typ'] == 6:
            for k in range(s['size'] // 16):
                tag, val = struct.unpack_from('<qQ', b, s['offset'] + k * 16)
                dyn.append((tag, val))
    strtab = next((s for s in secs if s['name'] == '.dynstr'), None)
    needed = []; soname = None; rpath_n = 0; runpath_n = 0
    for tag, val in dyn:
        if tag == 0: break
        if tag == 1 and strtab: needed.append(cstr(b, strtab['offset'] + val))
        if tag == 14 and strtab: soname = cstr(b, strtab['offset'] + val)
        if tag == 15 and strtab: rpath_n += len(cstr(b, strtab['offset'] + val).split(':'))
        if tag == 29 and strtab: runpath_n += len(cstr(b, strtab['offset'] + val).split(':'))
    return dict(size=len(b), sha256=hashlib.sha256(b).hexdigest(), md5=hashlib.md5(b).hexdigest(),
                ident=ident.hex(), e_type=e_type, e_machine=e_machine,
                secs=[dict(name=s['name'], typ=s['typ'], size=s['size'], addr=s['addr']) for s in secs if s['size']],
                dynsym=dynsym, needed=needed, soname=soname,
                rpath_redacted=True, rpath_segments=rpath_n, runpath_segments=runpath_n)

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
    z = zipfile.ZipFile(AMR)
    files = sorted(n for n in z.namelist() if n.endswith('.so'))
    report = {}
    for n in files:
        b = z.read(n)
        r = parse(b)
        ds = r['dynsym']
        classes = collections.defaultdict(set); others = collections.Counter(); ns_all = collections.Counter()
        for s in ds:
            c = split_mangled(s['name'])
            if c:
                ns_all[c[0]] += 1
                if c[0].startswith('JS') and len(c) >= 2:
                    classes[c[0]].add(c[1])
                else:
                    others[c[0]] += 1
        exp = [s for s in ds if s['shndx'] != 0]
        und = [s for s in ds if s['shndx'] == 0 and s['name']]
        funcs = [s for s in exp if (s['type'] & 0xf) == 2]
        r['file'] = os.path.basename(n)
        r['summary'] = dict(dynsym=len(ds), exported=len(exp), exported_func=len(funcs), imported=len(und),
                            js_classes=len(classes), js_methods=sum(len(v) for v in classes.values()),
                            mangled_top=dict(ns_all.most_common(20)))
        r['jsapi'] = {c: sorted(m) for c, m in sorted(classes.items())}
        r['jsapi_nonJS_top'] = others.most_common(20)
        r['exported_named'] = [dict(name=s['name'], type=STT.get(s['type'] & 0xf, str(s['type'])),
                                     bind=STB.get(s['bind'], str(s['bind'])), size=s['size'], shndx=s['shndx'])
                               for s in exp if s['name']]
        r['exported_unmangled'] = [dict(name=s['name'], type=STT.get(s['type'] & 0xf, str(s['type'])),
                                     bind=STB.get(s['bind'], str(s['bind'])), size=s['size'])
                               for s in exp if s['name'] and not s['name'].startswith('_Z')]
        r['imported'] = sorted(set(s['name'] for s in und))
        r.pop('dynsym', None)
        report[r['file']] = r
        print('=== %s ===' % r['file'])
        print('  sha256 %s size %d summary %s' % (r['sha256'], r['size'], {k: v for k, v in r['summary'].items() if k != 'mangled_top'}))
        print('  SONAME=%s NEEDED=%s rpath_segments=%d runpath_segments=%d' % (r['soname'], r['needed'], r['rpath_segments'], r['runpath_segments']))
        for c in sorted(r['jsapi']):
            print('    %s (%d): %s' % (c, len(r['jsapi'][c]), ', '.join(r['jsapi'][c])))
    json.dump(report, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('JSON ->', os.path.basename(OUT))

if __name__ == '__main__':
    main()
