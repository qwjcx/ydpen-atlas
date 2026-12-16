#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_installed.py - 对比笔上只读探针 pen_probe.txt 与预设 .amr 的 manifest/cert.
不访问网络；输入为同目录 pen_probe.txt 与（__file__ 上溯的）vault 原始 amr。输出 installed_compare.json."""
import os, re, json, zipfile, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
AMR = os.environ.get('L525_AMR') or os.path.normpath(os.path.join(HERE, '..', '..', '..', 'vault_evidence_raw', 'L5-25', '8001736586947101.amr'))
PROBE = os.path.join(HERE, 'pen_probe.txt')
OUT = os.path.join(HERE, 'installed_compare.json')

txt = open(PROBE, encoding='utf-8', errors='replace').read()
m = re.search(r'== installed md5 list ==\r?\n(.*?)\r?\n== jsapi_dump ==', txt, re.S)
lines = [l.strip() for l in m.group(1).splitlines() if l.strip()] if m else []
inst = {}
for l in lines:
    mm = re.match(r'^([0-9a-f]{32})\s+(\./.*)$', l)
    if mm:
        inst[mm.group(2)[2:]] = mm.group(1)

z = zipfile.ZipFile(AMR)
mf = json.loads(z.read('manifest.json'))
cert = mf.get('cert', {})
matched = []; mismatched = []; missing = []
for k, v in cert.items():
    if k not in inst: missing.append(k)
    elif inst[k] == v.get('md5'): matched.append(k)
    else: mismatched.append({'path': k, 'cert_md5': v.get('md5'), 'installed_md5': inst[k], 'cert_size': v.get('size')})
extra = sorted(set(inst) - set(cert))

# installed key-file sha256 lines produced by pen_probe.sh: "<name> size=N sha256=<hex> md5=<hex>"
key = {}
for name in ('manifest.json', 'app.js.bin', 'app_icon.png', 'index.js.bin'):
    mm = re.search(re.escape(name) + r' size=(\d+) sha256=([0-9a-f]{64}) md5=([0-9a-f]{32})', txt)
    if not mm: continue
    preset = hashlib.sha256(z.read(name)).hexdigest()
    key[name] = {'installed_size': int(mm.group(1)), 'installed_sha256': mm.group(2), 'installed_md5': mm.group(3),
                 'preset_sha256': preset, 'preset_size': z.getinfo(name).file_size, 'sha256_equal': preset == mm.group(2)}
# libs listed on disk
libs = []
for l in txt.splitlines():
    mm = re.search(r'(/userdisk/.*?/a/libs/\S+\.so)\s*$', l.strip())
    if mm: libs.append(os.path.basename(mm.group(1)))
out = {
    'source_probe': 'pen_probe.txt',
    'probe_date': (re.search(r'== date ==\r?\n([^\r\n]+)', txt) or [None, ''])[1].strip() if re.search(r'== date ==', txt) else '',
    'cert_entries': len(cert),
    'installed_listed_files': len(inst),
    'matched': len(matched), 'mismatched': mismatched, 'missing_in_installed': missing, 'extra_installed': extra,
    'installed_libs': libs,
    'key_files': key,
    'jsapi_dump': re.findall(r'dump file=\S+ size=(\d+) sha256=([0-9a-f]{64})', txt),
    'process_maps': re.findall(r'PROC (\d+) (\S+) maps_hits=(\d+)', txt),
}
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in out.items() if k not in ('matched',)}, ensure_ascii=False)[:2000])
