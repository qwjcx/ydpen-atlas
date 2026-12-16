#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""01_stats.py <amr_path> <x_dir> <out_json> — 包级统计 + manifest/cert 复算（纯标准库）。"""
import sys, os, json, hashlib, zipfile, collections
amr, root, outp = sys.argv[1], sys.argv[2], sys.argv[3]
bh = hashlib.sha256(open(amr,'rb').read()).hexdigest(); bsz = os.path.getsize(amr)
res = {'amr': {'bytes': bsz, 'sha256': bh}, 'files': [], 'ext': {}, 'top': {}}
z = zipfile.ZipFile(amr)
res['zip'] = {'members': len(z.infolist()), 'crc_errors': z.testzip(), 'has_zip64': any(i.file_size>0xffffffff for i in z.infolist()), 'dup_names': len(z.namelist())-len(set(z.namelist()))}
ext = collections.defaultdict(lambda: [0,0]); top = collections.defaultdict(lambda: [0,0])
total = 0
for dp, dn, fn in os.walk(root):
    for f in fn:
        p = os.path.join(dp, f); rel = os.path.relpath(p, root).replace(os.sep,'/')
        b = open(p,'rb').read(); total += len(b)
        e = os.path.splitext(f)[1] or '(none)'
        ext[e][0]+=1; ext[e][1]+=len(b)
        t = rel.split('/')[0] if '/' in rel else '(root)'
        top[t][0]+=1; top[t][1]+=len(b)
        res['files'].append((rel, len(b)))
res['ext'] = dict(ext); res['top'] = dict(top); res['total_bytes'] = total
man = json.load(open(os.path.join(root,'manifest.json'),encoding='utf-8'))
res['manifest_keys'] = list(man.keys())
res['manifest'] = {k: man[k] for k in ('appName','version','appid','icon','quickjs','meta')}
res['props'] = man['props']
cert = man['cert']; ok=0; bad=[]; missing=[]
names = set(r for r,_ in res['files'])
for rel, meta in cert.items():
    p = os.path.join(root, rel)
    if not os.path.isfile(p): missing.append(rel); continue
    b = open(p,'rb').read()
    if len(b)==meta['size'] and hashlib.md5(b).hexdigest()==meta['md5']: ok+=1
    else: bad.append(rel)
res['cert'] = {'count': len(cert), 'ok': ok, 'bad': bad, 'missing': missing,
               'not_in_cert': sorted(names - set(cert.keys())),
               'cert_ext': dict(collections.Counter(os.path.splitext(k)[1] for k in cert))}
res['files'].sort()
json.dump(res, open(outp,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('amr bytes=%d sha256=%s' % (bsz,bh))
print('zip', res['zip'], 'files=%d total=%d' % (len(res['files']), total))
print('ext', dict(ext)); print('top', dict(top))
print('manifest keys', res['manifest_keys'], res['manifest'])
print('props.addDesktop true:', [k for k,v in man['props']['addDesktop'].items() if v])
print('cert count=%d ok=%d bad=%s missing=%s not_in_cert=%s' % (len(cert),ok,bad,missing,res['cert']['not_in_cert']))
print('cert_ext', res['cert']['cert_ext'])
for rel,sz in res['files']:
    if rel.endswith('.so') or rel.endswith('.json') or '/' not in rel: print('  %9d %s' % (sz, rel))