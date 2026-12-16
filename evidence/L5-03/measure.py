import json,sys,os,re,hashlib,zipfile,collections
root=sys.argv[1]; amr=sys.argv[2]
a=json.load(open(sys.argv[3],encoding='utf-8'))
# zip stats
z=zipfile.ZipFile(amr)
infos=z.infolist()
print('amr entries',len(infos),'uncompressed_sum',sum(i.file_size for i in infos),'compressed_sum',sum(i.compress_size for i in infos),'amr_size',os.path.getsize(amr),'sha256',hashlib.sha256(open(amr,'rb').read()).hexdigest())
# images refs
img=set(); per={}
for k,v in a.items():
    m=set()
    for x in v['atoms']:
        m.update(re.findall(r'images/[0-9a-f]{32}\.png', x))
        m.update(re.findall(r'assets/images/[A-Za-z0-9_./-]+\.png', x))
    if m: per[k]=sorted(m); img.update(m)
disk=set()
for r,ds,fs in os.walk(root):
    for f in fs:
        if f.endswith('.png'):
            rel=os.path.relpath(os.path.join(r,f),root).replace(os.sep,'/')
            if rel!='app_icon.png': disk.add(rel)
print('png disk (excl app_icon)',len(disk),'referenced',len(img),'missing',sorted(img-disk)[:10],'unreferenced count',len(disk-img))
print('unreferenced sample',sorted(disk-img)[:25])
print('ref modules',len(per))
print('top ref modules',sorted(((len(v2),k) for k,v2 in per.items()),reverse=True)[:12])
# assets unreferenced vs images
assets=set(x for x in disk if x.startswith('assets/')); imgs=set(x for x in disk if x.startswith('images/'))
print('assets referenced',len(assets&img),'of',len(assets),'| images referenced',len(imgs&img),'of',len(imgs))
# constant table pairs
v=a['Constant-384d98f1.js.bin']['atoms']
pairs=[]
for i in range(9,183,2):
    pairs.append((v[i],v[i+1]))
print('constant pairs',len(pairs),'distinct ids',len(set(p[0] for p in pairs)),'distinct names',len(set(p[1] for p in pairs)))
print('key pairs',[p for p in pairs if p[1] in ('Reciter','ReciterPlus','WordBook','ScanTransl','Settings','UserCenter','AppStore','MediaPlayer','PhotoAlbum','PhotographReading','Translator')])
# db column counts
b=open(os.path.join(root,'libs','arm64-orange','libbusiness_reciter.so'),'rb').read()
for t in [b'CREATE TABLE IF NOT EXISTS wordtag_temp_table', b'CREATE TABLE IF NOT EXISTS wordbooktable', b'CREATE TABLE IF NOT EXISTS wordtag_table', b'CREATE TABLE IF NOT EXISTS grade']:
    i=b.find(t); j=b.find(b';',i); s2=b[i:j+1].decode('latin1'); print(t.decode(),'len',len(s2),'cols',s2.count(',')+1)
print('memwords.db path count', b.count(b'/userdisk/database/memwords.db'), 'wordbook.db', b.count(b'/userdisk/database/wordbook.db'))