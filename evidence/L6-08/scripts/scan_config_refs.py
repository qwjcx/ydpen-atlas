#!/usr/bin/env python3
# L6-08: scan targeted ELF files for config/model/rknn string references (read-only).
import os, sys, subprocess
root = sys.argv[1]
cands = []
def add_dir(rel, exts=None):
    d = os.path.join(root, rel)
    if not os.path.isdir(d): return
    for n in sorted(os.listdir(d)):
        p = os.path.join(d, n)
        if os.path.isfile(p) and not os.path.islink(p):
            with open(p,'rb') as f: magic=f.read(4)
            if magic == b'\x7fELF': cands.append(os.path.join(rel, n))
add_dir('oem/YoudaoDictPen/output/libs')
add_dir('etc/miniapp/jsapis')
add_dir('oem/secondary/etc/miniapp/jsapis')
add_dir('usr/lib')
add_dir('usr/bin')
for rel in ['oem/YoudaoDictPen/output/SoundPlayer','oem/YoudaoDictPen/output/SoundRecord','oem/YoudaoDictPen/output/ResourceManager','usr/bin/miniapp']:
    p=os.path.join(root, rel)
    if os.path.isfile(p) and open(p,'rb').read(4)==b'\x7fELF': cands.append(rel)
pats = ['rk3562.cfg','conf.json','model.cfg','model-path=','model.npz','model-weight','tokenizer.txt','llmModel','transformer_c2e','transformer_e2c','localdict','tts.bin','4gram','cnnblock','vhuman_96x96','zlog_','speechasr.json','longspeechasr.json','poemrecite.json','yd_dbus_session','bf.bin','youdao_afe_lim','youdao_player_lim','cfg.json','local_packages.json','librknnrt.so','rknn_init','rknn_run','rknn_query','/model.cfg','/model.dat','patchV2.bin','patch.bin','words.txt','frames_weight','patch.txt.bin']
hits = {p: [] for p in pats}
for rel in cands:
    with open(os.path.join(root, rel),'rb') as f: data=f.read()
    for p in pats:
        if p.encode() in data: hits[p].append(rel)
print('# ELF candidates scanned:', len(cands))
for p in pats:
    print('## PATTERN', p, '=>', len(hits[p]))
    for r in hits[p][:40]: print('   ', r)
keybins = ['oem/YoudaoDictPen/output/libs/libyocr.so','oem/YoudaoDictPen/output/libs/libytts.so','oem/YoudaoDictPen/output/libs/libyasr2.so','oem/YoudaoDictPen/output/libs/libmini-nmt.so','oem/YoudaoDictPen/output/libs/libqwen2translate.so','oem/YoudaoDictPen/output/libs/libmini-llm.so','oem/YoudaoDictPen/output/libs/libvhumanoffline.so','oem/YoudaoDictPen/output/libs/libfuzzy_search.so','oem/YoudaoDictPen/output/libs/libyddal_base_nmt.so','oem/YoudaoDictPen/output/libs/libyddal_base_dict.so','oem/YoudaoDictPen/output/libs/libyddal_business_core.so','oem/YoudaoDictPen/output/libs/libyddal_common_soundrecord.so','oem/YoudaoDictPen/output/libs/libyddal_common_soundplayer.so','oem/YoudaoDictPen/output/SoundPlayer','oem/YoudaoDictPen/output/SoundRecord','oem/YoudaoDictPen/output/ResourceManager','usr/bin/miniapp']
print('# DT_NEEDED (filtered: engine/yddal/rknn)')
filt = ['libyocr','libytts','libyasr2','libmini-nmt','libqwen2translate','libmini-llm','libvhumanoffline','libfuzzy_search','libYoudaoStitch','librknnrt','libyddal','libbf.so','libyoudao_afe_lim','libncnn','libgomp']
for rel in keybins:
    p=os.path.join(root, rel)
    if not os.path.isfile(p): print('MISSING', rel); continue
    try:
        out=subprocess.check_output(['readelf','-d',p], stderr=subprocess.DEVNULL).decode('utf-8','replace')
    except Exception as e:
        print('readelf fail', rel, e); continue
    needed=[l.split('[')[1].split(']')[0] for l in out.splitlines() if '(NEEDED)' in l and '[' in l]
    sel=[n for n in needed if any(x in n for x in filt)]
    print('###', rel, 'NEEDED_total=%d'%len(needed), 'filtered:', ','.join(sel))