import json,re,os,collections
base=os.path.dirname(os.path.abspath(__file__))
root=os.path.join(base,'_work','x')
a=json.load(open(os.path.join(base,'atom_tables.json'),encoding='utf-8'))
out={}; imgs=collections.defaultdict(set)
for mod,v in a.items():
    ats=v['atoms']
    files=sorted(set(s for s in ats if s.endswith('.vue') or (s.endswith('.js') and '/' in s and not s.startswith('.'))))
    vue=[s for s in files if s.endswith('.vue')]
    scope=sorted(set(s for s in ats if re.match(r'^data-v-[0-9a-f]{8}$',s)))
    img=sorted(set(s for s in ats if 'images/' in s and s.endswith(('.png','.gif','.jpg'))))
    out[mod]={'vue_files':vue,'scope_ids':scope,'image_atoms':img,'file_atoms_other':[s for s in files if not s.endswith('.vue')]}
    for x in img: imgs[x].add(mod)
json.dump(out, open(os.path.join(base,'vue_scope_imgs.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
disk=set()
for dp,dn,fn in os.walk(root):
    for f in fn:
        if f.lower().endswith(('.png','.gif','.jpg','.mp3')):
            disk.add(os.path.relpath(os.path.join(dp,f),root).replace(os.sep,'/'))
missing=[x for x in imgs if x not in disk]
used=set()
for x in imgs:
    b=os.path.basename(x)
    for d in disk:
        if os.path.basename(d)==b: used.add(d)
unused=sorted(d for d in disk if d not in used and not d.endswith('.mp3'))
json.dump({'disk_media_count':len(disk),'literal_image_atoms':len(imgs),'used_by_basename':sorted(used),'unused_disk_media':unused,'missing_atom_paths':missing,'usage_by_module':{k:sorted(v) for k,v in sorted(imgs.items())}}, open(os.path.join(base,'img_audit.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('vue files', len(set(x for m in out.values() for x in m['vue_files'])), 'scope ids', sum(len(m['scope_ids']) for m in out.values()), 'img atoms', len(imgs), 'disk media', len(disk), 'used', len(used), 'missing', len(missing))
