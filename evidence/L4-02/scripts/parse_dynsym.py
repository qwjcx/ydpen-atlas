#!/usr/bin/env python3
"""Minimal pure-Python ELF64 dynamic-symbol reader (no pyelftools)."""
import sys, os, struct, json, hashlib

def main(path, out_prefix):
    data = open(path,'rb').read()
    assert data[:4] == b'\x7fELF' and data[4] == 2 and data[5] == 1
    e_shoff, = struct.unpack_from('<Q', data, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', data, 0x3a)
    secs = []
    for i in range(e_shnum):
        off = e_shoff + i*e_shentsize
        name, typ, flags, addr, offset, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', data, off)
        secs.append(dict(name_off=name, typ=typ, offset=offset, size=size, link=link, entsize=entsize))
    shstr = secs[e_shstrndx]
    def cstr(blob, o):
        e = blob.find(b'\x00', o)
        return blob[o:e].decode('utf-8','replace')
    for s in secs:
        s['name'] = cstr(data[shstr['offset']:shstr['offset']+shstr['size']], s['name_off'])
    byname = {s['name']: s for s in secs}
    dynsym = byname.get('.dynsym'); dynstr = byname.get('.dynstr')
    strtab = data[dynstr['offset']:dynstr['offset']+dynstr['size']]
    ents = dynsym['entsize'] or 24
    n = dynsym['size']//ents
    rows = []
    for i in range(n):
        off = dynsym['offset'] + i*ents
        st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', data, off)
        name = cstr(strtab, st_name) if st_name else ''
        rows.append(dict(i=i, name=name, bind=st_info>>4, typ=st_info&0xf, other=st_other, shndx=st_shndx, value=st_value, size=st_size))
    # dynamic section
    dyn = byname.get('.dynamic'); needed=[]; soname=''
    dynstr2 = strtab
    if dyn:
        for o in range(dyn['offset'], dyn['offset']+dyn['size'], 16):
            tag, val = struct.unpack_from('<QQ', data, o)
            if tag == 0: break
            if tag == 1: needed.append(cstr(dynstr2, val))
            if tag == 14: soname = cstr(dynstr2, val)
    meta = dict(path_id=os.path.basename(path), sha256=hashlib.sha256(data).hexdigest(), size=len(data),
                soname=soname, needed=needed, dynsym_count=n,
                defined_named=sum(1 for r in rows if r['shndx']!=0 and r['name']),
                undef_named=sum(1 for r in rows if r['shndx']==0 and r['name']))
    with open(out_prefix+'_meta.json','w',encoding='utf-8') as f: json.dump(meta,f,ensure_ascii=False,indent=1)
    with open(out_prefix+'_dynsym.tsv','w',encoding='utf-8') as f:
        f.write('idx\tbind\ttype\tshndx\tvalue\tsize\tname\n')
        for r in rows:
            f.write('%d\t%d\t%d\t%s\t0x%x\t%d\t%s\n'%(r['i'],r['bind'],r['typ'],('UND' if r['shndx']==0 else str(r['shndx'])),r['value'],r['size'],r['name']))
    with open(out_prefix+'_names.txt','w',encoding='utf-8') as f:
        for r in rows:
            if r['name']: f.write(r['name']+'\n')
    print(json.dumps(meta,ensure_ascii=False))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
