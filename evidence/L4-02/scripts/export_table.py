import json, collections, sys
pref='evidence/L4-02/raw/libjsapi_export'
rows=[l.rstrip('\n').split('\t') for l in open(pref+'_dynsym.tsv',encoding='utf-8') if not l.startswith('idx')]
dem=[l.rstrip('\n') for l in open(pref+'_demangled.txt',encoding='utf-8')]
named=[r for r in rows if r[6]]
items=[]
for r,d in zip(named,dem):
    if r[3]=='UND': continue
    mangled=r[6]
    if not mangled.startswith('_Z'): cat='A_c_entry_or_global'
    elif 'Proxy::' in d or 'Proxy<' in d: cat='B_proxy_class'
    elif 'JQFunctionTemplate' in d or 'JQObjectTemplate' in d or 'JQSignal' in d: cat='C_jq_template'
    else: cat='D_other_cpp'
    items.append((cat,r[1],r[2],r[3],r[4],r[5],d,mangled))
items.sort(key=lambda x:(x[0],x[6]))
with open(pref+'_exports_defined.tsv','w',encoding='utf-8',newline='\n') as f:
    f.write('category\tbind\ttype\tshndx\tvalue\tsize\tdemangled\tmangled\n')
    for it in items: f.write('\t'.join(it)+'\n')
c=collections.Counter(x[0] for x in items)
summary=dict(defined_named=len(items), by_category=dict(c), dynsym_total=len(rows), named=len(named), undef_named=sum(1 for r in named if r[3]=='UND'))
json.dump(summary,open(pref+'_exports_summary.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(json.dumps(summary,ensure_ascii=False,indent=1))
print('--- C-style entries ---')
for it in items:
    if it[0]=='A_c_entry_or_global': print(it[6], it[2], it[5])
