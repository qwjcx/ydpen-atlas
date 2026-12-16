import json,sys,os,hashlib,glob
bdir=sys.argv[1]
m=json.load(open(os.path.join(bdir,'manifest.json'),encoding='utf-8'))
cert=m['cert']
so=[k for k in cert if k.endswith('.so')]
for k in so:
    v=cert[k]; print('CERT', k, v['size'], v['md5'])
for p in glob.glob(os.path.join(bdir,'libs','*.so')):
    d=open(p,'rb').read(); print('DISK', os.path.basename(p), len(d), hashlib.md5(d).hexdigest())
bin_img=sum(v['size'] for k,v in cert.items() if not k.endswith('.so'))
disk_bi=sum(os.path.getsize(p) for p in glob.glob(os.path.join(bdir,'*.js.bin'))+glob.glob(os.path.join(bdir,'images','*.png')))
print('cert non-so bytes', bin_img, 'disk js.bin+images bytes', disk_bi)
print('cert so bytes', sum(v['size'] for k,v in cert.items() if k.endswith('.so')))
print('disk so bytes', sum(os.path.getsize(p) for p in glob.glob(os.path.join(bdir,'libs','*.so'))))
# md5 of disk so vs cert md5 set
cm={v['md5'] for v in cert.values()}
for p in glob.glob(os.path.join(bdir,'libs','*.so')):
    d=open(p,'rb').read(); print(os.path.basename(p), 'md5_in_cert?', hashlib.md5(d).hexdigest() in cm)