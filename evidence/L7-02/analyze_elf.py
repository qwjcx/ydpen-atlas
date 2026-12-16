#!/usr/bin/env python3
# Pure-stdlib ELF64 helper for L7-02 evidence. No third-party deps.
# Usage:
#   analyze_elf.py elf   <file.so>
#   analyze_elf.py str   <file.so> <regex> [max_hits]
import sys, struct, re, hashlib

def redact(t):
    t = t.replace('/data1/' + 'hardware/', '<BUILD_PATH>/')
    t = re.sub(r'(ydsecret://[^ \t]*/sign/)(..)[ -~]+', r'\1\2****', t)
    return t

def load(path):
    with open(path, 'rb') as f:
        return f.read()

def ehdr(b):
    if b[:4] != b'\x7fELF': raise SystemExit('not ELF')
    ei_class, ei_data = b[4], b[5]
    end = '<' if ei_data == 1 else '>'
    if ei_class != 2: raise SystemExit('only ELF64 supported')
    (e_type, e_machine, e_version, e_entry, e_phoff, e_shoff, e_flags,
     e_ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx) = struct.unpack_from(end + 'HHIQQQIHHHHHH', b, 16)
    return dict(end=end, e_type=e_type, e_machine=e_machine, e_entry=e_entry, e_phoff=e_phoff,
                e_shoff=e_shoff, e_shentsize=e_shentsize, e_shnum=e_shnum, e_shstrndx=e_shstrndx)

def sections(b, h):
    end = h['end']; out = []
    for i in range(h['e_shnum']):
        off = h['e_shoff'] + i * h['e_shentsize']
        (sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size, sh_link, sh_info,
         sh_addralign, sh_entsize) = struct.unpack_from(end + 'IIQQQQIIQQ', b, off)
        out.append(dict(idx=i, name_off=sh_name, type=sh_type, flags=sh_flags, addr=sh_addr,
                        offset=sh_offset, size=sh_size, link=sh_link, info=sh_info, entsize=sh_entsize))
    shstr = out[h['e_shstrndx']]
    for s in out:
        no = shstr['offset'] + s['name_off']
        s['name'] = b[no:b.index(b'\x00', no)].decode('latin1')
    return out

def cstr(b, off):
    e = b.index(b'\x00', off)
    return b[off:e].decode('latin1')

def symbols(b, h, secs):
    syms = []
    for s in secs:
        if s['type'] not in (2, 11): continue  # SYMTAB / DYNSYM
        strtab = secs[s['link']]
        n = s['size'] // 24
        for i in range(n):
            off = s['offset'] + i * 24
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from(h['end'] + 'IBBHQQ', b, off)
            name = cstr(b, strtab['offset'] + st_name) if st_name else ''
            if not name: continue
            syms.append(dict(tab=('dynsym' if s['type'] == 11 else 'symtab'), name=name,
                             bind=st_info >> 4, typ=st_info & 0xf, shndx=st_shndx, value=st_value, size=st_size))
    return syms

def cstr_run(b, start, end):
    # printable ASCII run including start
    i = start
    while i > 0 and 32 <= b[i-1] < 127: i -= 1
    j = end
    while j < len(b) and 32 <= b[j] < 127: j += 1
    return i, j

def va_of(secs, off):
    for s in secs:
        if s['addr'] and s['offset'] <= off < s['offset'] + s['size']:
            return s['addr'] + (off - s['offset']), s['name']
    return None, None

def cmd_elf(path):
    b = load(path)
    print('file_sha256', hashlib.sha256(b).hexdigest())
    print('file_size', len(b))
    h = ehdr(b); secs = sections(b, h)
    print('elf_class ELF64 endian', 'little' if h['end'] == '<' else 'big', 'e_type', h['e_type'], 'e_machine', h['e_machine'])
    print('--- sections ---')
    for s in secs:
        if s['size'] == 0: continue
        print('%2d %-28s type=%2d addr=0x%x off=0x%x size=%d entsize=%d' % (s['idx'], s['name'], s['type'], s['addr'], s['offset'], s['size'], s['entsize']))
    syms = symbols(b, h, secs)
    print('--- symbol_counts ---')
    print('symtab', sum(1 for x in syms if x['tab'] == 'symtab'), 'dynsym', sum(1 for x in syms if x['tab'] == 'dynsym'))
    keys = ['signParams', 'md5Hex', 'mysticTime', 'getSNInfo', 'getTimestampWithMilliseconds', 'YHttpCommonParams', 'v110', 'StrUtils', 'TimeUtils', 'YSystemInfoModule']
    print('--- symbol_hits ---')
    for x in syms:
        if any(k in x['name'] for k in keys):
            print('%s bind=%d type=%d shndx=%d value=0x%x size=%d name=%s' % (x['tab'], x['bind'], x['typ'], x['shndx'], x['value'], x['size'], x['name']))
    print('--- string_hits ---')
    pats = [b'deviceSn', b'keyid', b'mysticTime', b'key=', b'dictpen_keyid', b'pointParam', b'sign', b'https://dictpen-server', b'teacherp', b'Authorization']
    seen = set()
    for m in re.finditer(rb'[ -~]{4,}', b):
        s = m.group()
        for p in pats:
            if p in s:
                a, c = cstr_run(b, m.start(), m.end())
                key = (a, c)
                if key in seen: break
                seen.add(key)
                va, sec = va_of(secs, a)
                txt = b[a:c].decode('latin1')
                if any(k in txt for k in ('md5', 'compute', 'secret', 'Secret', 'Xm')) and len(txt) > 90:
                    txt = txt[:90] + '...[truncated]'
                print('off=0x%x va=%s sec=%s len=%d %r' % (a, ('0x%x' % va) if va else '-', sec or '-', c - a, redact(txt)))
                break

def cmd_str(path, regex, max_hits=200):
    b = load(path)
    h = ehdr(b); secs = sections(b, h)
    print('file_sha256', hashlib.sha256(b).hexdigest(), 'size', len(b))
    rx = re.compile(regex.encode())
    hits = 0
    for m in re.finditer(rb'[ -~]{4,}', b):
        s = m.group()
        if rx.search(s):
            a, c = cstr_run(b, m.start(), m.end())
            va, sec = va_of(secs, a)
            print('off=0x%x va=%s sec=%s %r' % (a, ('0x%x' % va) if va else '-', sec or '-', redact(b[a:c].decode('latin1'))))
            hits += 1
            if hits >= max_hits:
                print('...[hit cap %d reached]' % max_hits); break
    print('hits', hits)

def cmd_range(path, start_hex, end_hex):
    b = load(path)
    h = ehdr(b); secs = sections(b, h)
    start, end = int(start_hex, 16), int(end_hex, 16)
    print('file_sha256', hashlib.sha256(b).hexdigest(), 'range', hex(start), hex(end))
    i = start
    while i < end:
        j = b.find(b'\x00', i, end)
        if j < 0: j = end
        if j - i >= 2 and all(32 <= c < 127 for c in b[i:j]):
            va, sec = va_of(secs, i)
            print('off=0x%x va=%s sec=%s len=%d %r' % (i, ('0x%x' % va) if va else '-', sec or '-', j - i, redact(b[i:j].decode('latin1'))))
        i = j + 1

if __name__ == '__main__':
    if len(sys.argv) < 3: raise SystemExit(__doc__ or 'usage: elf|str')
    mode = sys.argv[1]
    if mode == 'elf': cmd_elf(sys.argv[2])
    elif mode == 'str': cmd_str(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 200)
    elif mode == 'range': cmd_range(sys.argv[2], sys.argv[3], sys.argv[4])
    else: raise SystemExit('unknown mode')