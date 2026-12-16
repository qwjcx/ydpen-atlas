import os,struct,sys
ROOT=os.environ.get('ROOTFS','rootfs_x')
WATCH=('libfuzzy_search.so','libyddal_base_dict.so','libopencc.so','libpcre32.so')
TOK=('fuzzy_search','YQueryDictEngine','YOfflineDictParser','YFirstDictParser','opencc','pcre32_')
def cstr_at(f,o):
    f.seek(o); buf=f.read(256); e=buf.find(b'\x00'); return buf[:e if e>=0 else len(buf)].decode('utf-8','replace')
def cstr(b,o):
    e=b.find(b'\x00',o); return b[o:e].decode('utf-8','replace')
def parse(path):
    with open(path,'rb') as f:
        h=f.read(64)
        if h[:4]!=b'\x7fELF' or h[4]!=2 or h[5]!=1: return None
        etype,emach=struct.unpack_from('<HH',h,16)
        shoff=struct.unpack_from('<Q',h,40)[0]; shent,shnum,shstr=struct.unpack_from('<HHH',h,58)
        if shnum==0 or shoff==0: return None
        f.seek(shoff); raw=f.read(shent*shnum)
        secs=[]
        for i in range(shnum):
            nm,typ,fl,addr,off,size,link,info,al,en=struct.unpack_from('<IIQQQQIIQQ',raw,i*shent)
            secs.append(dict(nm=nm,typ=typ,off=off,size=size,link=link,en=en))
        if shstr>=len(secs): return None
        s=secs[shstr]; f.seek(s['off']); shs=f.read(s['size'])
        for x in secs:
            e=shs.find(b'\x00',x['nm']); x['name']=shs[x['nm']:e if e>=0 else len(shs)].decode('utf-8','replace')
        by={x['name']:x for x in secs}
        res={'needed':[],'und':set(),'def':set()}
        d=by.get('.dynamic'); strtab=by.get('.dynstr')
        if d and strtab and d['link']<len(secs):
            f.seek(d['off']); dyn=f.read(d['size']); f.seek(strtab['off']); strs=f.read(strtab['size'])
            for o in range(0,len(dyn)-15,16):
                t,v=struct.unpack_from('<qQ',dyn,o)
                if t==0: break
                if t==1 and v<len(strs): res['needed'].append(cstr(strs,v))
        ds=by.get('.dynsym'); st=by.get('.dynstr')
        if ds and st and ds['link']<len(secs):
            f.seek(ds['off']); sym=f.read(ds['size']); f.seek(st['off']); strs=f.read(st['size'])
            ent=ds['en'] or 24
            for o in range(0,len(sym)-ent+1,ent):
                nm,info,other,shn,val,sz=struct.unpack_from('<IBBHQQ',sym,o)
                if not nm: continue
                n=cstr(strs,nm)
                if shn==0: res['und'].add(n)
                else: res['def'].add(n)
        return res
out={}
nfiles=0; nelf=0
for dp,dn,fn in os.walk(ROOT):
    dn[:]=[d for d in dn if not os.path.islink(os.path.join(dp,d))]
    for name in fn:
        p=os.path.join(dp,name)
        if os.path.islink(p): continue
        nfiles+=1
        try:
            r=parse(p)
        except Exception:
            continue
        if r is None: continue
        nelf+=1
        hits=[x for x in r['needed'] if any(x.startswith(w) for w in WATCH)]
        uses=sorted(s for s in r['und'] if any(t in s for t in TOK))
        if hits or uses:
            rel=os.path.relpath(p,ROOT)
            out[rel]=(hits,uses)
print('walked files',nfiles,'elf',nelf,'marked',len(out))
for rel,(hits,uses) in sorted(out.items()):
    print('FILE',rel)
    if hits: print('  NEEDED',hits)
    if uses: print('  UND',uses[:12])
print('DONE')