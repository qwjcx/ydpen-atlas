#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""elf_dump.py — 纯标准库 ELF64 解析（本机无 readelf/nm/pyelftools）。
输出：ELF 头、section 摘要、DT_NEEDED、dynsym 全表分类统计、JS* 类/方法全表、未定义导入、SYSV/版本信息。"""
import struct, sys, json, hashlib, collections

SHT = {0:'NULL',1:'PROGBITS',2:'SYMTAB',3:'STRTAB',4:'RELA',5:'HASH',6:'DYNAMIC',7:'NOTE',8:'NOBITS',9:'REL',11:'DYNSYM',14:'INIT_ARRAY',15:'FINI_ARRAY',16:'PREINIT_ARRAY'}
STB={0:'LOCAL',1:'GLOBAL',2:'WEAK'}
STT={0:'NOTYPE',1:'OBJECT',2:'FUNC',3:'SECTION',4:'FILE',6:'TLS',10:'IFUNC'}

def cstr(b, off):
    e = b.index(b'\0', off)
    return b[off:e].decode('latin1')

def parse(path):
    b = open(path,'rb').read()
    ident = b[:16]
    ei_class, ei_data = b[4], b[5]
    e_type, e_machine = struct.unpack_from('<HH', b, 16)
    e_shoff, = struct.unpack_from('<Q', b, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x3A)
    secs = []
    for i in range(e_shnum):
        off = e_shoff + i*e_shentsize
        name, typ, flags, addr, offset, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', b, off)
        secs.append(dict(i=i,nameoff=name,typ=typ,flags=flags,addr=addr,offset=offset,size=size,link=link,info=info,align=align,entsize=entsize))
    shstr = secs[e_shstrndx]
    for s in secs:
        s['name'] = cstr(b, shstr['offset']+s['nameoff'])
    def symtab(sec):
        out=[]
        strsec=secs[sec['link']]
        for k in range(sec['size']//sec['entsize']):
            o=sec['offset']+k*sec['entsize']
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', b, o)
            name = cstr(b, strsec['offset']+st_name) if st_name else ''
            out.append(dict(name=name,bind=st_info>>4,type=st_info&0xf,vis=st_other&3,shndx=st_shndx,value=st_value,size=st_size))
        return out
    dynsym=[]; symtab_s=[]
    for s in secs:
        if s['typ']==11: dynsym=symtab(s)
        if s['typ']==2: symtab_s=symtab(s)
    dyn=[]
    for s in secs:
        if s['typ']==6:
            for k in range(s['size']//16):
                tag,val=struct.unpack_from('<qQ', b, s['offset']+k*16)
                dyn.append((tag,val))
    strtab = next((s for s in secs if s['name']=='.dynstr'), None)
    needed=[]; soname=None; rpath=[]; runpath=[]
    for tag,val in dyn:
        if tag==0: break
        if tag==1 and strtab: needed.append(cstr(b,strtab['offset']+val))
        if tag==14 and strtab: soname=cstr(b,strtab['offset']+val)
        if tag==15 and strtab: rpath.append(cstr(b,strtab['offset']+val))
        if tag==29 and strtab: runpath.append(cstr(b,strtab['offset']+val))
    return dict(path=path, size=len(b), sha256=hashlib.sha256(b).hexdigest(), ident=ident.hex(), ei_class=ei_class, ei_data=ei_data, e_type=e_type, e_machine=e_machine, secs=secs, dynsym=dynsym, symtab_count=len(symtab_s), needed=needed, soname=soname, rpath=rpath, runpath=runpath)

def split_mangled(sym):
    if not sym.startswith('_ZN'): return None
    i, comps = 3, []
    while i < len(sym) and sym[i] != 'E':
        j=i
        while j<len(sym) and sym[j].isdigit(): j+=1
        if j==i: break
        ln=int(sym[i:j]); comps.append(sym[j:j+ln]); i=j+ln
    if len(comps)<2: return None
    return comps

def main():
    outp = None; allow = '--allow' in sys.argv
    files=[a for a in sys.argv[1:] if not a.startswith('--')]
    if '--json' in sys.argv:
        outp = sys.argv[sys.argv.index('--json')+1]; files=[f for f in files if f!=outp]
    report={}
    for p in files:
        r=parse(p)
        ds=r['dynsym']
        classes=collections.defaultdict(set)
        others=collections.Counter()
        for s in ds:
            c=split_mangled(s['name'])
            if c:
                if c[0].startswith('JS'):
                    if len(c)>=2: classes[c[0]].add(c[1])
                else: others[c[0]]+=1
        exp=[s for s in ds if s['shndx']!=0]
        und=[s for s in ds if s['shndx']==0 and s['name']]
        funcs=[s for s in exp if (s['type']&0xf)==2]
        r['summary']=dict(dynsym=len(ds), exported=len(exp), exported_func=len(funcs), imported=len(und), js_classes=len(classes), js_methods=sum(len(v) for v in classes.values()))
        r['jsapi']={c:sorted(m) for c,m in sorted(classes.items())}
        r['jsapi_nonJS_top']=others.most_common(20)
        r['exported_named']=[dict(name=s['name'],type=STT.get(s['type']&0xf,str(s['type'])),bind=STB.get(s['bind'],str(s['bind'])),size=s['size']) for s in exp if s['name']]
        r['imported']=sorted(set(s['name'] for s in und))
        report[p.replace('\\','/').split('/')[-1]]=r
        print('=== %s ===' % p.split('/')[-1].split(chr(92))[-1])
        print('  sha256 %s  size %d' % (r['sha256'], r['size']))
        print('  ELF class=%d data=%d type=%d machine=%d ident=%s' % (r['ei_class'], r['ei_data'], r['e_type'], r['e_machine'], r['ident']))
        print('  SONAME=%s NEEDED=%s RPATH=%s RUNPATH=%s' % (r['soname'], r['needed'], r['rpath'], r['runpath']))
        print('  sections: %d  .symtab syms: %d' % (len(r['secs']), r['symtab_count']))
        print('  dynsym=%d exported=%d exported_FUNC=%d imported=%d' % (r['summary']['dynsym'], r['summary']['exported'], r['summary']['exported_func'], r['summary']['imported']))
        print('  JS classes=%d methods=%d' % (r['summary']['js_classes'], r['summary']['js_methods']))
        for c in sorted(r['jsapi']):
            print('    %s (%d): %s' % (c, len(r['jsapi'][c]), ', '.join(r['jsapi'][c])))
        print('  non-JS mangled class prefixes top: %s' % (others.most_common(12),))
        print('  exported named (first 60): %s' % ([x['name'] for x in r['exported_named']][:60],))
        print('  imported (%d): %s' % (len(r['imported']), r['imported'][:40]))
    if outp:
        json.dump(report, open(outp,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
        print('JSON ->', outp)

if __name__=='__main__':
    main()