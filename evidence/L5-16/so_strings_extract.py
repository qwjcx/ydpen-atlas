#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""so_strings_extract.py - L5-16: strings from .rodata of universal_scan .so files (redacted).
Use: python so_strings_extract.py <a.so> [<b.so> ...]
Redaction: build-machine paths -> <build-path-redacted>; credential-shaped strings -> <credential len=N classes=... fp=sha256(salt+value)[:12]>."""
import re,sys,struct,hashlib
SALT='ydpen-atlas-L5-16'
def rodata(p):
    b=open(p,'rb').read()
    e_shoff,=struct.unpack_from('<Q',b,0x28)
    e_shentsize,e_shnum,e_shstrndx=struct.unpack_from('<HHH',b,0x3A)
    secs=[]
    for i in range(e_shnum):
        off=e_shoff+i*e_shentsize
        name,typ,flags,addr,offset,size,link,info,align,entsize=struct.unpack_from('<IIQQQQIIQQ',b,off)
        secs.append((name,typ,offset,size))
    sh=secs[e_shstrndx]
    def cs(o):
        e=b.index(b'\0',o); return b[o:e].decode('latin1')
    for name,typ,offset,size in secs:
        if cs(sh[2]+name)=='.rodata': return b,offset,size
    return b,0,0
CRED=re.compile(r'^[A-Za-z0-9@#!$%^&*+_.\-]{12,40}$')
def cred_like(s):
    if not CRED.match(s): return False
    up=any(c.isupper() for c in s); lo=any(c.islower() for c in s); di=any(c.isdigit() for c in s)
    sy=any(c in '@#!$%^&*' for c in s)
    return up and lo and di and sy
def fp(s): return hashlib.sha256((SALT+s).encode('utf-8')).hexdigest()[:12]
def classes(s):
    return ''.join(x for x,c in zip('ULDS',[any(c.isupper() for c in s),any(c.islower() for c in s),any(c.isdigit() for c in s),any(not c.isalnum() for c in s)]) if c)
def redact(s):
    if 'data1/hardware' in s or '/data1' in s: return '<build-path-redacted>'
    if cred_like(s): return '<credential len=%d classes=%s fp=%s>' % (len(s), classes(s), fp(s))
    return s
for p in sys.argv[1:]:
    b,off,size=rodata(p)
    nm=p.replace(chr(92),'/').split('/')[-1]
    print('===== %s | .rodata off=0x%06x size=%d =====' % (nm, off, size))
    strings=[]
    for m in re.finditer(rb'[ -~]{4,}', b[off:off+size]):
        s=m.group().decode('latin1')
        if s.startswith('_Z'): continue
        if len(s)<=2: continue
        strings.append((off+m.start(), s))
    print('## A. endpoints / templates (http/https/ws/wss)')
    for o,s in strings:
        if re.search(r'(https?|wss?)://', s): print('  0x%06x %s' % (o, redact(s)[:400]))
    print('## B. absolute paths')
    for o,s in strings:
        if s.startswith('/') and not s.startswith('//'):
            print('  0x%06x %s' % (o, redact(s)[:200]))
    print('## C. credential-shaped strings (values redacted)')
    for o,s in strings:
        if cred_like(s): print('  0x%06x len=%d classes=%s fp=%s' % (o, len(s), classes(s), fp(s)))
    print('## D. build/compiler metadata')
    for o,s in strings:
        if s.startswith('GCC:') or 'Buildroot' in s: print('  0x%06x %s' % (o, s[:200]))
    print('## E. other .rodata strings (redacted, <=300 chars)')
    for o,s in strings:
        if re.search(r'(https?|wss?)://', s) or (s.startswith('/') and not s.startswith('//')) or cred_like(s): continue
        if s.startswith('GCC:') or 'Buildroot' in s: continue
        if len(s)>300: s=s[:300]+'...'
        print('  0x%06x %s' % (o, redact(s)))
    print()