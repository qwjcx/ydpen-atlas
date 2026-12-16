import os,re
root='.'
print('=== libs containing YCcCameraModule / CameraUtils ===')
hits=[]
for base in ['usr/lib','usr/bin','oem','etc']:
    for dp,dn,fn in os.walk(base):
        for f in fn:
            p=os.path.join(dp,f)
            if not (f.endswith('.so') or '.so.' in f or f in ('hal-camera','hal-ccamera')): continue
            try: d=open(p,'rb').read()
            except: continue
            if b'YCcCameraModule' in d or b'YCameraUtils' in d: hits.append(p)
print('\n'.join(sorted(hits)[:30]))
print('=== hal-camera strings ===')
for b in ['usr/bin/hal-camera','usr/bin/hal-ccamera']:
    d=open(b,'rb').read()
    ss=set(m.group().decode(errors='ignore') for m in re.finditer(rb'[ -~]{4,}', d))
    cam=[s for s in ss if re.search(r'video|isp|cif|camera|csi|gc05|dw9714|subdev|media', s, re.I)]
    print('--',b,len(d),'bytes; strings',len(ss),'cam-like',len(cam))
    for s in sorted(cam)[:60]: print('  ',s[:150])