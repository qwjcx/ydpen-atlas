import json,re,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
vr=re.compile(r'[A-Za-z0-9_./-]*\.vue')
sr=re.compile(r'data-v-[0-9a-f]{8}')
ir=re.compile(r'images/[0-9a-f]{32}\.png')
out={}
for fn,v in d.items():
    blob='\n'.join(v['ascii'])
    vues=sorted(set(vr.findall(blob)))
    scopes=sorted(set(sr.findall(blob)))
    imgs=sorted(set(ir.findall(blob)))
    out[fn.rsplit('.',1)[0]]=dict(vue=vues,scope=scopes,img=imgs)
    if vues or scopes or imgs:
        print('%-40s vue=%s scope=%s img=%s' % (fn[:-7], vues, scopes, imgs))
json.dump(out, open(sys.argv[2],'w',encoding='utf-8'), ensure_ascii=False, indent=1)