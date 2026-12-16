#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static analyzer for L3-08 text/retrieval libraries (pure stdlib).
Usage: python analyze_elf.py <elfdir> <outdir>
Writes per-lib: <name>.meta.json, <name>.dynsym.tsv, <name>.callgraph.tsv, <name>.callgraph_key.txt
and a summary.json with cross-lib counts."""
import sys, os, json, struct, hashlib, re, collections

def cstr(b, o):
    e = b.find(b'\x00', o)
    return b[o:e].decode('utf-8', 'replace')

class ELF:
    def __init__(self, path):
        self.path = path
        self.b = open(path, 'rb').read()
        b = self.b
        assert b[:4] == b'\x7fELF' and b[4] == 2 and b[5] == 1
        self.size = len(b)
        self.sha256 = hashlib.sha256(b).hexdigest()
        self.e_type, self.e_machine = struct.unpack_from('<HH', b, 16)
        self.e_entry = struct.unpack_from('<Q', b, 24)[0]
        self.phoff, self.shoff = struct.unpack_from('<QQ', b, 32)
        self.flags = struct.unpack_from('<I', b, 48)[0]
        self.phent, self.phnum, self.shent, self.shnum, self.shstrndx = struct.unpack_from('<HHHHH', b, 54)
        self.secs = []
        for i in range(self.shnum):
            o = self.shoff + i * self.shent
            nm, typ, fl, addr, off, size, link, info, al, en = struct.unpack_from('<IIQQQQIIQQ', b, o)
            self.secs.append(dict(nameoff=nm, type=typ, flags=fl, addr=addr, off=off, size=size, link=link, info=info, align=al, entsize=en))
        sh = self.secs[self.shstrndx]
        for s in self.secs:
            s['name'] = cstr(b, sh['off'] + s['nameoff'])
        self.by = {s['name']: s for s in self.secs}
        self.phdrs = []
        for i in range(self.phnum):
            o = self.phoff + i * self.phent
            p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack_from('<IIQQQQQQ', b, o)
            self.phdrs.append(dict(type=p_type, flags=p_flags, offset=p_offset, vaddr=p_vaddr, filesz=p_filesz, memsz=p_memsz))

    def dynamic(self):
        res = dict(needed=[], soname=None, rpath=None, runpath=None, flags=0, flags_1=0, bind_now=False, relr=None)
        d = self.by.get('.dynamic')
        if not d:
            return res
        st = self.by['.dynstr']
        b = self.b
        for o in range(d['off'], d['off'] + d['size'], 16):
            t, v = struct.unpack_from('<qQ', b, o)
            if t == 0:
                break
            if t == 1: res['needed'].append(cstr(b, st['off'] + v))
            elif t == 14: res['soname'] = cstr(b, st['off'] + v)
            elif t == 15: res['rpath'] = cstr(b, st['off'] + v)
            elif t == 29: res['runpath'] = cstr(b, st['off'] + v)
            elif t == 30: res['flags'] = v
            elif t == 0x6ffffffb: res['flags_1'] = v
            elif t == 24: res['bind_now'] = True
        return res

    def symbols(self):
        ds = self.by.get('.dynsym')
        st = self.by['.dynstr']
        b = self.b
        out = []
        if not ds:
            return out
        for j in range(ds['size'] // ds['entsize']):
            o = ds['off'] + j * ds['entsize']
            nm, info, other, shn, val, sz = struct.unpack_from('<IBBHQQ', b, o)
            out.append(dict(idx=j, name=cstr(b, st['off'] + nm) if nm else '', bind=info >> 4, type=info & 0xf, vis=other & 3, shndx=shn, value=val, size=sz))
        return out

def build_plt_map(e, syms):
    byidx = {s['idx']: s['name'] for s in syms}
    m = {}
    plt = e.by.get('.plt'); rp = e.by.get('.rela.plt')
    if plt and rp and plt['size'] > 32:
        slots = []
        for o in range(rp['off'], rp['off'] + rp['size'], 24):
            r_off, r_info, r_add = struct.unpack_from('<QQq', e.b, o)
            slots.append(byidx.get(r_info >> 32, ''))
        pbase = plt['addr'] + 32
        n = (plt['size'] - 32) // 16
        for i in range(min(n, len(slots))):
            if slots[i]:
                m[pbase + i * 16] = slots[i]
    return m

def callgraph(e, syms):
    b = e.b
    funcs = [s for s in syms if s['type'] == 2 and s['shndx'] != 0 and s['size'] > 0 and s['value']]
    # address -> canonical name (prefer unique non-ctor alias)
    byval = {}
    for s in sorted(funcs, key=lambda s: (s['name'].startswith('_ZTh'), s['name'])):
        byval.setdefault(s['value'], s['name'])
    for a, n in build_plt_map(e, syms).items():
        byval.setdefault(a, 'PLT:' + n)
    # unique function ranges by address (dedupe aliases)
    seen = set(); rows = []
    for s in funcs:
        key = (s['value'], s['size'])
        if key in seen: continue
        seen.add(key)
        va, sz = s['value'], s['size']
        src = byval.get(va, s['name'])
        for pc in range(va, va + sz - 3, 4):
            w = struct.unpack_from('<I', b, pc)[0]
            op = w & 0xFC000000
            if op not in (0x94000000, 0x14000000):  # BL / B
                continue
            imm = w & 0x03FFFFFF
            if imm & (1 << 25): imm -= (1 << 26)
            t = pc + imm * 4
            tn = byval.get(t)
            if not tn or tn == src:
                continue
            rows.append((src, va, 'BL' if op == 0x94000000 else 'B', tn, t))
    # dedupe per src,target,kind
    ded = {};
    for r in rows: ded.setdefault((r[0], r[3], r[2]), r)
    return sorted(ded.values(), key=lambda r: (r[1], r[4]))

REDACT = [
    (re.compile('/data' + '1/hard' + 'ware[^\\s"\\x00]*'), '<build-path-redacted>'),
    (re.compile(r'/data1/[^\s"\x00]*\.(?:cpp|h|hpp|c|cc)'), '<build-path-redacted>'),
    (re.compile(r'192\.168\.\d{1,3}\.\d{1,3}'), '<pen-ip>'),
    (re.compile(r'MEB0[0-9A-Za-z]{8,}'), 'MEB0...'),
]
def redact(s):
    for rx, rep in REDACT:
        s = rx.sub(rep, s)
    return s

KEY_PAT = re.compile(r'fuzzy_search|FuzzySearch|rapidfuzz|cereal', re.I)

def main():
    elfdir, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    summary = {}
    for fn in sorted(os.listdir(elfdir)):
        if not (fn.endswith('.so') or '.so.' in fn):
            continue
        p = os.path.join(elfdir, fn)
        e = ELF(p)
        dyn = e.dynamic()
        syms = e.symbols()
        named = [s for s in syms if s['name']]
        defined = [s for s in named if s['shndx'] != 0]
        undef = [s for s in named if s['shndx'] == 0]
        # version needs
        vneeds = []
        vn = e.by.get('.gnu.version_r')
        if vn:
            st = e.secs[vn['link']]
            o = vn['off']
            while o < vn['off'] + vn['size']:
                ver, cnt, file_, aux, nxt = struct.unpack_from('<HHIII', e.b, o)
                lib = cstr(e.b, st['off'] + file_)
                vers = []
                ao = o + aux
                for _ in range(cnt):
                    h, fl, idx = struct.unpack_from('<IHH', e.b, ao)
                    nmo = struct.unpack_from('<I', e.b, ao + 8)[0]
                    vers.append(cstr(e.b, st['off'] + nmo))
                    ao += 16
                vneeds.append(dict(lib=lib, versions=vers))
                if not nxt: break
                o += nxt
        buildid = None
        bn = e.by.get('.note.gnu.build-id')
        if bn:
            # ELF note: namesz, descsz, type, name padded, desc
            nsz, dsz, ntype = struct.unpack_from('<III', e.b, bn['off'])
            doff = bn['off'] + 12 + ((nsz + 3) & ~3)
            buildid = e.b[doff:doff + dsz].hex()
        meta = dict(
            file=fn, sha256=e.sha256, bytes=e.size, e_type=e.e_type, e_machine=e.e_machine, e_entry=e.e_entry,
            e_flags=e.flags, phnum=e.phnum, shnum=e.shnum, build_id=buildid,
            soname=dyn['soname'], needed=dyn['needed'],
            rpath_redacted=redact(dyn['rpath']) if dyn['rpath'] else None,
            runpath_redacted=redact(dyn['runpath']) if dyn['runpath'] else None,
            flags=hex(dyn['flags']), flags_1=hex(dyn['flags_1']), bind_now=dyn['bind_now'],
            version_needs=vneeds,
            sections=[dict(name=s['name'], type=s['type'], flags=hex(s['flags']), addr=hex(s['addr']), offset=hex(s['off']), size=s['size'], entsize=s['entsize']) for s in e.secs if s['size']],
            dynsym=dict(total=len(syms), named=len(named), defined=len(defined), undefined=len(undef),
                       defined_func=sum(1 for s in defined if s['type'] == 2), defined_object=sum(1 for s in defined if s['type'] == 1),
                       defined_func_unique_addr=len(set(s['value'] for s in defined if s['type'] == 2))),
            comment=[cstr(e.b, cs['off']) for cs in e.secs if cs['name'] == '.comment' for cs in [cs]],
        )
        # fix comment (decoded)
        cm = e.by.get('.comment')
        meta['comment'] = cstr(e.b, cm['off']) if cm else None
        json.dump(meta, open(os.path.join(outdir, fn + '.meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        with open(os.path.join(outdir, fn + '.dynsym.tsv'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('idx\tbind\ttype\tvis\tshndx\tvalue\tsize\tname\n')
            for s in syms:
                if not s['name']: continue
                f.write('%d\t%d\t%d\t%d\t%s\t0x%x\t%d\t%s\n' % (s['idx'], s['bind'], s['type'], s['vis'], ('UND' if s['shndx'] == 0 else str(s['shndx'])), s['value'], s['size'], redact(s['name'])))
        cg = callgraph(e, syms)
        with open(os.path.join(outdir, fn + '.callgraph.tsv'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('source\tsource_addr\tkind\ttarget\ttarget_addr\n')
            for src, va, kind, tn, t in cg:
                f.write('%s\t0x%x\t%s\t%s\t0x%x\n' % (src, va, kind, tn, t))
        summary[fn] = dict(sha256=e.sha256, bytes=e.size, soname=dyn['soname'], needed=len(dyn['needed']), dynsym_total=len(syms), dynsym_named=len(named), defined=len(defined), defined_func=meta['dynsym']['defined_func'], callgraph_edges=len(cg))
        print(fn, e.size, 'needed', len(dyn['needed']), 'named', len(named), 'def', len(defined), 'edges', len(cg))
    json.dump(summary, open(os.path.join(outdir, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

if __name__ == '__main__':
    main()