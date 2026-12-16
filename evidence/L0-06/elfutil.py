
import sys, struct, hashlib, re, os

def elf_info(data):
    if data[:4] != b'\x7fELF': return None
    cls = data[4]; endian = '<' if data[5]==1 else '>'
    e_type, e_machine = struct.unpack_from(endian+'HH', data, 16)
    info = {'class': 64 if cls==2 else 32, 'type': e_type, 'machine': e_machine, 'endian': 'LE' if data[5]==1 else 'BE'}
    if cls != 2: return info
    e_shoff = struct.unpack_from('<Q', data, 40)[0]
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', data, 58)
    secs = []
    for i in range(e_shnum):
        off = e_shoff + i*e_shentsize
        if off+64 > len(data): break
        name, typ, flags, addr, offset, size, link, info2, align, entsize = struct.unpack_from('<IIQQQQIIQQ', data, off)
        secs.append((name, typ, offset, size, link, entsize))
    shstr = secs[e_shstrndx]
    def sname(n):
        s = data[shstr[2]+n:]; return s.split(b'\0',1)[0].decode('latin1')
    names = {}
    for i,(name,typ,offset,size,link,entsize) in enumerate(secs):
        names[sname(name)] = i
    info['sections'] = [sname(s[0]) for s in secs]
    # dynamic symbols
    syms = []
    if '.dynsym' in names:
        i = names['.dynsym']; _,_,off,size,link,entsize = secs[i]
        strtab = secs[link]
        for j in range(0, size, entsize or 24):
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', data, off+j)
            s = data[strtab[2]+st_name:].split(b'\0',1)[0].decode('latin1')
            if s: syms.append((s, st_info>>4, st_info&0xf, st_shndx, st_value, st_size))
    info['dynsym'] = syms
    # dynamic needed
    needed=[]
    if '.dynamic' in names:
        i=names['.dynamic']; _,_,off,size,link,entsize=secs[i]
        strtab=secs[link]
        for j in range(0,size,16):
            tag,val=struct.unpack_from('<qQ',data,off+j)
            if tag==0: break
            if tag==1:
                needed.append(data[strtab[2]+val:].split(b'\0',1)[0].decode('latin1'))
    info['needed']=needed
    # soname (tag 14)
    if '.dynamic' in names:
        i=names['.dynamic']; _,_,off,size,link,entsize=secs[i]
        strtab=secs[link]
        for j in range(0,size,16):
            tag,val=struct.unpack_from('<qQ',data,off+j)
            if tag==14:
                info['soname']=data[strtab[2]+val:].split(b'\0',1)[0].decode('latin1')
    return info

def strings(data, minlen=4):
    return [m.group().decode('latin1') for m in re.finditer(rb'[\x20-\x7e]{%d,}'%minlen, data)]

EM = {183:'AArch64', 40:'ARM', 3:'x86', 62:'x86-64'}
if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'bin':
        for p in sys.argv[2:]:
            data=open(p,'rb').read()
            info=elf_info(data)
            print('==== FILE', os.path.basename(p), 'size', len(data), 'sha256', hashlib.sha256(data).hexdigest())
            if info:
                print('ELF class=%d machine=%s(%d) type=%d' % (info['class'], EM.get(info['machine'],'?'), info['machine'], info['type']))
                print('needed:', info.get('needed'))
                print('soname:', info.get('soname'))
                syms=info.get('dynsym',[])
                print('dynsym total=%d' % len(syms))
                defined=[s for s in syms if s[3]!=0]
                print('dynsym defined=%d' % len(defined))
            else:
                print('not ELF')
    elif mode == 'str':
        pat = sys.argv[2]
        for p in sys.argv[3:]:
            data=open(p,'rb').read()
            rx=re.compile(pat.encode())
            hits=[]
            for s in strings(data, 3):
                if rx.search(s.encode('latin1')):
                    hits.append(s)
            print('==== FILE', os.path.basename(p), 'hits', len(hits))
            seen=set()
            for s in hits:
                if s in seen: continue
                seen.add(s)
                print(s[:300])
    elif mode == 'syms':
        pat = sys.argv[2]
        for p in sys.argv[3:]:
            data=open(p,'rb').read(); info=elf_info(data)
            rx=re.compile(pat)
            print('==== FILE', os.path.basename(p))
            for s in info.get('dynsym',[]):
                if rx.search(s[0]): print('%s bind=%d type=%d shndx=%d val=0x%x size=%d' % (s[0], s[1], s[2], s[3], s[4], s[5]))
