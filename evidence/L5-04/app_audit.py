import json,sys,os,hashlib,collections
bdir=sys.argv[1]
m=json.load(open(os.path.join(bdir,'manifest.json'),encoding='utf-8'))
cert=m['cert']
print('manifest keys', list(m.keys()))
print('appName',m['appName'],'version',m['version'],'appid',m['appid'],'icon',m['icon'],'quickjs',m['quickjs'],'meta',m['meta'])
props=m['props']; add=props.get('addDesktop',{})
print('props keys', list(props.keys()), 'addDesktop keys', len(add), 'true count', sum(1 for v in add.values() if v is True), 'Icons', props.get('Icons'))
print('supportUnInstall', props.get('supportUnInstall'))
ext=collections.Counter(os.path.splitext(k)[1] or os.path.splitext(k)[0] for k in cert)
print('cert extensions', dict(ext))
print('cert entry fields', sorted({tuple(sorted(v.keys())) for v in cert.values()}))
tot=sum(v['size'] for v in cert.values()); print('cert size sum', tot, 'entries', len(cert))
onfiles=[]
for root,ds,fs in os.walk(bdir):
    for f in fs:
        p=os.path.join(root,f); rel=os.path.relpath(p,bdir).replace(os.sep,'/')
        onfiles.append(rel)
rels=set(onfiles)
certkeys=set(cert.keys())
print('files on disk (b):', len(rels))
print('in cert not on disk:', sorted(certkeys-rels))
print('on disk not in cert:', sorted(rels-certkeys))
bad=[]
for rel in sorted(certkeys & rels):
    p=os.path.join(bdir,rel.replace('/',os.sep))
    d=open(p,'rb').read()
    v=cert[rel]
    if len(d)!=v['size'] or hashlib.md5(d).hexdigest()!=v['md5']: bad.append(rel)
print('size/md5 mismatch:', bad)
# sizes by group
import glob
def sz(g): return sum(os.path.getsize(p) for p in g)
js=glob.glob(os.path.join(bdir,'*.js.bin')); im=glob.glob(os.path.join(bdir,'images','*.png')); so=glob.glob(os.path.join(bdir,'libs','*.so'))
print('js.bin',len(js),sz(js)); print('images',len(im),sz(im)); print('so',len(so),sz(so)); print('app_icon', os.path.getsize(os.path.join(bdir,'app_icon.png'))); print('manifest', os.path.getsize(os.path.join(bdir,'manifest.json')))