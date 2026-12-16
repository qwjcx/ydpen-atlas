import zipfile, subprocess, tempfile, os, shutil, re, sys, json, base64
AMR='/home/ydpen/ydpen/data/rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001712908385557.amr'
z=zipfile.ZipFile(AMR); tmp=tempfile.mkdtemp(prefix='l520_all_'); out={}
try:
    for n in [x for x in z.namelist() if x.endswith('.so')]:
        base=os.path.basename(n); p=os.path.join(tmp,base); open(p,'wb').write(z.read(n))
        s=subprocess.run(['strings','-n','5',p],capture_output=True,text=True).stdout.splitlines()
        clean=[]
        for x in s:
            if 'data1' in x or 'workspace' in x or '/home/' in x or 'Orange_Package' in x: continue
            if x.startswith('_Z') or x.startswith('_ZN') or x.startswith('NSt') or x.startswith('St') or x.startswith('ZN') or x.startswith('ZT') or x.startswith('ZNK'): continue
            if 'basic_string' in x or '__cxx11' in x: continue
            if len(x) > 160: continue
            clean.append(x)
        out[base]=sorted(set(clean))
finally:
    shutil.rmtree(tmp,ignore_errors=True)
sys.stdout.buffer.write(base64.b64encode(json.dumps(out,ensure_ascii=False).encode('utf-8')))