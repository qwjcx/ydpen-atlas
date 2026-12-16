import zipfile, subprocess, tempfile, os, shutil, re, sys, json, base64, hashlib
AMR='/home/ydpen/ydpen/data/rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001707294117702.amr'
z=zipfile.ZipFile(AMR)
tmp=tempfile.mkdtemp(prefix='l519_str_')
out={}
try:
    for n in [x for x in z.namelist() if x.endswith('.so')]:
        base=os.path.basename(n); p=os.path.join(tmp,base)
        open(p,'wb').write(z.read(n))
        s=subprocess.run(['strings','-n','3',p],capture_output=True,text=True).stdout.splitlines()
        # drop build paths / absolute build dirs entirely
        clean=[x for x in s if ('data1' not in x and 'workspace' not in x and '/home/' not in x and 'Orange_Package' not in x)]
        urls=sorted({x for x in clean if re.search(r'https?://|wss?://',x) and len(x)<220})
        slash=sorted({x for x in clean if x.startswith('/') and len(x)<160})
        key=[x for x in clean if re.search(r'(?i)(dictpen|littlep|little-p|/api/|/v1/|/v2/|chatAsk|messageScene|messageSource|taskId|sse|uploadImage|requestData|baseUrl|createMessageId|openapi|yd_gpt|youdao)', x) and len(x)<220 and not x.startswith('_Z')]
        key=sorted(set(key))
        out[base]={'urls':urls,'paths':slash,'key':key[:600],'key_total':len(key)}
finally:
    shutil.rmtree(tmp,ignore_errors=True)
raw=json.dumps(out,ensure_ascii=False,indent=1).encode('utf-8')
sys.stdout.buffer.write(base64.b64encode(raw))
