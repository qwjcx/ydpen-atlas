import json, re, hashlib, collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', '..', 'dump', 'manifests.txt')
txt = open(src, 'rb').read()
parts = re.split(rb'=====APPID:([0-9]+)=====\s*', txt)
segs = {parts[i].decode(): parts[i+1].strip() for i in range(1, len(parts), 2)}
d = json.load(open(os.path.join(HERE, 'amr_scan.json'), encoding='utf-8-sig'))
amr = {x['appid_file']: x for x in d['apps']}
out = {'dump_segments': len(segs), 'amr_count': len(amr)}
overlap = sorted(set(segs) & set(amr))
out['overlap'] = len(overlap)
ident = []; diff = []
for aid in overlap:
    b = segs[aid]; m = json.loads(b); x = amr[aid]
    if hashlib.sha256(b).hexdigest() == x['manifest']['sha256']:
        ident.append(aid); continue
    diff.append({'appid': aid, 'appName': m.get('appName'), 'dump_version': m.get('version'), 'amr_version': x['manifest']['version'], 'dump_cert': len(m.get('cert', {})), 'amr_cert': x['cert']['count'], 'dump_bytes': len(b), 'amr_bytes': x['manifest']['len']})
out['byte_identical'] = len(ident)
out['differing'] = diff
out['dump_only'] = [{'appid': aid, 'appName': json.loads(segs[aid]).get('appName'), 'version': json.loads(segs[aid]).get('version'), 'cert': len(json.loads(segs[aid]).get('cert', {}))} for aid in sorted(set(segs) - set(amr))]
out['amr_only'] = [{'appid': aid, 'appName': amr[aid]['manifest']['appName'], 'version': amr[aid]['manifest']['version'], 'cert': amr[aid]['cert']['count']} for aid in sorted(set(amr) - set(segs))]
m = json.loads(segs['8001788800000012']); c = m.get('cert', {})
out['control_app_8001788800000012'] = {'appName': m.get('appName'), 'version': m.get('version'), 'keys': list(m.keys()), 'cert_count': len(c), 'cert_exts': dict(collections.Counter(k.rsplit('.', 1)[-1] if '.' in k else '(none)' for k in c)), 'has_icon': 'icon' in m, 'has_meta': 'meta' in m, 'has_props': 'props' in m, 'sensitive_note': 'cert 含 .key/.crt 条目；文件名与内容不收录'}
with open(os.path.join(HERE, 'dump_vs_amr.json'), 'w', encoding='utf-8') as f: json.dump(out, f, ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ['dump_segments','overlap','byte_identical']}, ensure_ascii=False)); print('diff', [(x['appid'], x['dump_version'], x['amr_version'], x['dump_cert'], x['amr_cert']) for x in diff]); print('dump_only', [x['appid'] for x in out['dump_only']]); print('amr_only', [x['appid'] for x in out['amr_only']]); print('ctrl', out['control_app_8001788800000012']['cert_count'], out['control_app_8001788800000012']['cert_exts'])
