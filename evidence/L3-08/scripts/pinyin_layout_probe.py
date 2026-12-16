import struct,re
R=os.environ.get('ROOTFS','rootfs_x')+'/etc/miniapp/resources/ime_res/'
for rel in ['lib/dict_pinyin.dat','lib64/dict_pinyin.dat']:
    b=open(R+rel,'rb').read()
    ok=0; bad=0; first=[]; last=''
    for i in range(413):
        o=0x14+i*8; rec=b[o:o+8]
        s=rec[1:].split(b'\x00')[0]
        if re.fullmatch(rb'[A-Z]+',s or b'X'):
            ok+=1
            if len(first)<8: first.append(s.decode())
            last=s.decode()
        else: bad+=1
    print(rel,'size',len(b),'records_ok',ok,'bad',bad,'first',first,'last',last,'end_off',hex(0x14+413*8),'tailbytes',len(b)-(0x14+413*8))
    tail=b[0x14+413*8:0x14+413*8+48]
    print('  tail',tail.hex(' '), ''.join(chr(c) if 32<=c<127 else '.' for c in tail))