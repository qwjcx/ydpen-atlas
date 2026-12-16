import os, json, hashlib, zipfile, collections, sys, re
ROOT = sys.argv[1] if len(sys.argv) > 1 else 'rootfs_x'
amrs = []
for base in ['etc/miniapp/resources/presetpkgs', 'oem/secondary/etc/miniapp/resources/presetpkgs']:
    d = os.path.join(ROOT, base)
    if os.path.isdir(d):
        for n in sorted(os.listdir(d)):
            if n.endswith('.amr'):
                amrs.append((base, n))
def ext_of(name):
    b = name.rsplit('/',1)[-1]
    return b.rsplit('.',1)[-1] if '.' in b else '(none)'
def md5f(path):
    h = hashlib.md5()
    with open(path,'rb') as f:
        for chunk in iter(lambda: f.read(1<<20), b''): h.update(chunk)
    return h.hexdigest()
def sha256f(path):
    h = hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda: f.read(1<<20), b''): h.update(chunk)
    return h.hexdigest()
out = {'root': 'rootfs_x', 'amr_count': len(amrs), 'apps': []}
for base, n in amrs:
    p = os.path.join(ROOT, base, n)
    appid_file = n[:-4]
    rec = {'rel': base + '/' + n, 'appid_file': appid_file, 'file_size': os.path.getsize(p), 'sha256': sha256f(p)}
    try:
        z = zipfile.ZipFile(p)
    except Exception as e:
        rec['zip_error'] = repr(e); out['apps'].append(rec); continue
    infos = z.infolist()
    names = z.namelist()
    rec['zip'] = {
        'members': len(infos),
        'comment_len': len(z.comment),
        'dup_names': len(names) - len(set(names)),
        'name_exts': dict(collections.Counter(ext_of(x) for x in names).most_common()),
        'compression_types': sorted(set(i.compress_type for i in infos)),
        'create_system': sorted(set(i.create_system for i in infos)),
        'flag_bits': sorted(set(i.flag_bits for i in infos)),
        'zip64': any(i.file_size > 0xFFFFFFFF or i.compress_size > 0xFFFFFFFF or i.header_offset > 0xFFFFFFFF for i in infos),
        'dates': sorted(set('%04d-%02d-%02d' % i.date_time[:3] for i in infos))[:3],
        'has_manifest': 'manifest.json' in names,
        'has_backslash': any('\\' in x for x in names),
        'abs_or_dotdot': [x for x in names if x.startswith('/') or '..' in x.split('/')][:5],
    }
    rec['zip']['name_topdirs'] = dict(collections.Counter((x.split('/')[0] if '/' in x else '(root)') for x in names).most_common(12))
    try:
        bad = z.testzip()
        rec['zip']['testzip_bad'] = bad
    except Exception as e:
        rec['zip']['testzip_error'] = repr(e)
    if 'manifest.json' not in names:
        out['apps'].append(rec); continue
    mraw = z.read('manifest.json')
    rec['manifest'] = {'len': len(mraw), 'sha256': hashlib.sha256(mraw).hexdigest()}
    try:
        m = json.loads(mraw.decode('utf-8'))
    except Exception as e:
        rec['manifest']['json_error'] = repr(e); out['apps'].append(rec); continue
    rec['manifest']['keys'] = list(m.keys())
    rec['manifest']['appid'] = m.get('appid'); rec['manifest']['appName'] = m.get('appName'); rec['manifest']['version'] = m.get('version'); rec['manifest']['icon'] = m.get('icon'); rec['manifest']['quickjs'] = m.get('quickjs'); rec['manifest']['meta'] = m.get('meta')
    rec['manifest']['appid_match_file'] = (m.get('appid') == appid_file)
    props = m.get('props') or {}
    ad = props.get('addDesktop') if isinstance(props, dict) else None
    rec['manifest']['props_keys'] = sorted(props.keys()) if isinstance(props, dict) else None
    rec['manifest']['addDesktop'] = ({'keys': len(ad), 'true': sorted(k for k,v in ad.items() if v is True), 'false': len([k for k,v in ad.items() if v is False])} if isinstance(ad, dict) else ad)
    rec['manifest']['icons'] = props.get('Icons') if isinstance(props, dict) else None
    cert = m.get('cert')
    if not isinstance(cert, dict):
        rec['cert_error'] = type(cert).__name__; out['apps'].append(rec); continue
    rec['cert'] = {
        'count': len(cert),
        'size_sum': sum(v.get('size',0) for v in cert.values() if isinstance(v,dict)),
        'exts': dict(collections.Counter(ext_of(k) for k in cert).most_common()),
        'topdirs': dict(collections.Counter((k.split('/')[0] if '/' in k else '(root)') for k in cert).most_common(10)),
        'entry_keysets': sorted(set(tuple(sorted(v.keys())) for v in cert.values() if isinstance(v,dict))),
        'md5_wellformed': sum(1 for v in cert.values() if isinstance(v,dict) and isinstance(v.get('md5'),str) and re.fullmatch('[0-9a-f]{32}', v['md5'] or '')),
        'size_int': sum(1 for v in cert.values() if isinstance(v,dict) and isinstance(v.get('size'),int)),
        'paths_with_arm64': [k for k in cert if 'arm64' in k][:10],
        'non_js_png_so': [k for k in cert if ext_of(k) not in ('bin','png','so')][:10],
    }
    nset = set(names)
    missing = [k for k in cert if k not in nset]
    extra = [x for x in names if x not in cert and x != 'manifest.json']
    rec['coverage'] = {'cert_paths_missing_in_zip': missing[:20], 'cert_missing_count': len(missing), 'zip_members_not_in_cert': extra[:20], 'zip_extra_count': len(extra)}
    mism_size = []; mism_md5 = []; mism_missing = []
    for k,v in cert.items():
        if k not in nset:
            mism_missing.append(k); continue
        data = z.read(k)
        if len(data) != v.get('size'): mism_size.append(k)
        if hashlib.md5(data).hexdigest() != v.get('md5'): mism_md5.append(k)
    rec['verify'] = {'size_mismatch_count': len(mism_size), 'md5_mismatch_count': len(mism_md5), 'ok_count': len(cert)-len(mism_size)-len(mism_md5)-len(set(mism_missing)), 'size_mismatch_sample': mism_size[:5], 'md5_mismatch_sample': mism_md5[:5]}
    if appid_file == '8001735023580768':
        rec['cert_entries_full'] = cert
    out['apps'].append(rec)
    z.close()
print(json.dumps(out, ensure_ascii=True))