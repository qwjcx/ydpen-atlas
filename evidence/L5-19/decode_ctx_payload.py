import sys, os, json, base64
HERE=sys.argv[1]
raw=open(os.path.join(HERE,'srv_ctx_payload.b64'),'rb').read().replace(b'\r',b'').replace(b'\n',b'')
p=json.loads(base64.b64decode(raw).decode('utf-8'))
json.dump(p, open(os.path.join(HERE,'so_path_context.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
os.remove(os.path.join(HERE,'srv_ctx_payload.b64'))
for k,v in p.items():
    print('=====',k,len(v))
    for item in v:
        print('##', item['off'], item['s'])
        print('   ', ' | '.join(item['ctx'])[:900])