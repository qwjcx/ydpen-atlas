#!/usr/bin/env python3
"""Inspect the three ubus shim libraries (recorded evidence; binaries not in repo).
Pull libydubus_sender.so, libydubus_center.so, libubus.so from rootfs_x/usr/lib into _work first."""
import os,struct,hashlib
D=os.path.dirname(os.path.abspath(__file__))
W=os.path.join(D,'_work')
def inspect(p):
    b=open(p,'rb').read()
    e_type,e_machine,e_ver,e_entry,e_phoff,e_shoff,e_flags,e_ehsize,e_phentsize,e_phnum,e_shentsize,e_shnum,e_shstrndx=struct.unpack_from('<HHIQQQIHHHHHH',b,16)
    shs=[]
    for i in range(e_shnum):
        shs.append(struct.unpack_from('<IIQQQQIIQQ',b,e_shoff+i*e_shentsize))
    shstr=shs[e_shstrndx]; base=shstr[4]
    def nm(x):
        e=b.find(b'\x00',base+x); return b[base+x:e].decode()
    dyn=next(s for s in shs if nm(s[0])=='.dynamic')
    dynsym=next(s for s in shs if s[1]==11)
    dynstr=shs[dynsym[6]]
    def cs(off):
        e=b.find(b'\x00',dynstr[4]+off); return b[dynstr[4]+off:e].decode('utf-8','replace')
    needed=[];soname=None
    for off in range(dyn[4],dyn[4]+dyn[5],16):
        tag,val=struct.unpack_from('<qQ',b,off)
        if tag==0: break
        if tag==1: needed.append(cs(val))
        elif tag==14: soname=cs(val)
    defs=[];unds=[]
    for i in range(dynsym[5]//24):
        st_name,st_info,st_other,st_shndx,st_value,st_size=struct.unpack_from('<IBBHQQ',b,dynsym[4]+i*24)
        if not st_name: continue
        nme=cs(st_name)
        (defs if st_shndx!=0 else unds).append((nme,st_info&0xf))
    return b,soname,needed,defs,unds
for n in ('libydubus_sender.so','libydubus_center.so','libubus.so'):
    b,son,need,defs,unds=inspect(os.path.join(W,n))
    print('==',n,len(b),hashlib.sha256(b).hexdigest(),'SONAME',son)
    print('   NEEDED:',','.join(need))
    yd=sorted(d[0] for d in defs if 'ydubus' in d[0] or d[0].startswith('ubus_'))
    im=sorted(d[0] for d in unds if d[0].startswith('ubus_') or 'ydubus' in d[0])
    print('   defined(ydubus/ubus):',len(yd),','.join(yd[:40]))
    print('   undefined(ubus):',len(im),','.join(im[:20]))
    print('   dynsym defined:',len(defs),'undefined:',len(unds))
