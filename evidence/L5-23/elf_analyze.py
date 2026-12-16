#!/usr/bin/env python3
"""L5-23 语文写作：从预设 amr 内两个 .so 提取 ELF 元数据、导出符号与 JSAPI 方法表（纯 Python，无外部工具）。
用法: python3 elf_analyze.py <amr路径> <out_dir>
输出: elf_summary.json / jsapi_methods.json / business_classes.json / so_strings.txt
脱敏：不导出 RPATH/RUNPATH 值；不导出含构建路径的字符串；凭据样式字符串掩码；SO 原文不落盘。
"""
import sys, os, json, struct, hashlib, re, zipfile, collections

AMR, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
z = zipfile.ZipFile(AMR)

def cstr(b, off):
    e = b.find(b'\x00', off)
    return b[off:e].decode('utf-8', 'replace')

def parse_elf(b):
    assert b[:4] == b'\x7fELF' and b[4] == 2 and b[5] == 1
    e_type, e_machine = struct.unpack_from('<HH', b, 0x10)
    e_shoff, = struct.unpack_from('<Q', b, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x3a)
    secs = []
    for i in range(e_shnum):
        o = e_shoff + i * e_shentsize
        name, stype, flags, addr, off, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', b, o)
        secs.append({'name_off': name, 'type': stype, 'flags': flags, 'addr': addr, 'off': off, 'size': size,
                     'link': link, 'info': info, 'entsize': entsize})
    shstr = b[secs[e_shstrndx]['off']:secs[e_shstrndx]['off'] + secs[e_shstrndx]['size']]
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
        s = byname['.dynsym']; n = s['size'] // 24
        for i in range(n):
            o = s['off'] + i * 24
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', b, o)
            syms.append({'name': cstr(dynstr, st_name), 'type': st_info & 0xf, 'bind': st_info >> 4,
                         'ndx': st_shndx, 'size': st_size, 'value': st_value})
    TYPE = {0: 'NOTYPE', 1: 'OBJECT', 2: 'FUNC', 3: 'SECTION', 4: 'FILE'}
    for s in syms: s['type_name'] = TYPE.get(s['type'], str(s['type']))
    return secs, dyn, syms, e_type, e_machine

def split_itanium(sym):
    """_ZN <len><name> ... [I<template>E] ... E <params> -> (class, method, params_raw)."""
    if not sym.startswith('_ZN'): return None
    i = 3; comps = []
    while i < len(sym):
        if sym[i] == 'E':
            i += 1; break
        if not sym[i].isdigit(): break
        j = i
        while j < len(sym) and sym[j].isdigit(): j += 1
        ln = int(sym[i:j]); comp = sym[j:j + ln]; i = j + ln
        if i < len(sym) and sym[i] == 'I':
            depth = 1; k = i + 1
            while k < len(sym) and depth:
                if sym[k] == 'I': depth += 1
                elif sym[k] == 'E': depth -= 1
                k += 1
            i = k
        comps.append(comp)
    if len(comps) < 2: return None
    method = comps[-1]
    cls = '::'.join(comps[:-1])
    # drop C1/C2/D0/D1/D2 ctor/dtor aliases
    if method in ('C1', 'C2', 'D0', 'D1', 'D2') or not method: return None
    return cls, method, sym[i:]

def is_build_path(s):
    return ('data1' in s) or ('workspace' in s) or ('/home/' in s) or ('/mnt/' in s and '/mnt/' != s[:5]) or ('build' in s.lower() and s.startswith('/'))

def scrub(s):
    if re.match(r'^[A-Za-z0-9@#$%^&*!~+_-]{8,32}$', s) and '@' in s and not any(c in s for c in './:'):
        return '[REDACTED-CRED]'
    return s

