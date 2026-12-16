import os,struct,sys
ROOT=os.environ.get('ROOTFS','rootfs_x')
LIBDIR=os.path.join(ROOT,'oem/YoudaoDictPen/output/libs')
def cstr(b,o):
    e=b.find(b'\x00',o); return b[o:e].decode('utf-8','replace')
def parse(p):
    b=open(p,'rb').read()
    if b[:4]!=b'\x7fELF' or b[4]!=2: return None
    shoff=struct.unpack_from('<Q',b,40)[0]; shent,shnum,shstr=struct.unpack_from('<HHH',b,58)
    secs=[]
    for i in range(shnum):
        o=shoff+i*shent; nm,typ,fl,addr,off,size,link,info,al,en=struct.unpack_from('<IIQQQQIIQQ',b,o)
        secs.append(dict(nm=nm,typ=typ,off=off,size=size,addr=addr,link=link,en=en))
    sh=secs[shstr]
    for x in secs: x['name']=cstr(b,sh['off']+x['nm'])
    by={x['name']:x for x in secs}
    res={'needed':[],'syms':set(),'defs':set()}
    d=by.get('.dynamic')
    if d:
        st=by['.dynstr'] if '.dynstr' in by else secs[d['link']]
        for o in range(d['off'],d['off']+d['size'],16):
            t,v=struct.unpack_from('<qQ',b,o)
            if t==0: break
            if t==1: res['needed'].append(cstr(b,st['off']+v))
    ds=by.get('.dynsym'); st=by['.dynstr']
    if ds:
        for j in range(ds['size']//ds['en']):
            o=ds['off']+j*ds['en']; nm,info,other,shn,val,sz=struct.unpack_from('<IBBHQQ',b,o)
            if not nm: continue
            n=cstr(b,st['off']+nm)
            if shn==0: res['syms'].add(n)
            else: res['defs'].add(n)
    return res
WATCH=['libfuzzy_search.so','libyddal_base_dict.so','libopencc.so','libpcre32.so.0','libpcre32.so']
TOK=('fuzzy_search','YQueryDictEngine','YOfflineDictParser','YFirstDictParser','opencc','pcre32_')
files=sorted(f for f in os.listdir(LIBDIR) if f.endswith('.so') or '.so.' in f)
for f in files:
    p=os.path.join(LIBDIR,f)
    if os.path.islink(p) or not os.path.isfile(p): continue
    r=parse(p)
    if not r: continue
    hits=[x for x in r['needed'] if any(x.startswith(w) for w in WATCH)]
    uses=sorted(s for s in r['syms'] if any(t in s for t in TOK))
    if hits or uses:
        print('FILE',f)
        if hits: print('  NEEDED',hits)
        if uses: print('  UND',uses[:14])
print('--- usr/lib & usr/bin scan (DT_NEEDED only) ---')
for d in ['usr/lib','usr/bin','usr/sbin','usr/libexec']:
    dd=os.path.join(ROOT,d)
    if not os.path.isdir(dd): continue
    for f in sorted(os.listdir(dd)):
        p=os.path.join(dd,f)
        if not os.path.isfile(p) or os.path.islink(p): continue
        try:
            with open(p,'rb') as fh: head=fh.read(4)
        except Exception: continue
        if head!=b'\x7fELF': continue
        r=parse(p)
        if not r: continue
        hits=[x for x in r['needed'] if any(x.startswith(w) for w in WATCH)]
        if hits: print('FILE',d+'/'+f,'NEEDED',hits)
print('DONE')