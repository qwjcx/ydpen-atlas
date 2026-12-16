#!/usr/bin/env python3
# X-04 repo manifest.xml summary (read-only). Usage: python3 repo_manifest_scan.py <rootfs_dir> -> JSON on stdout
import os, sys, re, json, hashlib, collections
root = sys.argv[1]
p = os.path.join(root, 'manifest.xml')
raw = open(p, 'rb').read()
m = raw.decode('utf-8', 'replace')
def attr(tag, name):
    mm = re.search(r'\b' + name + r'="([^"]*)"', tag)
    return mm.group(1) if mm else ''
projects = re.findall(r'<project\b[^>]*>', m)
cats = collections.Counter(); upstream = collections.Counter(); app_sub = collections.Counter()
revs = collections.Counter(); rev_len = collections.Counter()
rows = []
for t in projects:
    name = attr(t, 'name'); path_attr = attr(t, 'path'); rev = attr(t, 'revision'); up = attr(t, 'upstream')
    cat = name.split('/')[0] if '/' in name else name
    cats[cat] += 1
    upstream[up or '(none)'] += 1
    rev_len[str(len(rev))] += 1; revs[rev] += 1
    if path_attr.startswith('app/'):
        app_sub['/'.join(path_attr.split('/')[:2])] += 1
    rows.append({'name': name, 'upstream': up, 'rev_prefix': rev[:12], 'has_path_attr': bool(path_attr)})
dups = [{'rev_prefix': k[:12], 'projects': [r['name'] for r in rows if r['rev_prefix'] == k[:12]]} for k, v in revs.items() if v > 1 and k]
samples = []
want = ['App/yd-miniapp', 'App/yd-gui-core', 'App/yd-dictpen-thirdparty-sdk']
samples = [r for r in rows if r['name'] in want]
for pre in ('RK3562-SDK/kernel', 'RK3562-SDK/u-boot', 'RK3562-SDK/buildroot', 'RK3562-SDK/rkbin', 'RK3562-SDK/external/rknpu2', 'RK3562-SDK/external/mpp', 'RK3562-SDK/prebuilts/gcc-arm-10.3-2021.07-x86_64-aarch64-none-linux-gnu', 'services/youdao-ota-manager', 'services/youdao-yd-update-engine', 'RK3562-SDK/app/lvgl_demo', 'RK3566-SDK/externals/Yd_tools'):
    samples += [r for r in rows if r['name'] == pre]
remotes = []
for t in re.findall(r'<remote\b[^>]*>', m):
    fetch = attr(t, 'fetch')
    remotes.append({'name': attr(t, 'name'), 'fetch_kind': 'relative-dot' if fetch == '.' else 'host-redacted'})
defaults = [{'remote': attr(t, 'remote'), 'sync_j': attr(t, 'sync-j')} for t in re.findall(r'<default\b[^>]*>', m)]
out = {
  'file': 'manifest.xml', 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
  'projects_total': len(projects),
  'projects_by_name_prefix': dict(cats.most_common()),
  'app_path_subtrees': dict(app_sub.most_common()),
  'upstream_hist': dict(upstream.most_common()),
  'revision': {'len40': rev_len.get('40', 0), 'distinct': len([k for k in revs if k]), 'duplicates': dups},
  'path_attr_present': sum(1 for r in rows if r['has_path_attr']),
  'remotes': remotes, 'defaults': defaults,
  'tag_counts': {tag: len(re.findall(r'<' + tag + r'\b', m)) for tag in ('extend-project', 'remove-project', 'include', 'project')},
  'samples': samples,
}
print(json.dumps(out, ensure_ascii=False, indent=1))
