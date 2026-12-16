import os, struct
base = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'fw_dump'))
for name in ['trust_a.img','trust_b.img','misc.img','userdata.img']:
    p=os.path.join(base,name); sz=os.path.getsize(p)
    with open(p,'rb') as f: head=f.read(65536)
    nz=[i for i,b in enumerate(head) if b]
    print(name, 'size', sz, 'first_nonzero_off', nz[0] if nz else None, 'last_nonzero_in_64k', nz[-1] if nz else None, 'nonzero_count_64k', len(nz))
    if name=='userdata.img':
        sb=head[1024:1024+256]
        print('  ext4 magic@1080:', hex(struct.unpack_from('<H', head, 1024+56)[0]), 'inodes', struct.unpack_from('<I', head, 1024+0)[0], 'blocks_lo', struct.unpack_from('<I', head, 1024+4)[0], 'log_block_size', struct.unpack_from('<I', head, 1024+24)[0])
    if name in ('trust_a.img','trust_b.img'):
        print('  ascii@0:', head[:16].hex())