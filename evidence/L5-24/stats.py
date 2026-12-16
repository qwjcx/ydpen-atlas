import json,os,re,glob,hashlib,sys
b=sys.argv[1]
out={}
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
def md5(p): return hashlib.md5(open(p,'rb').read()).hexdigest()
files=[]
for root,ds,fs in os.walk(b):
    for f in fs:
        p=os.path.join(root,f); files.append(p)
out['b_files']=len(files); out['b_bytes']=sum(os.path.getsize(p) for p in files)
classes={'.js.bin':glob.glob(b+'/*.js.bin'),'png_images':glob.glob(b+'/images/*.png'),'.so':glob.glob(b+'/libs/*.so')}
for k,v in classes.items(): out[k+'_count']=len(v); out[k+'_bytes']=sum(os.path.getsize(p) for p in v)
out['app_icon_bytes']=os.path.getsize(b+'/app_icon.png'); out['manifest_bytes']=os.path.getsize(b+'/manifest.json')
out['hashes']={'manifest.json':sha(b+'/manifest.json'),'app.js.bin':sha(b+'/app.js.bin'),'libjsapi.so':sha(b+'/libs/libjsapi_photograph_reading_841018504.so'),'libbusiness.so':sha(b+'/libs/libbusiness_photograph_reading_841018504.so'),'app_icon.png':sha(b+'/app_icon.png')}
out['md5']={'manifest.json':md5(b+'/manifest.json'),'app.js.bin':md5(b+'/app.js.bin'),'libjsapi.so':md5(b+'/libs/libjsapi_photograph_reading_841018504.so'),'libbusiness.so':md5(b+'/libs/libbusiness_photograph_reading_841018504.so')}
a=json.load(open(sys.argv[2],encoding='utf-8'))
atoms=sum(v['atom_count'] for v in a.values()); wide=sum(len(v['wide']) for v in a.values())
out['js_atoms_total']=atoms; out['js_wide_atoms_total']=wide; out['js_modules_with_wide']=sum(1 for v in a.values() if v['wide'])
img=set(); per={}
for k,v in a.items():
    m=set()
    for x in v['atoms']:
        m.update(re.findall(r'images/[0-9a-f]{32}\.png', x))
    if m: per[k]=len(m); img.update(m)
out['images_referenced_unique']=len(img); out['images_ref_modules']=len(per)
tag=[m for fn,v in a.items() for x in v['atoms'] for m in re.findall(r'images/[0-9a-f]{32}\.png', x)]
out['images_ref_tokens']=len(tag)
g=json.load(open(sys.argv[3],encoding='utf-8'))
out['dep_nodes']=len(g['nodes']); out['dep_edges']=g['edge_count']
e=json.load(open(sys.argv[4],encoding='utf-8'))
for name,r in e.items(): out['elf_'+name]=r['summary'] | {'needed':len(r['needed']),'sha256':r['sha256']}
# atom refs to './' count
req=sum(1 for fn,v in a.items() for x in v['atoms'] if x.startswith('./') and x.endswith('.js'))
out['dot_slash_js_atoms']=req
json.dump(out, open(sys.argv[5],'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))