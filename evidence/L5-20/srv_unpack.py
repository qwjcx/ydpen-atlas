import zipfile, os, shutil, sys
AMR='/home/ydpen/ydpen/data/rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001712908385557.amr'
W='/home/ydpen/ydpen/work/w7-l5-20/unpacked'
if os.path.exists(W):
    print('exists, size:', sum(os.path.getsize(os.path.join(r,f)) for r,d,fs in os.walk(W) for f in fs)); sys.exit(0)
os.makedirs(W, exist_ok=True)
z=zipfile.ZipFile(AMR)
bad=z.testzip()
print('testzip_bad:', bad)
z.extractall(W)
n=sum(len(fs) for r,d,fs in os.walk(W))
print('extracted files:', n)
print('bytes:', sum(os.path.getsize(os.path.join(r,f)) for r,d,fs in os.walk(W) for f in fs))
