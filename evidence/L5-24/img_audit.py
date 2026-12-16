import json,sys,os,glob
d=json.load(open(sys.argv[1],encoding='utf-8'))
for k,v in d.items():
    if k.startswith('network') or k.startswith('index-fc') or k.startswith('PageBack'):
        print(k, 'vue=',v['vue'],'scope=',v['scope'],'img#=',len(v['img']))
imgs=set(); per={}
for k,v in d.items():
    if v['img']: per[k]=len(v['img'])
    imgs.update(os.path.basename(x) for x in v['img'])
bdir=sys.argv[2]
ondisk={os.path.basename(p) for p in glob.glob(os.path.join(bdir,'images','*.png'))}
print('REF images unique', len(imgs), 'ONDISK', len(ondisk))
print('MISSING on disk:', sorted(imgs - ondisk))
print('UNREFERENCED on disk:', sorted(ondisk - imgs))
print('modules with img refs:', len(per), per)
json.dump({'referenced':sorted(imgs),'per_module':per}, open(sys.argv[3],'w',encoding='utf-8'), ensure_ascii=False, indent=1)