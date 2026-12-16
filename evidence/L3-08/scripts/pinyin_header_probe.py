import struct
R=os.environ.get('ROOTFS','rootfs_x')+'/etc/miniapp/resources/ime_res/'
for rel in ['lib/dict_pinyin.dat','lib64/dict_pinyin.dat']:
    b=open(R+rel,'rb').read(256)
    print('====',rel)
    for i in range(0,128,16):
        print('%04x'%i, b[i:i+16].hex(' '), ''.join(chr(c) if 32<=c<127 else '.' for c in b[i:i+16]))
    if rel.startswith('lib64'):
        print(' u64 first', struct.unpack_from('<Q',b,0)[0], 'u64 second', struct.unpack_from('<Q',b,8)[0])
    else:
        print(' u32 first', struct.unpack_from('<I',b,0)[0], 'u32 second', struct.unpack_from('<I',b,4)[0])