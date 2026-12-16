import json, hashlib, os
HERE='evidence/L5-19'
out={}
for pname,pfile,ipath,icon in [
    ('libbusiness_littlep.so','preset_business_elf.json','inst_business_elf.json', None),
    ('libjsapi_littlep.so','preset_jsapi_elf.json','inst_jsapi_elf.json', None)]:
    P=json.load(open(os.path.join(HERE,pfile),encoding='utf-8'))
    I=json.load(open(os.path.join(HERE,ipath),encoding='utf-8'))
    Pn=P['dynsym'][1:]; In=I['dynsym'][1:]
    out[pname]={
      'preset': {'size':P['size'],'sha256':P['sha256'],'md5':P['md5'],'dynsym_minus_null':len(Pn),
                 'exported':sum(1 for s in Pn if s['ndx']!=0),'func':sum(1 for s in Pn if s['ndx']!=0 and s['type']==2),
                 'object':sum(1 for s in Pn if s['ndx']!=0 and s['type']==1),'imported':sum(1 for s in Pn if s['ndx']==0),
                 'needed':len(P['needed']),'soname':P['soname'],'rpath':bool(P['rpath']),'runpath':bool(P['runpath']),'sections':len(P['sections'])-1},
      'installed': {'size':I['size'],'sha256':I['sha256'],'md5':I['md5'],'dynsym_minus_null':len(In),
                 'exported':sum(1 for s in In if s['ndx']!=0),'func':sum(1 for s in In if s['ndx']!=0 and s['type']==2),
                 'object':sum(1 for s in In if s['ndx']!=0 and s['type']==1),'imported':sum(1 for s in In if s['ndx']==0),
                 'needed':len(I['needed']),'soname':I['soname'],'rpath':bool(I['rpath']),'runpath':bool(I['runpath']),'sections':len(I['sections'])-1},
      'exported_names_equal': {s['name'].split('@')[0] for s in Pn if s['ndx']!=0 and s['name']} == {s['name'] for s in In if s['ndx']!=0 and s['name']},
      'imported_names_equal': {s['name'].split('@')[0] for s in Pn if s['ndx']==0 and s['name']} == {s['name'] for s in In if s['ndx']==0 and s['name']},
      'needed_sorted_equal': sorted(P['needed'])==sorted(I['needed']),
      'needed_diff': {'only_preset': sorted(set(P['needed'])-set(I['needed'])), 'only_installed': sorted(set(I['needed'])-set(P['needed']))},
      'section_order_diff': {'only_preset': [s for s in P['sections'] if s not in I['sections']], 'only_installed': [s for s in I['sections'] if s not in P['sections']]},
    }
json.dump(out, open(os.path.join(HERE,'installed_vs_preset.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1)[:3000])
