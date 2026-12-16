#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""elf_dump.py - L5-16 (universal_scan) ELF64 parser (stdlib only).
Outputs ELF header, section summary, DT_NEEDED/SONAME/RUNPATH, dynsym classification, JS* classes/methods, imports.
Use: python elf_dump.py a.so b.so ... --json out.json
RPATH/RUNPATH values are reduced to a placeholder (build-machine path redacted)."""
import struct, sys, json, hashlib, collections
STB={0:'LOCAL',1:'GLOBAL',2:'WEAK'}
STT={0:'NOTYPE',1:'OBJECT',2:'FUNC',3:'SECTION',4:'FILE',6:'TLS',10:'IFUNC'}
def cstr(b, off):
    e = b.index(b'\0', off)
    return b[off:e].decode('latin1')
def parse(path):
    b = open(path,'rb').read()
    ident = b[:16]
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
    needed=[]; soname=None; rp=0
    for tag,val in dyn:
        if tag==0: break
        if tag==1 and strtab: needed.append(cstr(b,strtab['offset']+val))
        if tag==14 and strtab: soname=cstr(b,strtab['offset']+val)
        if tag in (15,29): rp+=1
    return dict(file=path.replace(chr(92),'/').split('/')[-1], size=len(b), sha256=hashlib.sha256(b).hexdigest(), md5=hashlib.md5(b).hexdigest(), ident=ident.hex(), ei_class=b[4], ei_data=b[5], e_type=e_type, e_machine=e_machine, secs=[dict(name=s['name'],typ=s['typ'],size=s['size'],offset=s['offset'],entsize=s['entsize']) for s in secs], dynsym=dynsym, symtab_count=len(symtab_s), needed=needed, soname=soname, rpath_or_runpath_entries=rp)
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
    outp=None; files=[]; a=sys.argv[1:]
    i=0
    while i < len(a):
        if a[i]=='--json': outp=a[i+1]; i+=2; continue
        files.append(a[i]); i+=1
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
        r['jsapi_nonJS_top']=others.most_common(30)
        r['exported_named']=[dict(name=s['name'],type=STT.get(s['type']&0xf,str(s['type'])),bind=STB.get(s['bind'],str(s['bind'])),size=s['size']) for s in exp if s['name']]
        r['imported']=sorted(set(s['name'] for s in und))
        report[r['file']]=r
        nm=p.replace(chr(92),'/').split('/')[-1]
        print('=== %s ===' % nm)
        print('  sha256 %s  md5 %s  size %d' % (r['sha256'], r['md5'], r['size']))
        print('  ELF class=%d data=%d type=%d machine=%d ident=%s' % (r['ei_class'], r['ei_data'], r['e_type'], r['e_machine'], r['ident']))
        print('  SONAME=%s NEEDED_n=%d rpath/runpath_entries=%d' % (r['soname'], len(r['needed']), r['rpath_or_runpath_entries']))
        print('  sections: %d  .symtab syms: %d' % (len(r['secs']), r['symtab_count']))
        print('  dynsym=%d exported=%d exported_FUNC=%d imported=%d' % (r['summary']['dynsym'], r['summary']['exported'], r['summary']['exported_func'], r['summary']['imported']))
        print('  JS classes=%d methods=%d' % (r['summary']['js_classes'], r['summary']['js_methods']))
        for c in sorted(r['jsapi']):
            print('    %s (%d): %s' % (c, len(r['jsapi'][c]), ', '.join(r['jsapi'][c])))
        print('  non-JS mangled class prefixes top: %s' % (others.most_common(20),))
        print('  plain exported (non-_Z) first 40: %s' % ([x['name'] for x in r['exported_named'] if not x['name'].startswith('_Z')][:40],))
        print('  imported n=%d first 60: %s' % (len(r['imported']), r['imported'][:60]))
        print('  NEEDED: %s' % (r['needed'],))
    if outp:
        json.dump(report, open(outp,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
        print('JSON ->', outp)
if __name__=='__main__': main()