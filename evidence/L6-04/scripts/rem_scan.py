import os, sys, json, hashlib, ast, zipfile, struct, io
ROOT=os.environ['ROOTFS_X'] + '/oem/YoudaoDictPen/output/tts'
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda: f.read(1<<20), b''): h.update(b)
    return h.hexdigest()
files=[]
for dp,dn,fn in os.walk(ROOT):
    for n in sorted(fn):
        p=os.path.join(dp,n); files.append(p)
files.sort()
out={'files':[], 'rknn':[], 'headers':[], 'npz':{}, 'mecab':{}, 'text':{}, 'fst':[], 'zip_or_other':[]}
for p in files:
    rel=os.path.relpath(p, ROOT).replace(os.sep,'/')
    st=os.stat(p)
    out['files'].append({'rel':rel,'size':st.st_size,'sha256':sha(p)})
print('scanned files', len(out['files']), file=sys.stderr)
def brace_span(s, start):
    depth=0; ins=None; esc=False
    for i in range(start, len(s)):
        c=s[i]
        if ins:
            if esc: esc=False
            elif c=='\\': esc=True
            elif c==ins: ins=None
            continue
        if c in '\'"': ins=c; continue
        if c=='{': depth+=1
        elif c=='}':
            depth-=1
            if depth==0: return i+1
    return -1
for p in files:
    rel=os.path.relpath(p, ROOT).replace(os.sep,'/')
    with open(p,'rb') as f: head=f.read(64)
    if rel.endswith('.rknn'):
        d=open(p,'rb').read()
        rec={'rel':rel,'size':len(d),'magic':d[:4].decode('latin1'),'u32_4_8':struct.unpack('<II',d[4:12]),'u32_12_16':struct.unpack('<I',d[12:16])[0],'u32_16_20':struct.unpack('<I',d[16:20])[0]}
        j=d.find(b'{' + b"'attrs'")
        rec['attrs_offset']=j
        if j>=0:
            end=brace_span(d.decode('latin1'), j)
            txt=d[j:end].decode('latin1')
            try:
                ad=ast.literal_eval(txt)
                rec['attrs']=ad.get('attrs')
                rec['quant_tab']=ad.get('quant_tab')
                rec['dynamic_shapes']=ad.get('dynamic_shapes')
            except Exception as e:
                rec['attrs_error']=str(e); rec['attrs_head']=txt[:200]
        else:
            rec['attrs_error']='not found'
        i=d.find(b'compiler version:'); rec['compiler']=d[i:i+110].split(b'\x00')[0].decode('latin1') if i>=0 else None
        for fw in [b'ONNX', b'CAFFE', b'TENSORFLOW', b'TFLITE', b'PYTORCH']:
            if d.find(fw, 400, 900)>=0: rec['source_framework']=fw.decode()
        out['rknn'].append(rec)
    else:
        h={'rel':rel,'size':os.path.getsize(p),'head_hex':head[:32].hex(),'head_ascii':''.join(chr(c) if 32<=c<127 else '.' for c in head[:32])}
        out['headers'].append(h)
    if rel.endswith('.npz'):
        z=zipfile.ZipFile(p); names=z.namelist(); arr=[]
        for nm in names:
            with z.open(nm) as f:
                b=f.read(4096)
            if b[:6]==b'\x93NUMPY':
                vmaj=b[6]; vmin=b[7]
                if vmaj==1: hl=struct.unpack('<H', b[8:10])[0]; hs=10
                else: hl=struct.unpack('<I', b[8:12])[0]; hs=12
                try: hdr=ast.literal_eval(b[hs:hs+hl].decode('latin1'))
                except Exception as e: hdr={'err':str(e)}
                arr.append({'name':nm,'npy':True,'descr':hdr.get('descr'),'fortran':hdr.get('fortran_order'),'shape':hdr.get('shape'),'member_size':z.getinfo(nm).file_size})
            else:
                arr.append({'name':nm,'npy':False,'member_size':z.getinfo(nm).file_size,'head':b[:16].hex()})
        out['npz'][rel]={'count':len(names),'members':arr}
    if rel.endswith('.dic'):
        d=open(p,'rb').read(512)
        out['mecab'][rel]={'head_hex':d[:64].hex(),'head_ascii':''.join(chr(c) if 32<=c<127 else '.' for c in d[:64])}
    if rel.endswith('.fst'):
        d=open(p,'rb').read(64)
        out['fst'].append({'rel':rel,'head_hex':d[:48].hex()})
    if not rel.endswith(('.rknn','.npz','.fst','.dic')):
        try:
            d=open(p,'rb').read(600)
            txt=d.decode('utf-8')
            printable=sum(1 for c in txt if c in '\n\r\t' or 32<=ord(c)<127 or ord(c)>0x4e00)
            if os.path.getsize(p)<=100000 and printable > len(txt)*0.9:
                lines=txt.splitlines()
                out['text'][rel]={'lines_total_approx':None,'head':lines[:8]}
        except Exception:
            pass
print(json.dumps(out, ensure_ascii=False))