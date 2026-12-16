import os,struct,sys
ROOT='/home/ydpen/ydpen/data/rootfs_x'
def parse(p):
    try:
        with open(p,'rb') as f: b=f.read()
    except Exception: return None
    if len(b)<64 or b[:4]!=b'\x7fELF' or b[4]!=2: return None
    try:
        e_type,e_machine,e_ver,e_entry,e_phoff,e_shoff,e_flags,e_ehsize,e_phentsize,e_phnum=struct.unpack_from('<HHIQQQIHHH',b,16)
    except Exception: return None
    dyn=None; loads=[]
    for i in range(e_phnum):
        off=e_phoff+i*e_phentsize
        p_type,p_flags,p_offset,p_vaddr,p_paddr,p_filesz,p_memsz,p_align=struct.unpack_from('<IIQQQQQQ',b,off)
        if p_type==2: dyn=(p_offset,p_filesz)
        elif p_type==1: loads.append((p_vaddr,p_offset,p_filesz))
    if not dyn: return []
    def v2o(v):
        for va,po,sz in loads:
            if va<=v<va+sz: return v-va+po
        return None
    strtab=None; raw=[]
    for off in range(dyn[0],dyn[0]+dyn[1],16):
        tag,val=struct.unpack_from('<qQ',b,off)
        if tag==0: break
        if tag==5: strtab=v2o(val)
        else: raw.append((tag,val))
    res=[]
    if strtab is None: return res
    for tag,val in raw:
        if tag==1:
            fo=strtab+val
            if fo>=len(b): continue
            end=b.find(b'\x00',fo)
            res.append(b[fo:end].decode('utf-8','replace'))
    return res
hits=[];total=0;elf=0
for dp,dn,fn in os.walk(ROOT):
    for n in fn:
        p=os.path.join(dp,n)
        if os.path.islink(p): continue
        total+=1
        nd=parse(p)
        if nd is None: continue
        elf+=1
        rel=os.path.relpath(p,ROOT)
        if any(('libyddal' in x or 'libydhal' in x) for x in nd):
            hits.append((rel,[x for x in nd if 'libyddal' in x or 'libydhal' in x],len(nd)))
hits.sort()
print('TOTAL_FILES',total,'ELF64',elf,'HITS',len(hits))
for rel,ns,n in hits:
    print(rel+'\t'+str(n)+'\t'+','.join(ns))
