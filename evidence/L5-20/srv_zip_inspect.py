import zipfile, json, hashlib, collections, sys
P='/home/ydpen/ydpen/data/rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001712908385557.amr'
raw=open(P,'rb').read()
print('amr_bytes',len(raw),'sha256',hashlib.sha256(raw).hexdigest())
z=zipfile.ZipFile(P)
infos=z.infolist()
print('zip_comment_len',len(z.comment))
print('members',len(infos),'unique',len({i.filename for i in infos}))
print('total_uncompressed',sum(i.file_size for i in infos),'total_compressed',sum(i.compress_size for i in infos))
print('compress_types',dict(collections.Counter(i.compress_type for i in infos)))
print('zip64', any(i.file_size>=0xffffffff for i in infos))
print('dates',collections.Counter('%04d-%02d-%02d'%(i.date_time[0],i.date_time[1],i.date_time[2]) for i in infos).most_common(5))
ext=collections.Counter()
for i in infos:
    n=i.filename
    if n.endswith('/'): ext['(dir)']+=1; continue
    ext[n.rsplit('.',1)[-1].lower() if '.' in n.split('/')[-1] else '(noext)']+=1
print('ext_counts',dict(ext))
top=collections.Counter(i.filename.split('/')[0] for i in infos)
print('top_dirs',dict(top))
for i in infos:
    n=i.filename
    if n.endswith('.so') or n=='manifest.json' or n=='app_icon.png' or (n.endswith('.js.bin') and '/' not in n):
        print('MEMBER %-70s %10d %s' % (n, i.file_size, hashlib.sha256(z.read(i)).hexdigest()[:16]))
print('---MANIFEST---')
m=json.loads(z.read('manifest.json').decode('utf-8'))
print('top_keys',list(m.keys()))
for k in ('appName','version','appid','icon','quickjs','meta'):
    print(k,'=',json.dumps(m.get(k),ensure_ascii=False))
pr=m.get('props',{})
print('props_keys',list(pr.keys()))
print('props',json.dumps(pr,ensure_ascii=False)[:4000])
c=m.get('cert',{})
print('cert_entries',len(c),'cert_size_sum',sum(v['size'] for v in c.values()))
print('cert_ext',dict(collections.Counter((k.rsplit('.',1)[-1] if '.' in k.split('/')[-1] else '(noext)') for k in c)))
print('cert_so_keys',[(k,c[k]) for k in c if k.endswith('.so')])
names=set(i.filename for i in infos if not i.filename.endswith('/'))
print('cert_not_on_disk',sorted(set(c)-names))
print('disk_not_in_cert',sorted(names-set(c))[:60], 'count', len(names-set(c)))
bad=[]
for k,v in c.items():
    if k not in names: continue
    b=z.read(k)
    if len(b)!=v['size'] or hashlib.md5(b).hexdigest()!=v['md5']: bad.append(k)
print('cert_mismatch',len(bad),bad[:10])
js=[i for i in infos if i.filename.endswith('.js.bin')]
print('js_bin_count',len(js),'bytes',sum(i.file_size for i in js),'nested',sum(1 for i in js if '/' in i.filename))
so=[i for i in infos if i.filename.endswith('.so')]
print('so_count',len(so),'bytes',sum(i.file_size for i in so))
for extname in ('png','gif','mp3','json'):
    lst=[i for i in infos if i.filename.lower().endswith('.'+extname)]
    print(extname+'_count',len(lst),'bytes',sum(i.file_size for i in lst))
big=sorted(infos,key=lambda i:-i.file_size)[:15]
print('largest',[(i.filename,i.file_size) for i in big])
d=collections.Counter()
for i in infos:
    parts=i.filename.split('/')
    d['/'.join(parts[:-1]) or '(root)']+=1
for k,v in d.most_common(40): print('DIR',k,v)
