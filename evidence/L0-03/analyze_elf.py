import sys, struct, re
def elf(path):
    d=open(path,'rb').read()
    assert d[:4]==b'\x7fELF' and d[4]==2
    e_shoff=struct.unpack_from('<Q',d,0x28)[0]; e_shentsize=struct.unpack_from('<H',d,0x3a)[0]; e_shnum=struct.unpack_from('<H',d,0x3c)[0]; e_shstrndx=struct.unpack_from('<H',d,0x3e)[0]
    shs=[]
    for i in range(e_shnum):
        o=e_shoff+i*e_shentsize
        nm,typ,flags,addr,off,size,link,info,align,entsz=struct.unpack_from('<IIQQQQIIQQ',d,o)
        shs.append(dict(nm=nm,typ=typ,flags=flags,addr=addr,off=off,size=size,link=link,info=info,entsz=entsz))
    shstr=shs[e_shstrndx]
    for s in shs: s['name']=d[shstr['off']+s['nm']:d.find(b'\x00',shstr['off']+s['nm'])].decode('latin1')
    return d, shs
def dynsyms(path):
    d,shs=elf(path); out=[]
    for s in shs:
        if s['typ']==11:
            st=shs[s['link']]; strs=d[st['off']:st['off']+st['size']]
            for i in range(s['size']//24):
                o=s['off']+i*24
                nm,info,other,shndx,val,sz=struct.unpack_from('<IBBHQQ',d,o)
                if nm==0: continue
                name=strs[nm:strs.find(b'\x00',nm)].decode('latin1')
                out.append((name,info,shndx,val,sz))
    return out
def strings(path, minlen=4):
    d=open(path,'rb').read()
    return [m.group().decode('latin1') for m in re.finditer(rb'[\x20-\x7e]{%d,}'%minlen, d)]
def modinfo(path):
    d,shs=elf(path); out=[]
    for s in shs:
        if s['name']=='.modinfo': out += [x.decode('latin1') for x in d[s['off']:s['off']+s['size']].split(b'\x00') if x]
    return out
if __name__=='__main__':
    mode=sys.argv[1]; path=sys.argv[2]
    if mode=='dynsyms':
        syms=dynsyms(path); print('dynsym count', len(syms))
        for n,i,sh,v,sz in syms: print(n)
    elif mode=='filter':
        pat=re.compile(sys.argv[3]); syms=dynsyms(path); print('dynsym count', len(syms))
        for n,i,sh,v,sz in syms:
            if pat.search(n): print(n, 'size', sz)
    elif mode=='strings':
        pat=re.compile(sys.argv[3]) if len(sys.argv)>3 else None
        ss=strings(path, int(sys.argv[4]) if len(sys.argv)>4 else 4)
        for x in ss:
            if pat is None or pat.search(x): print(x)
    elif mode=='modinfo':
        for x in modinfo(path): print(x)