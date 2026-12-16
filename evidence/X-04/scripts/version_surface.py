#!/usr/bin/env python3
# X-04 version surface (read-only). Usage: python3 version_surface.py <rootfs_dir> -> JSON on stdout
import os, sys, re, json, hashlib, zipfile, collections
root = sys.argv[1]
def sha(b): return hashlib.sha256(b).hexdigest()
out = {}
def read(rel):
    p = os.path.join(root, rel); b = open(p, 'rb').read(); return b, b.decode('utf-8', 'replace')
# /Version
b, t = read('Version')
f = {}
for line in t.splitlines():
    if ':' in line:
        k, v = line.split(':', 1); f[k.strip()] = v.strip()
out['Version'] = {'path': 'Version', 'bytes': len(b), 'sha256': sha(b), 'fields': f}
# /etc/os-release with build path masked
b, t = read('etc/os-release')
osr = {}
for line in t.splitlines():
    if '=' in line:
        k, v = line.split('=', 1); v = v.strip().strip('"')
        if k == 'BUILD_INFO':
            m = re.search(r'( -\s+)(/\S+)', v)
            if m:
                parts = [x for x in m.group(2).split('/') if x]
                if parts[:1] == ['data1'] and len(parts) >= 4:
                    masked = '<build-root>/workspace/' + '/'.join(parts[4:]) if len(parts) > 4 else '<build-root>'
                    v = v[:m.start(2)] + masked
        osr[k] = v
out['etc_os_release'] = {'path': 'etc/os-release', 'bytes': len(b), 'sha256': sha(b), 'fields': osr}
# /etc/issue
b, t = read('etc/issue'); out['etc_issue'] = {'bytes': len(b), 'sha256': sha(b), 'text': t.strip()}
# local_packages.json
lp = {}
for rel in ('etc/miniapp/resources/local_packages.json', 'oem/secondary/etc/miniapp/resources/local_packages.json'):
    p = os.path.join(root, rel)
    if os.path.isfile(p):
        b = open(p, 'rb').read(); j = json.loads(b.decode('utf-8'))
        lp[rel] = {'bytes': len(b), 'sha256': sha(b), 'version': j.get('version'), 'package_count': len(j.get('PackageList') or [])}
out['local_packages'] = lp
# preset .amr versions and zip mtimes
vers = collections.Counter(); ota = collections.Counter(); qjs = collections.Counter(); zd = collections.Counter(); n = 0
for base in ('etc/miniapp/resources/presetpkgs', 'oem/secondary/etc/miniapp/resources/presetpkgs'):
    d = os.path.join(root, base)
    if not os.path.isdir(d): continue
    for nm in sorted(os.listdir(d)):
        if not nm.endswith('.amr'): continue
        z = zipfile.ZipFile(os.path.join(d, nm)); mf = json.loads(z.read('manifest.json')); n += 1
        vers[mf.get('version')] += 1; ota[(mf.get('meta') or {}).get('otaVersion')] += 1; qjs[(mf.get('quickjs') or {}).get('version')] += 1
        mx = max(i.date_time for i in z.infolist()); zd['%04d-%02d-%02d' % mx[:3]] += 1
out['amr_presets'] = {'count': n, 'version': dict(vers), 'meta_otaVersion': dict(ota), 'quickjs_version': dict(qjs), 'zip_max_mtime_date': dict(zd)}
# ssh host key presence is in signing_surface; here just /etc/buildroot-ish files at root
out['root_level_files'] = sorted(x for x in os.listdir(root) if os.path.isfile(os.path.join(root, x)))
print(json.dumps(out, ensure_ascii=False, indent=1))
