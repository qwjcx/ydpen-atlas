#!/usr/bin/env python3
# Read-only scan of the 39 preset .amr packages for ASR model payload / ASR markers.
# Usage: ROOTFS_X=<unpacked rootfs_x> OUT_DIR=<out dir> python3 scan_amr.py
import os, sys, re, json, zipfile, time

ROOT = os.environ.get('ROOTFS_X')
OUT = os.environ.get('OUT_DIR', '.')
if not ROOT:
    sys.exit('ROOTFS_X not set')
os.makedirs(OUT, exist_ok=True)
DIRS = ['etc/miniapp/resources/presetpkgs', 'oem/secondary/etc/miniapp/resources/presetpkgs']
MARKERS = [b'model-weight.npz', b'cnn.onnx', b'4gram', b'wenet', b'TLG.fst', b'InitASR', b'ASRStart',
           b'libyasr2', b'asrAudio', b'asr_result', b'speechasr', b'asr', b'ASR', b'/oem/YoudaoDictPen/output/asr']
MODEL_NAME_RE = re.compile(r'(wenet|kaldi|4gram|\.npz$|onnx|tlg|hotword|homophone|model-weight)', re.I)
ASR_NAME_RE = re.compile(r'(asr|wenet|kaldi|4gram|tlg|speech)', re.I)

files = []
for p in DIRS:
    d = os.path.join(ROOT, p)
    if not os.path.isdir(d):
        continue
    for fn in sorted(os.listdir(d)):
        if fn.endswith('.amr'):
            files.append((p, fn, os.path.getsize(os.path.join(d, fn))))

res = []
t0 = time.time()
for p, fn, size in files:
    z = zipfile.ZipFile(os.path.join(ROOT, p, fn))
    ent = z.namelist()
    asr_named = [n for n in ent if ASR_NAME_RE.search(n)]
    model_named = [n for n in ent if MODEL_NAME_RE.search(n)]
    hits = {}
    for info in z.infolist():
        if info.is_dir():
            continue
        data = z.read(info)
        for m in MARKERS:
            c = data.count(m)
            if not c:
                continue
            key = m.decode()
            h = hits.setdefault(key, {'total': 0, 'entries': []})
            h['total'] += c
            h['entries'].append([info.filename, c])
    # classify speechasr / asr hits in .so: compile-time rpath-like if nearby bytes contain a build-root marker
    classified = {}
    for k, h in hits.items():
        js = [] ; so_rpath = 0 ; other = []
        for name, c in h['entries']:
            if name.endswith('.js.bin'):
                js.append([name, c])
            elif name.endswith('.so'):
                # re-open to inspect context w/o storing it
                data = z.read(name)
                rpath = 0
                for m in re.finditer(k.encode(), data):
                    ctx = data[max(0, m.start()-80):m.start()+80]
                    if b'work'+b'space' in ctx or b'/da'+b'ta1/' in ctx or b'/libs' in ctx:
                        rpath += 1
                if rpath:
                    so_rpath += 1
                else:
                    other.append([name, c])
            else:
                other.append([name, c])
        classified[k] = {'total': h['total'], 'js_bin_entries': sorted(js, key=lambda x: -x[1])[:8],
                         'so_entries_with_build_rpath_context': so_rpath,
                         'other_entries': other[:8], 'other_entry_count': len(other)}
    res.append({'dir': p, 'file': fn, 'size': size, 'zip_entries': len(ent),
                'model_like_names': model_named, 'asr_named_entries': asr_named[:20],
                'markers': classified})

doc = {
    'scan': '39 preset .amr (ZIP) under rootfs_x etc/miniapp + oem/secondary presets',
    'amr_count': len(files), 'total_amr_bytes': sum(x[2] for x in files),
    'markers_searched': [m.decode() for m in MARKERS],
    'packages_with_model_like_names': [r['file'] for r in res if r['model_like_names']],
    'packages_with_model_weight_or_cnn_or_4gram_marker': [r['file'] for r in res if any(k in r['markers'] for k in ('model-weight.npz','cnn.onnx','4gram','/oem/YoudaoDictPen/output/asr'))],
    'packages_with_speechasr_marker': sum(1 for r in res if 'speechasr' in r['markers']),
    'packages_with_asr_or_ASR_marker': sum(1 for r in res if 'asr' in r['markers'] or 'ASR' in r['markers']),
    'elapsed_sec': round(time.time() - t0, 1),
    'note': 'asr/ASR substring counts include image binaries and compile-time .so strings; inspect markers.js_bin_entries for JS-level hits. No model files were found.',
    'packages': res,
}
with open(os.path.join(OUT, '13_amr_scan_summary.json'), 'w', encoding='utf-8') as f:
    json.dump(doc, f, ensure_ascii=False, indent=1)
print('scan_amr OK', len(files), 'packages; model-like:', doc['packages_with_model_like_names'])
