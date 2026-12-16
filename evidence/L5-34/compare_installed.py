#!/usr/bin/env python3
"""Compare preset unpacked tree against installed md5 list captured by device_probe2.
Usage: python3 compare_installed.py <unpacked_dir> <device_probe.txt> <device_probe2.txt> [out_dir]
Outputs device_diff.json (no absolute paths).
"""
import os, sys, re, hashlib, json, collections

APPDIR, PROBE1, PROBE2 = sys.argv[1], sys.argv[2], sys.argv[3]
OUT = sys.argv[4] if len(sys.argv) > 4 else os.path.dirname(os.path.abspath(__file__))

def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()

pre = {}
for root, ds, fs in os.walk(APPDIR):
    for f in fs:
        p = os.path.join(root, f)
        rel = os.path.relpath(p, APPDIR).replace(os.sep, '/')
        pre[rel] = {'md5': md5(p), 'bytes': os.path.getsize(p)}

inst = {}
for line in open(PROBE2, encoding='utf-8', errors='replace'):
    mm = re.match(r'^([0-9a-f]{32})  \./(.+)$', line.strip())
    if mm:
        inst[mm.group(2)] = mm.group(1)

p1 = open(PROBE1, encoding='utf-8', errors='replace').read()
ver = re.search(r'"version":\s*"([^"]+)"', p1)
name = re.search(r'"appName":\s*"([^"]+)"', p1)
man_md5 = re.search(r'^([0-9a-f]{32})\s+.*?/manifest\.json$', p1, re.M)
slot_files = re.search(r'^files=(\d+)$', p1, re.M)
slot_js = re.search(r'^jsbin=(\d+)$', p1, re.M)
slot_so = re.search(r'^so=(\d+)$', p1, re.M)
slot_img = re.search(r'^img=(\d+)$', p1, re.M)

common = sorted(set(pre) & set(inst))
same = [k for k in common if pre[k]['md5'] == inst[k]]
diff = [k for k in common if pre[k]['md5'] != inst[k]]
onlyp = sorted(set(pre) - set(inst)); onlyi = sorted(set(inst) - set(pre))
so_sizes = {}
for mm in re.finditer(r'^\S+\s+\d+\s+\S+\s+\S+\s+(\d+)\s+\S+\s+\S+\s+\S+\s+.*?/(lib[A-Za-z0-9_]+_\d+\.so)\s*$', p1, re.M):
    so_sizes[mm.group(2)] = int(mm.group(1))
renamed = []
for k in onlyp:
    if k.startswith('libs/arm64-orange/') and k.endswith('.so'):
        b = os.path.basename(k)
        cand = [x for x in onlyi if x.startswith('libs/') and x.endswith(b.replace('.so', '') + '_1699251389.so')]
        if cand:
            renamed.append({'preset': k, 'installed': cand[0], 'preset_md5': pre[k]['md5'], 'installed_md5': inst[cand[0]],
                            'preset_bytes': pre[k]['bytes'], 'installed_bytes': so_sizes.get(os.path.basename(cand[0])), 'probe_so_sizes': so_sizes})
paired_p = {r['preset'] for r in renamed}; paired_i = {r['installed'] for r in renamed}
res = {
    'preset_version': json.load(open(os.path.join(APPDIR, 'manifest.json'), encoding='utf-8')).get('version'),
    'installed_probe_version': ver.group(1) if ver else None,
    'installed_probe_appName': name.group(1) if name else None,
    'installed_probe_manifest_md5': man_md5.group(1) if man_md5 else None,
    'probe_slot_counts': {'files': int(slot_files.group(1)) if slot_files else None, 'jsbin': int(slot_js.group(1)) if slot_js else None,
                          'so': int(slot_so.group(1)) if slot_so else None, 'img_paths_images': int(slot_img.group(1)) if slot_img else None},
    'preset_files': len(pre), 'installed_md5_lines': len(inst),
    'same_path_same_md5': len(same), 'same_path_diff_md5': len(diff),
    'diff_files': [{'path': k, 'preset_md5': pre[k]['md5'], 'installed_md5': inst[k], 'preset_bytes': pre[k]['bytes']} for k in diff],
    'only_preset': onlyp, 'only_installed': onlyi,
    'renamed_so_pairs': renamed,
    'renamed_so_md5_equal': [r['preset_md5'] == r['installed_md5'] for r in renamed],
    'unpaired_only_preset': [x for x in onlyp if x not in paired_p],
    'unpaired_only_installed': [x for x in onlyi if x not in paired_i],
    'diff_ext_counts': dict(collections.Counter(os.path.splitext(k)[1] for k in diff)),
}
json.dump(res, open(os.path.join(OUT, 'device_diff.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK preset=%d installed=%d same=%d diff=%d renamed_so=%d' % (len(pre), len(inst), len(same), len(diff), len(renamed)))
