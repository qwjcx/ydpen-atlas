import zipfile, subprocess, tempfile, os, shutil, re, sys, json, base64
AMR='/home/ydpen/ydpen/data/rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001707294117702.amr'
z=zipfile.ZipFile(AMR)
tmp=tempfile.mkdtemp(prefix='l519_ctx_')
out={}
try:
    for n in [x for x in z.namelist() if x.endswith('.so')]:
        base=os.path.basename(n); p=os.path.join(tmp,base)
        open(p,'wb').write(z.read(n))
        lines=subprocess.run(['strings','-t','x','-n','4',p],capture_output=True,text=True).stdout.splitlines()
        parsed=[]
        for l in lines:
            mm=re.match(r'\s*([0-9a-f]+)\s+(.*)$', l)
            if mm: parsed.append((int(mm.group(1),16), mm.group(2)))
        targets=[x for x in parsed if x[1].startswith('/teacherp') or x[1].startswith('/zhiyun') or x[1].startswith('/stitched')]
        ctx=[]
        for off,txt in targets:
            window=[t for o,t in parsed if abs(o-off)<=900 and 'data1' not in t and 'workspace' not in t and '/home/' not in t]
            ctx.append({'off':hex(off),'s':txt,'ctx':window})
        out[base]=ctx
finally:
    shutil.rmtree(tmp, ignore_errors=True)
raw=json.dumps(out,ensure_ascii=False,indent=1).encode('utf-8')
sys.stdout.buffer.write(base64.b64encode(raw))
