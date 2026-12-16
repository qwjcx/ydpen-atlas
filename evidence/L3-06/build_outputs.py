# -*- coding: utf-8 -*-
# Build L3-06 evidence tables from server ELF scan + downloaded binaries.
import os, re, json, struct, hashlib, csv
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.join(HERE, '_work')
EXPDIR = os.path.join(HERE, 'exports')
os.makedirs(EXPDIR, exist_ok=True)
BIND = {0:'LOCAL',1:'GLOBAL',2:'WEAK',10:'GNU_UNIQUE'}
STYPE = {0:'NOTYPE',1:'OBJECT',2:'FUNC',3:'SECTION',4:'FILE',5:'COMMON',6:'TLS',10:'GNU_IFUNC'}
def parse_dyn(data):
    if data[:4] != b'\x7fELF' or data[4] != 2: return None
    e_shoff = struct.unpack_from('<Q', data, 40)[0]
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', data, 58)
    secs = []
    for i in range(e_shnum):
        off = e_shoff + i*e_shentsize
        secs.append(struct.unpack_from('<IIQQQQIIQQ', data, off))
    shstr = secs[e_shstrndx]
    def nm(n):
        s = data[shstr[4]+n:]; return s.split(b'\0',1)[0].decode('latin1')
    byname = {nm(s[0]): s for s in secs}
    out = {'exports': [], 'imports': [], 'needed': [], 'soname': ''}
    dyn = byname.get('.dynamic')
    if dyn:
        st = secs[dyn[6]]; strtab = data[st[4]:st[4]+st[5]]
        for j in range(0, dyn[5], 16):
            tag, val = struct.unpack_from('<qQ', data, dyn[4]+j)
            if tag == 0: break
            e = strtab.find(b'\0', val); sv = strtab[val:e].decode('latin1')
            if tag == 1: out['needed'].append(sv)
            elif tag == 14: out['soname'] = sv
    sym = byname.get('.dynsym')
    if sym:
        st = secs[sym[6]]; strtab = data[st[4]:st[4]+st[5]]
        ent = sym[9] or 24
        for j in range(0, sym[5], ent):
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', data, sym[4]+j)
            if st_name == 0: continue
            e = strtab.find(b'\0', st_name); name = strtab[st_name:e].decode('latin1')
            rec = (BIND.get(st_info>>4, str(st_info>>4)), STYPE.get(st_info&0xf, str(st_info&0xf)), st_shndx, st_value, st_size, name)
            if st_shndx != 0: out['exports'].append(rec)
            else: out['imports'].append(name)
    return out
# inventory
inv = json.load(open(os.path.join(HERE,'..','..','inventory.json'), encoding='utf-8'))
invmap = {it['p']: it for it in inv['items']}
# server scan
rows = []
with open(os.path.join(W,'l306_elfscan.tsv'), encoding='utf-8') as f:
    rd = csv.DictReader(f, delimiter='\t')
    for r in rd: rows.append(r)
audio = json.load(open(os.path.join(W,'l306_audio_exports.json'), encoding='utf-8'))
# out2 metadata table (audio-pathed ELF files)
keyset = sorted(audio.keys())
with open(os.path.join(HERE,'out2_elf_metadata.tsv'),'w',encoding='utf-8',newline='') as f:
    w = csv.writer(f, delimiter='\t')
    w.writerow(['path','size','sha256','machine','etype','soname','needed','dynsym_total','defined','undefined','inv_sha_match'])
    for r in rows:
        if r['path'] in audio:
            it = invmap.get(r['path'])
            ok = 'n/a' if not it else ('match' if it.get('h')==r['sha256'] else 'MISMATCH')
            w.writerow([r['path'],r['size'],r['sha256'],r['machine'],r['etype'],r['soname'],r['needed'],r['dynsym_total'],r['defined'],r['undefined'],ok])
# out3 reverse deps
rev = {}
for r in rows:
    for n in r['needed'].split(';'):
        if n: rev.setdefault(n, []).append(r['path'])
targets = {}
for r in rows:
    if r['path'] in audio and r['soname']: targets[r['soname']] = r['path']
with open(os.path.join(HERE,'out3_reverse_deps.tsv'),'w',encoding='utf-8',newline='') as f:
    w = csv.writer(f, delimiter='\t')
    w.writerow(['soname','lib_path','dependents_count','dependents'])
    for so in sorted(targets):
        deps = sorted(set(rev.get(so, [])))
        w.writerow([so, targets[so], len(deps), ';'.join(deps)])
# full exports per downloaded lib with bind/type
summary = []
def short(lib): return re.sub(r'[^A-Za-z0-9_.+-]', '_', lib)
for dp, dn, fn in os.walk(W):
    for f in sorted(fn):
        p = os.path.join(dp, f)
        with open(p,'rb') as fh: head = fh.read(4)
        if head != b'\x7fELF': continue
        data = open(p,'rb').read()
        d = parse_dyn(data)
        rel = os.path.relpath(p, W).replace('\\','/')
        name = short(rel)
        with open(os.path.join(EXPDIR, name + '.exports.tsv'),'w',encoding='utf-8',newline='') as f:
            w = csv.writer(f, delimiter='\t'); w.writerow(['bind','type','shndx','value','size','name'])
            for rec in d['exports']: w.writerow(rec)
        nfun = sum(1 for r in d['exports'] if r[1]=='FUNC')
        nw = sum(1 for r in d['exports'] if r[0]=='WEAK')
        summary.append((rel, len(data), hashlib.sha256(data).hexdigest(), d['soname'], len(d['exports']), nfun, len(d['exports'])-nfun, nw, len(d['imports']), ';'.join(d['needed'])))
with open(os.path.join(HERE,'out4_exports_summary.tsv'),'w',encoding='utf-8',newline='') as f:
    w = csv.writer(f, delimiter='\t')
    w.writerow(['lib','size','sha256','soname','exports_total','exports_func','exports_nonfunc','exports_weak','imports_total','needed'])
    for row in sorted(summary): w.writerow(row)
# NEEDED graph restricted to audio libs
audioset = set(targets)
with open(os.path.join(HERE,'out7_needed_graph.tsv'),'w',encoding='utf-8',newline='') as f:
    w = csv.writer(f, delimiter='\t'); w.writerow(['path','soname','needed_audio_deps','needed_total'])
    for r in sorted(rows, key=lambda x: x['path']):
        if r['path'] in audio:
            nd = [n for n in r['needed'].split(';') if n]
            ad = [n for n in nd if n in audioset or 'audio' in n or 'sound' in n or 'speex' in n or 'alsa' in n]
            w.writerow([r['path'], r['soname'], ';'.join(ad), len(nd)])
print('audio elf files', len(audio), 'downloaded parsed', len(summary), 'reverse-dep sonames', len(targets))
print('mismatches:', [r['path'] for r in rows if r['path'] in audio and invmap.get(r['path'],{}).get('h') != r['sha256']][:5])
