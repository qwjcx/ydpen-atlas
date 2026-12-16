import os, re, struct
base = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'fw_dump'))
def strings(data, minlen=5):
    return [m.group().decode('latin1') for m in re.finditer(rb'[ -~]{%d,}'%minlen, data)]
for name in ['misc.img']:
    data=open(os.path.join(base,name),'rb').read()
    ss=strings(data)
    print('===',name,'strings count',len(ss)); print('\n'.join(ss[:40]))
data=open(os.path.join(base,'trust_b.img'),'rb').read()
nz=[i for i,b in enumerate(data) if b]
print('=== trust_b nonzero bytes', len(nz), 'first', nz[0] if nz else None, 'last', nz[-1] if nz else None)
for name in ['boot_a.img','uboot_a.img','recovery.img']:
    data=open(os.path.join(base,name),'rb').read(262144)
    ss=strings(data,6)
    print('===',name,'first 256KB strings count',len(ss)); print(' | '.join(ss[:25])[:1200])
# FIT totalsize from FDT header
for name in ['boot_a.img','boot_b.img','recovery.img','uboot_a.img','uboot_b.img']:
    h=open(os.path.join(base,name),'rb').read(40)
    magic, totalsize, off_dt_struct, off_dt_strings, off_mem_rsvmap, version, last_comp_version = struct.unpack('>7I', h[:28])
    print(name, 'FDT magic', hex(magic), 'totalsize', totalsize)