import json, zipfile, hashlib, collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
out = {'note': '自建/改包 .amr 样本的结构对照；仅记录计数与摘要，不记录私钥/证书文件名与内容', 'samples': []}
for p in sys.argv[1:]:
    z = zipfile.ZipFile(p); names = z.namelist(); m = json.loads(z.read('manifest.json').decode('utf-8')); c = m.get('cert') or {}
    rec = {'label': os.path.basename(p), 'appid': m.get('appid'), 'appName': m.get('appName'), 'version': m.get('version'), 'manifest_keys': list(m.keys()), 'icon': m.get('icon'), 'has_meta': 'meta' in m, 'has_props': 'props' in m, 'members': len(names), 'cert_count': len(c), 'cert_exts': dict(collections.Counter(k.rsplit('.',1)[-1] if '.' in k else '(none)' for k in c)), 'cert_missing_in_zip': len([k for k in c if k not in names]), 'zip_not_in_cert': [x for x in names if x not in c and x != 'manifest.json'], 'appid_len': len(str(m.get('appid') or ''))}
    out['samples'].append(rec)
with open(os.path.join(HERE, 'custom_amr_check.json'), 'w', encoding='utf-8') as f: json.dump(out, f, ensure_ascii=False, indent=1)
print(json.dumps([{k: r[k] for k in ['label','appid','version','members','cert_count','cert_exts','cert_missing_in_zip','zip_not_in_cert']} for r in out['samples']], ensure_ascii=False))
