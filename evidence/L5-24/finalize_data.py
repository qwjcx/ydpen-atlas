import json,sys,os,re
d=json.load(open(sys.argv[1],encoding='utf-8'))
new={}
for p,r in d.items():
    name=p.split(chr(92))[-1]
    r['path']='evidence/pilot/8001735023580768/b/libs/'+name
    new[name]=r
json.dump(new, open(sys.argv[1],'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('elf_report keys', list(new.keys()))
# ui strings from scrubbed atoms
a=json.load(open(sys.argv[2],encoding='utf-8'))
ui={k:v['wide'] for k,v in a.items() if v['wide']}
json.dump(ui, open(sys.argv[3],'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('UI modules',len(ui),'wide atoms',sum(len(v) for v in ui.values()))
# totals
print('atoms_total',sum(v['atom_count'] for v in a.values()),'wide_total',sum(len(v['wide']) for v in a.values()))