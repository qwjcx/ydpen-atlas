import sys, os, json, base64
HERE=sys.argv[1]
raw=open(os.path.join(HERE,'srv_str_payload.b64'),'rb').read().replace(b'\r',b'').replace(b'\n',b'')
p=json.loads(base64.b64decode(raw).decode('utf-8'))
json.dump(p, open(os.path.join(HERE,'so_strings_probe.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
os.remove(os.path.join(HERE,'srv_str_payload.b64'))
for k,v in p.items():
    print('=====', k, 'urls', len(v['urls']), 'paths', len(v['paths']), 'key', v['key_total'])
    print('URLS:', v['urls'])
    print('PATHS:'); [print('  ', x) for x in v['paths'][:120]]