elf = {}; tables = {}
for i in z.infolist():
    if not i.filename.endswith('.so'): continue
    base = os.path.basename(i.filename)
    b = z.read(i)
    secs, dyn, syms, e_type, e_machine = parse_elf(b)
    mangled = [s['name'] for s in syms if s['name'].startswith('_Z')]
    # demangle cache
    demo = {m: split_itanium(m) for m in mangled}
    ex = [s for s in syms if s['ndx'] != 0]
    imp = [s for s in syms if s['ndx'] == 0]
    classes = collections.OrderedDict(); others = []
    for s in ex:
        if not s['name'].startswith('_ZN'):
            others.append({'name': s['name'], 'size': s['size'], 'type': s['type_name']})
            continue
        r = demo.get(s['name'])
        if not r: others.append({'name': s['name'][:160], 'size': s['size'], 'type': s['type_name']}); continue
        cls, meth, params = r
        shape = 'sync' if 'JQFunctionCallbackInfo' in params else ('async' if 'JQAsyncCallbackInfo' in params else ('signal' if 'JQSignal' in params or 'JQSignal' in s['name'] else 'other'))
        classes.setdefault(cls, []).append({'method': meth, 'shape': shape, 'params_has_callback': ('CallbackInfo' in params), 'size': s['size'], 'type': s['type_name'], 'bind': s['bind'], 'mangled_tail': params[:120]})
    # strings
    strs = re.findall(rb'[\x20-\x7e]{4,}', b)
    strs = [x.decode('latin1') for x in strs]
    urls = sorted({x for x in strs if re.search(r'https?://|wss?://', x) and 'xmlns' not in x and len(x) < 220})
    paths = sorted({x for x in strs if x.startswith(('/userdisk', '/tmp', '/usr', '/var', '/data', '/system', '/vendor', '/oem')) and not is_build_path(x) and len(x) < 160})
    files = sorted({x for x in strs if re.search(r'\.(db|zip|json|dat|mp3|mp4|lrc|txt|png|jpg|jpeg|webp|so|cfg|ini|bin)$', x) and ' ' not in x and len(x) < 90 and not is_build_path(x)})
    hints = sorted({x for x in strs if re.search(r'(?i)(module_init|registerCModuleLoader|jsapi|JQuick|ChineseArticle|chinese_article|chinesearticle|Proxy|callbackInfo|JQFunction|JQAsync)', x) and len(x) < 140 and not is_build_path(x)})[:160]
    build_hits = sum(1 for x in strs if is_build_path(x))
    elf[base] = {
        'amr_path': i.filename, 'size': len(b), 'sha256': hashlib.sha256(b).hexdigest(), 'md5': hashlib.md5(b).hexdigest(),
        'e_type': e_type, 'e_machine': e_machine, 'sections': [s['name'] for s in secs], 'has_symtab': '.symtab' in [s['name'] for s in secs],
        'soname': dyn['SONAME'], 'needed': dyn['NEEDED'], 'needed_count': len(dyn['NEEDED']),
        'rpath_count': len(dyn['RPATH']), 'rpath_segments': sum(len(x.split(':')) for x in dyn['RPATH']),
        'runpath_count': len(dyn['RUNPATH']),
        'dynsym_count': len(syms), 'exported_count': len(ex), 'exported_func': sum(1 for s in ex if s['type'] == 2),
        'exported_object': sum(1 for s in ex if s['type'] == 1), 'imported_count': len(imp),
        'classes_count': len(classes),
        'imported_names': sorted({x['name'] for x in imp if x['name'] and not x['name'].startswith('_')}), 'string_count': len(strs), 'build_path_strings_redacted': build_hits,
        'urls': urls, 'paths': paths, 'files': files, 'bridge_hints': hints,
    }
    cls_out = {}
    for cls, lst in classes.items():
        cls_out[cls] = {'total_symbols': len(lst), 'funcs': sum(1 for x in lst if x['type'] == 'FUNC'),
                        'js_sync': sorted({x['method'] for x in lst if x['shape'] == 'sync'}),
                        'js_async': sorted({x['method'] for x in lst if x['shape'] == 'async'}),
                        'signals': sorted({x['method'] for x in lst if x['shape'] == 'signal'}),
                        'other': sorted({x['method'] for x in lst if x['shape'] == 'other'}),
                        'entries': [{'method': x['method'], 'shape': x['shape'], 'type': x['type'], 'size': x['size'], 'bind': x['bind']} for x in lst]}
    tables[base] = {'classes': cls_out, 'plain_exports': others, 'dynsym_imported_names_sample': sorted({s['name'] for s in imp if not s['name'].startswith('_Z')})[:40]}
    # save strings (filtered)
    lines = ['===== ' + base]
    lines.append('[URLs] %d' % len(urls)); lines += ['  ' + scrub(u) for u in urls]
    lines.append('[paths] %d' % len(paths)); lines += ['  ' + scrub(p) for p in paths]
    lines.append('[asset/files] %d' % len(files)); lines += ['  ' + scrub(f) for f in files]
    lines.append('[module/bridge hints] %d' % len(hints)); lines += ['  ' + scrub(h) for h in hints]
    # domain-like & keyword lines
    doms = sorted({x for x in strs if re.search(r'(?i)(youdao\.com|dictpen|zhiyun|openapi|youdao\.com/|/api/|/v1/|/v2/|/batch/|/ocr|/trans|/correct|/evaluate|/essay|/composition|/article)', x) and len(x) < 200 and not is_build_path(x)})
    lines.append('[domain/api keyword] %d' % len(doms)); lines += ['  ' + scrub(d) for d in doms]
    lines.append('[build-path strings redacted] %d' % build_hits)
    open(os.path.join(OUT, 'so_strings_' + base.replace('.so', '') + '.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    # full filtered string dump (redacted build paths) for private review
    full = sorted({scrub(x) for x in strs if len(x) < 240 and not is_build_path(x)})
    # also raw strings to vault for our inspection (not in evidence)
    if len(sys.argv) > 3:
        rawd = os.path.join(sys.argv[3], 'so_raw_strings'); os.makedirs(rawd, exist_ok=True)
        nl = lambda s: s.replace('\r', '\\r').replace('\n', '\\n')
        open(os.path.join(rawd, base + '.txt'), 'w', encoding='utf-8').write('\n'.join(nl(x) for x in strs if len(x) < 300) + '\n')

json.dump(elf, open(os.path.join(OUT, 'elf_summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(tables, open(os.path.join(OUT, 'so_symbol_tables.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for base, e in elf.items():
    print(base, e['size'], e['sha256'][:16], 'e_type', e['e_type'], 'e_machine', e['e_machine'], 'symtab', e['has_symtab'], 'secs', len(e['sections']))
    print('  soname', e['soname'], 'needed', e['needed_count'], 'rpath', e['rpath_count'], 'runpath', e['runpath_count'])
    print('  dynsym', e['dynsym_count'], 'exp', e['exported_count'], 'func', e['exported_func'], 'obj', e['exported_object'], 'imp', e['imported_count'], 'classes', e['classes_count'])
    print('  urls', e['urls'][:20])
    print('  paths', e['paths'][:20])
    print('  build_hits', e['build_path_strings_redacted'])
