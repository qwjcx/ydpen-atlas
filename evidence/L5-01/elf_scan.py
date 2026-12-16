import struct, sys, os, json, hashlib, re

def u16(b,o): return struct.unpack_from('<H', b, o)[0]
def u32(b,o): return struct.unpack_from('<I', b, o)[0]
def u64(b,o): return struct.unpack_from('<Q', b, o)[0]

def cstr(tab, off):
    e = tab.find(b'\0', off)
    return tab[off:e].decode('utf-8','replace')

def parse_elf(path):
    d = open(path,'rb').read()
    assert d[:4] == b'\x7fELF'
    cls = d[4]; endian = d[5]; etype = u16(d,16); mach = u16(d,18)
    e_shoff = u64(d,40); e_shentsize = u16(d,58); e_shnum = u16(d,60); e_shstrndx = u16(d,62)
    sh = []
    for i in range(e_shnum):
        o = e_shoff + i*e_shentsize
        nm, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', d, o)
        sh.append(dict(name_off=nm, type=typ, flags=flags, addr=addr, off=off, size=size, link=link, info=info, entsize=entsize))
    # shstrtab
    shstr = sh[e_shstrndx]
    base = shstr['off']
    for s in sh:
        s['name'] = cstr(d[base:base+shstr['size']], s['name_off'])
    byname = {s['name']: s for s in sh}
    return d, sh, byname, dict(cls=cls, etype=etype, mach=mach)

def syms(d, sh, byname, name):
    if name not in byname: return []
    s = byname[name]
    strtab = sh[s['link']]
    st = d[strtab['off']:strtab['off']+strtab['size']]
    out = []
    for i in range(s['size']//24):
        o = s['off'] + i*24
        st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', d, o)
        nm = cstr(st, st_name) if st_name else ''
        out.append(dict(name=nm, bind=st_info>>4, typ=st_info&0xf, other=st_other, shndx=st_shndx, value=st_value, size=st_size))
    return out

def dyn(d, sh, byname):
    if '.dynamic' not in byname: return {}
    s = byname['.dynamic']; strtab = sh[s['link']]
    st = d[strtab['off']:strtab['off']+strtab['size']]
    res = {'NEEDED': [], 'SONAME': None, 'RUNPATH': None, 'RPATH': None}
    tagmap = {1:'NEEDED', 14:'SONAME', 29:'RUNPATH', 15:'RPATH'}
    for i in range(s['size']//16):
        o = s['off'] + i*16
        tag, val = struct.unpack_from('<qQ', d, o)
        if tag == 0: break
        if tag in tagmap:
            nm = cstr(st, val)
            if tagmap[tag] == 'NEEDED': res['NEEDED'].append(nm)
            else: res[tagmap[tag]] = nm
    return res

def scan(path):
    d, sh, byname, hdr = parse_elf(path)
    sym = syms(d, sh, byname, '.dynsym')
    dyns = dyn(d, sh, byname)
    defined = [s for s in sym if s['shndx'] != 0]
    undef = [s for s in sym if s['shndx'] == 0]
    return dict(path=path, size=len(d), sha256=hashlib.sha256(d).hexdigest(), md5=hashlib.md5(d).hexdigest(),
        hdr=hdr, sections=[dict(name=s['name'], type=s['type'], addr=s['addr'], off=s['off'], size=s['size'], entsize=s['entsize']) for s in sh],
        dyn=dyns, dynsym_total=len(sym), defined=len(defined), undef=len(undef),
        defined_syms=defined, undef_syms=undef)

if __name__ == '__main__':
    for p in sys.argv[1:]:
        r = scan(p)
        print(os.path.basename(p), r['size'], r['sha256'][:16], r['hdr'], 'dynsym', r['dynsym_total'], 'def', r['defined'], 'undef', r['undef'])
        print('  NEEDED', len(r['dyn']['NEEDED']), r['dyn']['NEEDED'][:40])
        print('  SONAME', r['dyn']['SONAME'], 'RUNPATH', r['dyn']['RUNPATH'], r['dyn']['RPATH'])
        from collections import Counter
        print('  types', Counter(s['typ'] for s in r['defined_syms']))
        print('  exports sample', [s['name'] for s in r['defined_syms'][:10]])
        print('  has .symtab', any(s['name']=='.symtab' for s in r['sections']))