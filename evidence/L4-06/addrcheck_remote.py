import struct, json
from elftools.elf.elffile import ELFFile
import sys; P=sys.argv[1] if len(sys.argv)>1 else 'rootfs_x/usr/lib/libfalcon.so'
data=open(P,'rb').read(); elf=ELFFile(open(P,'rb'))
ro=None
for s in elf.iter_sections():
    if s.name=='.rodata': ro=(s['sh_addr'],s['sh_offset'],s['sh_size'])
buf=data[ro[1]:ro[1]+ro[2]]
ne=[b'libs/',b'__templibs',b'extract arch libs from %s',b'[PMS]empty filepath.',b'[PMS]file not exist.',b'appid',b'md5',b'cert',b'[PMS]%s md5 = %s, not equal describe md5 %s',b'[PMS]processArchLibs rename archLibs to temps failed',b'[PMS]processArchLibs rename archLibs to libs failed',b'libs/arm64-orange']
out={}
for n in ne: 
    i=buf.find(n); out[n.decode()]=hex(ro[0]+i) if i>=0 else None
print(json.dumps(out))
