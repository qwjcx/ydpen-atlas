import os,sys,json,hashlib,collections,zipfile,re
root=sys.argv[1]  # extracted dir
amr=sys.argv[2] if len(sys.argv)>2 else None
out={}
files=[]
for dp,dn,fn in os.walk(root):
    for f in fn:
        p=os.path.join(dp,f)
        rel=os.path.relpath(p,root).replace(os.sep,'/')
        b=open(p,'rb').read()
        files.append((rel,len(b),hashlib.md5(b).hexdigest(),hashlib.sha256(b).hexdigest()))
files.sort()
print('FILES',len(files),'BYTES',sum(f[1] for f in files))
ext=collections.Counter(os.path.splitext(f[0])[1].lower() for f in files)
print('EXT',dict(ext))
print('ROOT_JS_BIN',sum(1 for f in files if '/' not in f[0] and f[0].endswith('.js.bin')))
if amr:
    z=zipfile.ZipFile(amr)
    infos=z.infolist()
    print('ZIP members',len(infos),'method',set(i.compress_type for i in infos),'create_system',set(i.create_system for i in infos),'zip64',any(i.file_size>=0xffffffff for i in infos))
    print('ZIP testzip',z.testzip())
    names=set(i.filename for i in infos)
    print('ZIP member names == disk files', names==set(f[0] for f in files))
    print('ZIP mtimes', sorted(set('%04d-%02d-%02d'% (i.date_time[0],i.date_time[1],i.date_time[2]) for i in infos)))
    m=json.loads(z.read('manifest.json'))
    cert=m['cert']
    md5map={f[0]:f[2] for f in files}; szmap={f[0]:f[1] for f in files}
    ok=0; bad=[]
    for k,v in cert.items():
        if k in md5map and md5map[k]==v['md5'] and szmap[k]==v['size']: ok+=1
        else: bad.append(k)
    print('CERT entries',len(cert),'verified',ok,'bad',len(bad))
    print('CERT uncovored members', sorted(names-set(cert)))
    print('manifest sha256', hashlib.sha256(z.read('manifest.json')).hexdigest())
    print('amr sha256', hashlib.sha256(open(amr,'rb').read()).hexdigest())
