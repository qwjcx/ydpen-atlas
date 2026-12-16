import os,re
R=os.environ.get('ROOTFS','rootfs_x')+'/oem/YoudaoDictPen/output/'
for f in ['libs/libyddal_business_core.so','libs/libyddal_base_core.so']:
    b=open(R+f,'rb').read()
    pat=re.compile(rb'[\x20-\x7e]{5,}')
    hits=[]
    for m in pat.finditer(b):
        t=m.group().decode('ascii','replace')
        if t.startswith('_Z') or t.startswith('NSt') or t.startswith('St'): continue
        if re.search(r'(dict|opencc|\.dat|\.bin|\.json|/userdisk|/userdata|youdao|ocr|nmt|translate|fuzzy|pinyin|lookup|lookUp|patch)', t, re.I) and len(t)<220 and t not in hits:
            hits.append(t)
    print('====',f,len(hits))
    for t in hits[:60]:
        t=re.sub('/data' + '1/hard' + 'ware\\S*','<build-path-redacted>',t); print('  ',t[:170])