import struct, re, sys
from capstone import *
path=sys.argv[1] if len(sys.argv)>1 else 'libjsapi_export.so'
data=open(path,'rb').read()
e_phoff=struct.unpack_from('<Q',data,0x20)[0]
e_phentsize=struct.unpack_from('<H',data,0x36)[0]
e_phnum=struct.unpack_from('<H',data,0x38)[0]
segs=[]
for i in range(e_phnum):
    p=struct.unpack_from('<IIQQQQQQ',data,e_phoff+i*e_phentsize)
    if p[0]==1: segs.append((p[3],p[2],p[5]))
def v2o(v):
    for va,of,sz in segs:
        if va<=v<va+sz: return of+(v-va)
    return None
def getstr(v):
    o=v2o(v)
    if o is None: return None
    b=data[o:o+100].split(b'\x00')[0]
    if len(b)>=2 and all(32<=c<127 for c in b): return b.decode()
    return None
md=Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
regs={}; out=[]
for ins in md.disasm(data[v2o(0x441ec):v2o(0x44a68)], 0x441ec):
    m=ins.mnemonic; op=ins.op_str
    mm=re.match(r'(x\d+), #0x([0-9a-f]+)$', op)
    if m=='adrp' and mm:
        regs[mm.group(1)]=int(mm.group(2),16)
    elif m=='add':
        m3=re.match(r'(x\d+), (x\d+), #0x([0-9a-f]+)$', op)
        if m3 and m3.group(2) in regs:
            v=regs[m3.group(2)]+int(m3.group(3),16); s=getstr(v)
            if s and '/data1/' in s: continue
            out.append('%x: add %s -> %s (0x%x)'%(ins.address, op, s, v))
    elif m=='ldr':
        m2=re.match(r'(x\d+), \[(x\d+), #0x([0-9a-f]+)\]$', op)
        if m2 and m2.group(2) in regs:
            v=regs[m2.group(2)]+int(m2.group(3),16); s=getstr(v)
            if s and '/data1/' in s: continue
            if s: out.append('%x: ldr %s -> %s (0x%x)'%(ins.address, op, s, v))
print('\n'.join(out))
print('--- count %d ---'%len(out))