ROOTFS_X="$ROOTFS_X"; export ROOTFS_X
python3 - <<'PYEOF'
import os,re,sys,json
sys.stdout.reconfigure(encoding='utf-8')
R=os.environ.get('ROOTFS_X','')
out={}
for f in ('etc/passwd','etc/shadow'):
    p=os.path.join(R,f)
    if not os.path.exists(p): out[f]='absent'; continue
    try: t=open(p,encoding='utf-8',errors='replace').read().splitlines()
    except Exception as e: out[f]={'bytes':os.path.getsize(p),'readable':False,'error':type(e).__name__}; continue
    root=[l for l in t if l.startswith('root:')]
    rec={'lines':len(t),'bytes':os.path.getsize(p),'readable':True,'root_present':bool(root)}
    if root:
        fld=root[0].split(':')[1]
        rec['root_field_len']=len(fld); rec['root_field_prefix_type']=('$5$' if fld.startswith('$5$') else ('locked' if fld.startswith(('*','!')) else 'other')); rec['root_field_has_dollar']=('$' in fld)
    out[f]=rec
p=os.path.join(R,'usr/bin/adbd_auth.sh')
if os.path.exists(p):
    t=open(p,encoding='utf-8',errors='replace').read()
    toks=[m.group(0) for m in re.finditer(r'[0-9a-fA-F]{32,}', t)]
    out['adbd_auth.sh']={'bytes':os.path.getsize(p),'hex32_token_count':sum(1 for x in toks if len(x)==32),'hex_token_lengths':sorted(set(len(x) for x in toks))}
else: out['adbd_auth.sh']='absent'
print(json.dumps(out,ensure_ascii=False))
PYEOF