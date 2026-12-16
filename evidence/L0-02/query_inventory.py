import json, re, os
inv=json.load(open(os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'inventory.json')), encoding='utf-8'))
print(type(inv), (list(inv.keys()) if isinstance(inv,dict) else len(inv)))
items = inv if isinstance(inv,list) else inv.get('entries') or inv.get('items') or inv.get('files')
if items is None:
    for k,v in inv.items():
        if isinstance(v,list): print('list key',k,len(v)); items=v; break
print('n items', len(items)); print(items[0] if items else None)
pat=re.compile(r'(fstab|mount|blocklink|S21mount|S10async|misc|emmc|slot|update|ota|recovery|uboot|trust|erofs)', re.I)
hits=[x for x in items if pat.search(x.get('p','')) and not x.get('p','').startswith(('oem/YoudaoDictPen/output/ocr','usr/lib/'))]
print('hits', len(hits))
for x in hits[:120]: print(x.get('p'), x.get('t'), x.get('s'))