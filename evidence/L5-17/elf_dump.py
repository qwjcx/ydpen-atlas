#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-17 elf_dump.py — 纯标准库 ELF64 解析（两个已安装 .so）。
用法: python elf_dump.py <so1> [so2 ...] --json <out.json>
输出: ELF 头/section 摘要/DT_NEEDED/SONAME/RUNPATH/dynsym 计数/JS*Proxy 类成员分类。
"""
import struct, sys, os, json, hashlib, re, collections

def cstr(b, off):
    e = b.index(b'\0', off)
    return b[off:e].decode('latin1')

def parse(path):
    b = open(path, 'rb').read()
    e_type, e_machine = struct.unpack_from('<HH', b, 16)
    e_shoff, = struct.unpack_from('<Q', b, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x3A)
    secs = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        name, typ, flags, addr, offset, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', b, off)
        secs.append(dict(nameoff=name, typ=typ, flags=flags, addr=addr, offset=offset, size=size, link=link, info=info, align=align, entsize=entsize))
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
            out.append(dict(name=name, bind=st_info >> 4, type=st_info & 0xf, shndx=st_shndx, value=st_value, size=st_size))
        return out
    dynsym = []
    symtab_s = []
    for s in secs:
        if s['typ'] == 11:
            dynsym = symtab(s)
        if s['typ'] == 2:
            symtab_s = symtab(s)
    dyn = []
    for s in secs:
        if s['typ'] == 6:
            for k in range(s['size'] // 16):
                tag, val = struct.unpack_from('<qQ', b, s['offset'] + k * 16)
                dyn.append((tag, val))
    strtab = next((s for s in secs if s['name'] == '.dynstr'), None)
    needed = []; soname = None; rpath = []; runpath = []
    for tag, val in dyn:
        if tag == 0:
            break
        if tag == 1 and strtab:
            needed.append(cstr(b, strtab['offset'] + val))
        if tag == 14 and strtab:
            soname = cstr(b, strtab['offset'] + val)
        if tag == 15 and strtab:
            rpath.append(cstr(b, strtab['offset'] + val))
        if tag == 29 and strtab:
            runpath.append(cstr(b, strtab['offset'] + val))
    return dict(size=len(b), sha256=hashlib.sha256(b).hexdigest(), e_type=e_type, e_machine=e_machine,
                secs=secs, dynsym=dynsym, symtab_count=len(symtab_s), needed=needed,
                soname=soname, rpath=rpath, runpath=runpath)

def js_members(defined, cls):
    pre = '_ZN%d%s' % (len(cls), cls)
    out = []
    for s in defined:
        n = s['name']
        if not n.startswith(pre):
            continue
        rest = n[len(pre):]
        j = 0
        while j < len(rest) and rest[j].isdigit():
            j += 1
        if j == 0:
            continue
        ln = int(rest[:j]); mem = rest[j:j + ln]; tail = rest[j + ln:]
        if len(rest) < j + ln:
            continue
        kind = 'other'
        if mem == 'OnGCCollect':
            kind = 'lifecycle'
        elif 'JQAsyncCallbackInfo' in tail:
            kind = 'async_method'
        elif 'JQFunctionCallbackInfo' in tail:
            kind = 'sync_method'
        elif 'basic_string' in tail:
            kind = 'signal_sender'
        out.append(dict(member=mem, kind=kind, size=s['size'], symbol=n))
    # dedupe by member+kind (keep first)
    seen = set(); res = []
    for m in out:
        k = (m['member'], m['kind'])
        if k in seen:
            continue
        seen.add(k); res.append(m)
    return res

def summarize(path):
    r = parse(path)
    ds = r['dynsym']
    named = [s for s in ds if s['name']]
    defined = [s for s in named if s['shndx'] != 0]
    undef = [s for s in named if s['shndx'] == 0]
    classes = {}
    for s in defined:
        m = re.match(r'_ZN\d+(JS\w+?Proxy)\d', s['name'])
        if m:
            classes.setdefault(m.group(1), [])
    for cls in classes:
        classes[cls] = js_members(defined, cls)
    out = {'file': os.path.basename(path), 'size': r['size'], 'sha256': r['sha256'],
           'e_type': r['e_type'], 'e_machine': r['e_machine'],
           'sections': {s['name']: s['size'] for s in r['secs'] if s['name'] in ('.text', '.rodata', '.data.rel.ro', '.dynamic', '.data', '.eh_frame')},
           'symtab_count': r['symtab_count'],
           'dynsym_named': len(named), 'dynsym_defined': len(defined), 'dynsym_undefined': len(undef),
           'needed': r['needed'], 'needed_count': len(r['needed']), 'soname': r['soname'],
           'runpath': r['runpath'], 'rpath': r['rpath'],
           'js_classes': classes,
           'ydal_members': ydal_members(defined),
           'quickjs_imports': sorted(set(s['name'] for s in undef if s['name'].startswith(('JS_', '__JS_', 'js_')))),
           'exports_interest': sorted(set(s['name'] for s in defined if re.search(r'custom_init_jsapis|module_init_jsapis|YEntranceExamSprint|AiBookCenterSign|formatAiBookCenterUrl', s['name']))),
           'imports_interest': sorted(set(s['name'] for s in undef if re.search(r'YHttpCommonParams|YAppHelper|YQueryResult|cpr', s['name'])))[:40]}
    return out

def ydal_members(defined):
    tokens = ['YEntranceExamSprintDbPrivate', 'YEntranceExamSprintModulePrivate',
              'YEntranceExamSprintCommon', 'YEntranceExamSprintDb', 'YEntranceExamSprintModule']
    out = {}
    for s in defined:
        n = s['name']
        if 'YEntranceExamSprint' not in n:
            continue
        for t in tokens:
            pos = n.find(t)
            if pos < 0:
                continue
            rest = n[pos + len(t):]
            j = 0
            while j < len(rest) and rest[j].isdigit():
                j += 1
            if j == 0:
                continue
            ln = int(rest[:j])
            mem = rest[j:j + ln]
            if len(mem) != ln:
                continue
            out.setdefault(t, set()).add(mem)
            break
    return {k: sorted(v) for k, v in out.items()}

args = sys.argv[1:]
outp = None
if '--json' in args:
    i = args.index('--json'); outp = args[i + 1]; args = args[:i] + args[i + 2:]
rep = {}
for p in args:
    s = summarize(p)
    rep[s['file']] = s
    print(s['file'], s['size'], 'dynsym', s['dynsym_named'], 'defined', s['dynsym_defined'], 'undef', s['dynsym_undefined'], 'needed', s['needed_count'])
    for cls, v in s['js_classes'].items():
        print(' ', cls, len(v), dict(collections.Counter(m['kind'] for m in v)))
        for m in v:
            print('   ', m['kind'], m['member'], m['size'])
if outp:
    json.dump(rep, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
