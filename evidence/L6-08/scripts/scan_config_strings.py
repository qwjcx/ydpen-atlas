#!/usr/bin/env python3
# L6-08: printable string context around config tokens in targeted ELFs (read-only).
import os, sys, re
root = sys.argv[1]
cands = []
def add(rel):
    p=os.path.join(root, rel)
    if os.path.isfile(p) and not os.path.islink(p) and open(p,'rb').read(4)==b'\x7fELF': cands.append(rel)
for d in ['oem/YoudaoDictPen/output/libs','etc/miniapp/jsapis','oem/secondary/etc/miniapp/jsapis','usr/lib','usr/bin']:
    dp=os.path.join(root,d)
    if os.path.isdir(dp):
        for n in sorted(os.listdir(dp)): add(os.path.join(d,n))
for rel in ['oem/YoudaoDictPen/output/SoundPlayer','oem/YoudaoDictPen/output/SoundRecord','oem/YoudaoDictPen/output/ResourceManager','usr/bin/miniapp']: add(rel)
toks = [b'configs/', b'zlog_miniapp', b'zlog_soundplayer', b'zlog_soundrecord', b'zlog_resourcemanager', b'yd_dbus_session', b'speechasr', b'poemrecite', b'afe_lim', b'player_lim', b'bf.bin', b'Fontsyd', b'local_packages', b'cfg.json', b'/vhuman', b'/nmt/', b'/asr/', b'/ocr/', b'/tts/', b'.rknn.encrypt', b'llmModel']
rx = re.compile(rb'[\x20-\x7e]{4,}')
for rel in cands:
    data=open(os.path.join(root,rel),'rb').read()
    found=[]
    for m in rx.finditer(data):
        s=m.group(0)
        if any(t in s for t in toks):
            t=s.decode('latin1')
            if len(t)>200: t=t[:200]+'...'
            found.append(t)
    if found:
        seen=[]; 
        for t in found:
            if t not in seen: seen.append(t)
        print('###', rel, 'strings=%d'%len(seen))
        for t in seen[:14]: print('   ', t)
    