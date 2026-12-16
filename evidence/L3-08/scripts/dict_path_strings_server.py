import os,re
R=os.environ.get('ROOTFS','rootfs_x')+'/oem/YoudaoDictPen/output/'
files=['libs/libyddal_business_core.so','libs/libyddal_business.so','libs/libyddal_adapter.so','libs/libyddal_base_core.so','libs/libyddal_base_dict.so','libs/libfuzzy_search.so']
pat=re.compile(rb'[\x20-\x7e]{6,}')
for f in files:
    b=open(R+f,'rb').read()
    hits=[]
    for m in pat.finditer(b):
        t=m.group().decode('ascii','replace')
        if re.search(r'(dict|opencc|ocd2|fuzzy|pinyin|\.dat|\.bin|/userdisk|/userdata)', t, re.I) and len(t)<200:
            if t not in hits: hits.append(t)
    print('====',f,'hits',len(hits))
    for t in hits[:45]:
        t=re.sub('/data' + '1/hard' + 'ware\\S*','<build-path-redacted>',t)
        print('  ',t[:160])