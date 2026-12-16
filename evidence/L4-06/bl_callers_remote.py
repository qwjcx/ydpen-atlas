import struct, json
from elftools.elf.elffile import ELFFile
import sys; P=sys.argv[1] if len(sys.argv)>1 else 'rootfs_x/usr/lib/libfalcon.so'
data=open(P,'rb').read(); elf=ELFFile(open(P,'rb'))
t=None
for s in elf.iter_sections():
    if s.name=='.text': t=(s['sh_addr'],s['sh_offset'],s['sh_size'])
va,off,sz=t
want={0x620b00:'verifyAmrContent',0x620300:'processArchLibs',0x65a7e0:'miniUnzip',0x6271b0:'installPackageDirect',0x61f410:'installPackageSync',0x6263b0:'executeInstallPackage',0x61f050:'fn61f050',0x61f240:'fn61f240',0x61f140:'fn61f140',0x61e2f0:'fn61e2f0'}
res={hex(k):[] for k in want}
for i in range(0,sz-3,4):
    w=struct.unpack_from('<I',data,off+i)[0]
    if (w & 0xFC000000)==0x94000000:
        imm=w & 0x03FFFFFF
        if imm & 0x02000000: imm-=0x04000000
        tgt=va+i+imm*4
        if tgt in want:
            res[hex(tgt)].append(hex(va+i))
print(json.dumps({'text':[hex(va),hex(sz)],'callers':res},ensure_ascii=True))
