#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""measure.py - L5-16 summary counts/hashes -> stats.json. Use: python measure.py <amr_file> <extracted_dir> <atoms.json> <depgraph.json> <elf_report.json> <out.json>"""
import sys,os,json,hashlib,collections
amr,root,atoms_p,dep_p,elf_p,out=sys.argv[1:7]
a=json.load(open(atoms_p,encoding='utf-8')); d=json.load(open(dep_p,encoding='utf-8')); e=json.load(open(elf_p,encoding='utf-8'))
b=open(amr,'rb').read()
st={'amr':{'size':len(b),'sha256':hashlib.sha256(b).hexdigest(),'md5':hashlib.md5(b).hexdigest()}}
import zipfile
z=zipfile.ZipFile(amr)
st['amr']['entries']=len(z.namelist()); st['amr']['uncompressed_bytes']=sum(i.file_size for i in z.infolist())
files=[]
for r,ds,fs in os.walk(root):
    for f in fs: files.append(os.path.relpath(os.path.join(r,f),root).replace(os.sep,'/'))
files.sort()
grp=collections.Counter(); gb=collections.Counter()
for f in files:
    g='images' if f.startswith('images/') else 'libs' if f.startswith('libs/') else 'services' if f.startswith('services/') else ('root' if '/' not in f else f.split('/')[0])
    grp[g]+=1; gb[g]+=os.path.getsize(os.path.join(root,f))
st['files']={'count':len(files),'groups':dict(grp),'group_bytes':dict(gb)}
st['js']={'js_bin':len(a),'atoms':sum(v['atom_count'] for v in a.values()),'wide_atoms':sum(len(v['wide']) for v in a.values()),'js_bin_bytes':sum(v['file_size'] for v in a.values())}
st['depgraph']={'nodes':len(d['nodes']),'edges':d['edge_count'],'dangling':len(d['dangling'])}
st['images']={'png_total':sum(1 for f in files if f.endswith('.png')),'gif':sum(1 for f in files if f.endswith('.gif')),'under_images_dir':sum(1 for f in files if f.startswith('images/'))}
m=json.load(open(os.path.join(root,'manifest.json'),encoding='utf-8'))
st['manifest']={'keys':list(m.keys()),'appName':m['appName'],'version':m['version'],'appid':m['appid'],'otaVersion':m.get('meta',{}).get('otaVersion'),'quickjs':m.get('quickjs'),'cert_entries':len(m.get('cert',{})),'cert_size_sum':sum(v['size'] for v in m.get('cert',{}).values())}
st['elf']={}
for k,v in e.items():
    nm=k.replace(chr(92),'/').split('/')[-1]
    st['elf'][nm]={'size':v['size'],'sha256':v['sha256'],'md5':v['md5'],'soname':v['soname'],'needed':len(v['needed']),'summary':v['summary']}
json.dump(st,open(out,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(json.dumps(st,ensure_ascii=False,indent=1))