#!/usr/bin/env python3
"""Record GCC/.comment build markers embedded in the 21 libraries (redacted)."""
import os,re,glob
D=os.path.dirname(os.path.abspath(__file__))
W=os.path.join(D,'_work')
raw=re.compile(rb'[\x20-\x7e]{4,}')
out=[]
for f in sorted(glob.glob(os.path.join(W,'*.so'))):
    b=open(f,'rb').read()
    # .comment section: printable strings containing 'GCC:'
    hits=sorted(set(m.group().decode() for m in raw.finditer(b) if b'GCC:' in m.group()))
    out.append((os.path.basename(f), hits))
with open(os.path.join(D,'build_markers.txt'),'w',encoding='utf-8',newline='\n') as fh:
    for f,h in out:
        fh.write(f"{f}\t{'; '.join(h) if h else '(no GCC .comment string)'}\n")
print('wrote build_markers.txt')
