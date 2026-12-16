#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract sanitized printable strings from an ELF (pure stdlib).
Sections typed as metadata (.dynstr/.dynsym/.rela/.got/.hash/.text/...) are skipped;
the output keeps .rodata/.data.rel.ro/.comment/.data strings with offset and VA.
Usage: python extract_strings.py <elf> <out.tsv> [--min N]"""
import sys, struct, re, os

SKIP = {'.text', '.plt', '.init', '.fini', '.eh_frame', '.eh_frame_hdr', '.gnu.hash', '.hash',
        '.dynsym', '.dynstr', '.strtab', '.shstrtab', '.rela.dyn', '.rela.plt', '.rela',
        '.got', '.got.plt', '.dynamic', '.gnu.version', '.gnu.version_d', '.gnu.version_r',
        '.init_array', '.fini_array', '.note.gnu.build-id'}
REDACT = [
    (re.compile('/data' + '1/hard' + 'ware[^\\s"\\x00]*'), '<build-path-redacted>'),
    (re.compile('/home/' + 'ydpen[^\\s"\\x00]*'), '<host-path-redacted>'),
    (re.compile(r'192\.168\.\d{1,3}\.\d{1,3}'), '<pen-ip>'),
    (re.compile(r'MEB0[0-9A-Za-z]{8,}'), 'MEB0...'),
    (re.compile(r'(?<![0-9A-Fa-f])[0-9A-F]{16}(?![0-9A-Fa-f])'), '<redacted-16hex-token>'),
]
def redact(s):
    for rx, rep in REDACT:
        s = rx.sub(rep, s)
    return s

def parse_sections(b):
    shoff = struct.unpack_from('<Q', b, 40)[0]
    shent, shnum, shstr = struct.unpack_from('<HHH', b, 58)
    secs = []
    for i in range(shnum):
        o = shoff + i * shent
        nm, typ, fl, addr, off, size, link, info, al, en = struct.unpack_from('<IIQQQQIIQQ', b, o)
        secs.append(dict(nameoff=nm, type=typ, flags=fl, addr=addr, off=off, size=size, link=link, entsize=en))
    if shstr >= len(secs):
        return secs, {}
    sh = secs[shstr]
    for x in secs:
        e = b.find(b'\x00', sh['off'] + x['nameoff'])
        x['name'] = b[sh['off'] + x['nameoff']:e].decode('utf-8', 'replace')
    return secs, {x['name']: x for x in secs}

def main():
    elf, out = sys.argv[1], sys.argv[2]
    minlen = 4
    if '--min' in sys.argv:
        minlen = int(sys.argv[sys.argv.index('--min') + 1])
    b = open(elf, 'rb').read()
    secs, by = parse_sections(b)
    pat = re.compile(rb'[\x20-\x7e\t]{%d,}' % minlen)
    rows = []
    for s in secs:
        if s['type'] == 8 or s['size'] == 0 or s['name'] in SKIP:
            continue
        data = b[s['off']:s['off'] + s['size']]
        for m in pat.finditer(data):
            t = redact(m.group().decode('ascii', 'replace').strip())
            if not t:
                continue
            rows.append((s['name'], m.start(), s['addr'] + m.start(), t))
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('section\toffset\tvaddr\tstring\n')
        for sec, off, va, t in rows:
            f.write('%s\t0x%x\t0x%x\t%s\n' % (sec, off, va, t.replace('\t', ' ')))
    print(os.path.basename(elf), 'strings', len(rows), '->', out)

if __name__ == '__main__':
    main()