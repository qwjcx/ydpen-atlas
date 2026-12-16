#!/usr/bin/env python3
import sys, os, json, hashlib, zipfile, re
root = sys.argv[1]
dirs = [os.path.join(root, 'etc/miniapp/resources/presetpkgs'), os.path.join(root, 'oem/secondary/etc/miniapp/resources/presetpkgs')]
perm_re = re.compile(r'(?i)(perm|allow|white|grant|auth|role|sign|acl|scope|privilege)')
files = []
for d in dirs:
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if f.endswith('.amr'):
                files.append(os.path.join(d, f))
top_counts = {}
prop_counts = {}
perm_hits = []
manifests = 0
for p in files:
    with zipfile.ZipFile(p) as z:
        names = z.namelist()
        if 'manifest.json' not in names:
            continue
        m = json.loads(z.read('manifest.json').decode('utf-8'))
        manifests += 1
        for k in m.keys():
            top_counts[k] = top_counts.get(k, 0) + 1
            if perm_re.search(k):
                perm_hits.append({'appid': os.path.basename(p)[:-4], 'where': 'top', 'key': k})
        props = m.get('props') or {}
        for k in props.keys():
            prop_counts[k] = prop_counts.get(k, 0) + 1
            if perm_re.search(k):
                perm_hits.append({'appid': os.path.basename(p)[:-4], 'where': 'props', 'key': k})
        for sec in ('meta',):
            for k in (m.get(sec) or {}).keys():
                if perm_re.search(k):
                    perm_hits.append({'appid': os.path.basename(p)[:-4], 'where': sec, 'key': k})
out = {
  'scope': '39 preset .amr manifests (rootfs_x)',
  'amr_files': len(files),
  'manifests_parsed': manifests,
  'top_level_keys': dict(sorted(top_counts.items())),
  'props_keys': dict(sorted(prop_counts.items())),
  'permission_like_keys_hits': perm_hits,
  'permissions_top_key_present': top_counts.get('permissions', 0),
  'signature_like_top_keys_present': {k: top_counts[k] for k in top_counts if re.search(r'(?i)(sign|sig|pubkey|key)', k)},
}
print(json.dumps(out, ensure_ascii=False, indent=1))
