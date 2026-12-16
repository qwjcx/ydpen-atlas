import struct, re, os
ROOT='/home/ydpen/ydpen/data/rootfs_x'
def strings(path, pats):
    b=open(path,'rb').read()
    out=[]
    for m in re.finditer(rb'[ -~]{4,}', b):
        s=m.group().decode('latin1')
        if any(p in s for p in pats) and '/' not in s.replace('/etc/miniapp/jsapis','').replace('/oem/secondary/etc/miniapp/jsapis/',''):
            if s not in out: out.append(s)
    return out
print('# server rootfs_x read-only loader probe (relative paths only)')
print('## usr/lib/libfalcon.so: JQuick::__load_custom_jsapis related strings')
for s in strings(ROOT+'/usr/lib/libfalcon.so', ['custom_init_jsapis','jsapis','libjsapi_']):
    print('  ' + s)
print('## usr/lib/libfalcon.so: dynsym symbol _ZN6JQuick20__load_custom_jsapisEPKc')
b=open(ROOT+'/usr/lib/libfalcon.so','rb').read()
e_shoff,=struct.unpack_from('<Q',b,0x28); es,en,si=struct.unpack_from('<HHH',b,0x3A)
secs=[]
for i in range(en):
    sh=struct.unpack_from('<IIQQQQIIQQ',b,e_shoff+i*es); secs.append(sh)
shstr=secs[si]
def c(o):
    e=b.find(b'\x00',o); return b[o:e].decode('latin1')
names=[]
for s in secs:
    if s[1]==11:
        st=secs[s[6]]
        for k in range(s[5]//s[9]):
            o=s[4]+k*s[9]; no,=struct.unpack_from('<I',b,o)
            if no: names.append(c(st[4]+no))
print('  present:', '_ZN6JQuick20__load_custom_jsapisEPKc' in names)
print('## usr/bin/miniapp: DT_NEEDED')
b=open(ROOT+'/usr/bin/miniapp','rb').read(); e_shoff,=struct.unpack_from('<Q',b,0x28); es,en,si=struct.unpack_from('<HHH',b,0x3A)
secs=[struct.unpack_from('<IIQQQQIIQQ',b,e_shoff+i*es) for i in range(en)]
for s in secs:
    if s[1]==6:
        st=secs[s[6]]
        for k in range(s[5]//16):
            tag,val=struct.unpack_from('<qQ',b,s[4]+k*16)
            if tag==1: print('  ' + c(st[4]+val))
print('## usr/lib/libjsapi_proxy.so exists:', os.path.exists(ROOT+'/usr/lib/libjsapi_proxy.so'))