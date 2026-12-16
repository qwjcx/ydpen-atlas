# -*- coding: utf-8 -*-
import os, csv, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.join(HERE, '_work')
audio = json.load(open(os.path.join(W,'l306_audio_exports.json'), encoding='utf-8'))
downloaded = set()
for dp, dn, fn in os.walk(W):
    for f in fn:
        p = os.path.join(dp,f)
        with open(p,'rb') as fh:
            if fh.read(4)==b'\x7fELF': downloaded.add(f)
out = ['# audio-path ELF files in rootfs_x (n=%d); local_parsed marks whether blob was fetched for local dynsym/string extraction' % len(audio)]
for p in sorted(audio):
    d = audio[p]
    bn = os.path.basename(p)
    out.append('%s\t%d\t%s\tparsed=%s\tsoname=%s' % (p, d['size'], d['sha256'], 'yes' if bn in downloaded else 'no', d.get('soname','')))
open(os.path.join(HERE,'out14_audio_elf_list.txt'),'w',encoding='utf-8').write('\n'.join(out)+'\n')
c = collections.Counter('/'.join(p.split('/')[:3]) for p in audio)
print('dirs:', dict(c))
print('not parsed:', [p for p in sorted(audio) if os.path.basename(p) not in downloaded])
