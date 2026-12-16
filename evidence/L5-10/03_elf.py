#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""03_elf.py <so_dir> <out_json> — 纯标准库 ELF64 解析：ELF 头/段/DT_NEEDED/dynsym 全表导出符号/JS*Proxy 类方法。
脱敏：RPATH/RUNPATH 一律替换为 <redacted-build-path>，不落盘构建路径。"""
import struct, sys, os, json, hashlib, collections

STB={0:'LOCAL',1:'GLOBAL',2:'WEAK'}
STT={0:'NOTYPE',1:'OBJECT',2:'FUNC',3:'SECTION',4:'FILE',6:'TLS',10:'IFUNC'}

def cstr(b, off):
    e = b.index(b'\0', off)
    return b[off:e].decode('latin1')

def parse(path):
    b = open(path,'rb').read()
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
    dynsym=[]
    for s in secs:
        if s['typ']==11: dynsym=symtab(s)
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
        if tag==15 and strtab: rpath.append('<redacted-build-path>')
        if tag==29 and strtab: runpath.append('<redacted-build-path>')
    return dict(name=os.path.basename(path), size=len(b), sha256=hashlib.sha256(b).hexdigest(),
                e_type=e_type, e_machine=e_machine, sec_count=len(secs), dynsym=dynsym,
                needed=needed, soname=soname, rpath=rpath, runpath=runpath)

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
    so_dir, outp = sys.argv[1], sys.argv[2]
    report={}
    for f in sorted(os.listdir(so_dir)):
        if not f.endswith('.so'): continue
        p=os.path.join(so_dir,f)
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
        exp=[s for s in ds if s['shndx']!=0 and s['name']]
        und=[s for s in ds if s['shndx']==0 and s['name']]
        funcs=[s for s in exp if (s['type']&0xf)==2]
        r['summary']=dict(dynsym=len(ds), exported=len(exp), exported_func=len(funcs), imported=len(und),
                          js_classes=len(classes), js_methods=sum(len(v) for v in classes.values()))
        r['jsapi']={c:sorted(m) for c,m in sorted(classes.items())}
        r['nonJS_class_prefix_top']=[list(x) for x in others.most_common(30)]
        r['exported_named']=[dict(name=s['name'],type=STT.get(s['type']&0xf,str(s['type'])),bind=STB.get(s['bind'],str(s['bind'])),size=s['size']) for s in exp]
        r['imported']=sorted(set(s['name'] for s in und))
        del r['dynsym']
        report[f]=r
        print('=== %s ===' % f)
        print('  sha256 %s  size %d' % (r['sha256'], r['size']))
        print('  ELF type=%d machine=%d sections=%d' % (r['e_type'], r['e_machine'], r['sec_count']))
        print('  SONAME=%s' % r['soname'])
        print('  NEEDED(%d)=%s' % (len(r['needed']), r['needed']))
        print('  RPATH=%s RUNPATH=%s' % (r['rpath'], r['runpath']))
        print('  dynsym=%d exported=%d exported_FUNC=%d imported=%d' % (r['summary']['dynsym'], r['summary']['exported'], r['summary']['exported_func'], r['summary']['imported']))
        print('  JS classes=%d methods=%d' % (r['summary']['js_classes'], r['summary']['js_methods']))
        for c in sorted(r['jsapi']):
            print('    %s (%d): %s' % (c, len(r['jsapi'][c]), ', '.join(r['jsapi'][c])))
        print('  imported: %s' % (r['imported'][:60],))
    json.dump(report, open(outp,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
    print('JSON ->', os.path.basename(outp))

if __name__=='__main__':
    main()
