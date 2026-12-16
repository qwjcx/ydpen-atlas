#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""jsapi_table.py - classify JSDictationProxy dynsym members from elf_report.json.
Sync = JQFunctionCallbackInfo; async = JQAsyncCallbackInfo; callbacks = on* signal slots;
internal = initObserver/OnGCCollect/ctor/dtor.
Usage: python3 jsapi_table.py <elf_report.json> <jsapi_table.json> <jsapi_table.txt>"""
import sys, json, re

def main():
    src, jout, tout = sys.argv[1], sys.argv[2], sys.argv[3]
    e = json.load(open(src, encoding='utf-8'))
    out = {}; lines = []
    for path, r in e.items():
        base = path.split('/')[-1]
        info = dict(size=r['size'], sha256=r['sha256'], summary=r['summary'],
                    needed_count=len(r['needed']), rpath_present=bool(r.get('rpath')),
                    runpath=r.get('runpath', []))
        if 'JSDictationProxy' in r.get('jsapi', {}):
            cls = 'JSDictationProxy'
            members = [s for s in r['dynsym'] if s['name'].startswith('_ZN16JSDictationProxy')]
            sync = []; async_ = []; callbacks = []; internal = []; ctor_dtor = []
            for s in members:
                n = s['name']
                m = re.match(r'^_ZN16JSDictationProxy(\d+)(.*)$', n)
                if not m: continue
                ln = int(m.group(1)); rest = m.group(2)
                meth = rest[:ln]
                if 'JQFunctionCallbackInfo' in rest: sync.append(meth)
                elif 'JQAsyncCallbackInfo' in rest: async_.append(meth)
                elif meth in ('C1','C2','D0','D1','D2'): ctor_dtor.append(meth)
                elif meth in ('initObserver','OnGCCollect'): internal.append(meth)
                else: callbacks.append(meth)
            info['class'] = cls
            info['class_method_count'] = len(r['jsapi'][cls])
            info['sync'] = sorted(sync); info['async'] = sorted(async_)
            info['callbacks_signals'] = sorted(callbacks)
            info['internal'] = sorted(set(internal)); info['ctor_dtor_symbols'] = sorted(ctor_dtor)
            info['member_symbol_count'] = len(members)
            lines.append('== %s (%s, %d B)' % (base, cls, r['size']))
            lines.append('summary %s' % json.dumps(r['summary'], ensure_ascii=False))
            lines.append('sync (%d): %s' % (len(sync), ', '.join(sorted(sync))))
            lines.append('async (%d): %s' % (len(async_), ', '.join(sorted(async_))))
            lines.append('callbacks/signals (%d): %s' % (len(callbacks), ', '.join(sorted(callbacks))))
            lines.append('internal (%d): %s ; ctor/dtor symbols: %s' % (len(set(internal)), ', '.join(sorted(set(internal))), ', '.join(sorted(ctor_dtor))))
        plain = sorted(s['name'] for s in r['dynsym'] if s['shndx'] != 0 and s['name'] and not s['name'].startswith('_Z') and s['name'] not in ('_edata','__end__','_end','__bss_start__','_end'))
        info['plain_exported'] = plain
        info['quickjs_imports'] = sorted(set(s['name'] for s in r['dynsym'] if s['shndx'] == 0 and s['name'].startswith('JS_')))
        out[base] = info
    json.dump(out, open(jout,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
    open(tout,'w',encoding='utf-8').write('\n'.join(lines)+'\n')
    print('\n'.join(lines))

if __name__ == '__main__':
    main()
