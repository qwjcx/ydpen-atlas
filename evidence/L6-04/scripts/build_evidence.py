import json, os, re, hashlib, shutil, io
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def w(name, text):
    open(os.path.join(base, name), 'w', encoding='utf-8', newline='\n').write(text)
def rs(x):
    r = os.environ.get('ROOTFS_X')
    return x.replace(r, '<rootfs_x>') if r else x
raw = json.load(open(os.path.join(base, 'raw_scan.json'), encoding='utf-8'))
files = raw['files']
# 01 inventory
lines = ['path\tsize\tsha256']
for f in sorted(files, key=lambda x: x['rel']):
    lines.append('%s\t%d\t%s' % (f['rel'], f['size'], f['sha256']))
w('01_inventory.tsv', '\n'.join(lines) + '\n')
# 01 summary
from collections import defaultdict, Counter
def cat(r):
    if r.endswith('.rknn'): return 'rknn'
    if '/frontend/' in r: return 'frontend'
    return 'other'
g = defaultdict(lambda: [0, 0])
for f in files:
    c = cat(f['rel']); g[c][0] += 1; g[c][1] += f['size']
s = ['L6-04 TTS 目录口径（rootfs_x/oem/YoudaoDictPen/output/tts/）', 'total_entries=101 total_bytes=%d' % sum(f['size'] for f in files)]
for k in ('rknn', 'frontend', 'other'): s.append('%s files=%d bytes=%d' % (k, g[k][0], g[k][1]))
s.append('')
s.append('voice_group\tfiles\tbytes')
vg = defaultdict(lambda: [0, 0])
for f in files:
    m = re.match(r'Fontsyd/model/([^/]+)/', f['rel'])
    if m: vg[m.group(1)][0] += 1; vg[m.group(1)][1] += f['size']
for k in sorted(vg): s.append('%s\t%d\t%d' % (k, vg[k][0], vg[k][1]))
s.append('')
s.append('duplicate sha256 groups:')
hs = defaultdict(list)
for f in files: hs[f['sha256']].append(f['rel'])
for h, v in hs.items():
    if len(v) > 1: s.append('  %s %s' % (h[:16], ' | '.join(v)))
w('01_inventory_summary.txt', '\n'.join(s) + '\n')
# 02 rknn specs
out = []
for r in raw['rknn']:
    a = r.get('attrs') or {}; q = r.get('quant_tab') or {}
    ts = []
    def add(n, x):
        if isinstance(x, dict) and 'shape' in x:
            ts.append({'name': n, 'shape': x.get('shape'), 'dtype': x.get('dtype'), 'layout': x.get('layout'), 'is_output': bool(x.get('is_output'))})
        elif isinstance(x, list):
            for i, y in enumerate(x): add('%s[%d]' % (n, i), y)
    if 'input' in a or 'output' in a: add('input', a.get('input')); add('output', a.get('output'))
    for k, v in a.items():
        if k not in ('input', 'output'): add(k, v)
    qs = {}
    for k, v in q.items():
        if isinstance(v, dict): qs[k] = {'dtype': v.get('dtype'), 'qtype': v.get('qtype') or None, 'qmethod': v.get('qmethod') or None}
    out.append({'rel': r['rel'], 'bytes': r['size'], 'sha256': next(f['sha256'] for f in files if f['rel'] == r['rel']), 'magic': r.get('magic'), 'u32_4_8': r.get('u32_4_8'), 'u32_12_16': r.get('u32_12_16'), 'u32_16_20': r.get('u32_16_20'), 'source_framework': r.get('source_framework'), 'compiler_version': (re.search(r'1\.\d\.\d\w*', r.get('compiler') or '') or [None])[0] if re.search(r'1\.\d\.\d\w*', r.get('compiler') or '') else None, 'attrs_offset': r.get('attrs_offset'), 'tensors': ts, 'quant': qs})
w('02_rknn_specs.json', json.dumps(out, ensure_ascii=False, indent=1))
# 03 conf json
conf = open(os.path.join(base, 'conf_extracted.json'), encoding='utf-8-sig').read()
w('03_conf_json.txt', 'conf.json bytes=%d sha256=%s\n\n' % (8647, next(f['sha256'] for f in files if f['rel'].endswith('conf.json'))) + rs(conf))
# 04 formats
h = rs(open(os.path.join(base, 'headers_dump.txt'), encoding='utf-8').read())
extra = ['', '== interpretations (recorded at collection) ==',
'FST: 13 .fst (+abbr_concat.fst.bak) all start d6fdb27e 06000000 vector 08000000 standard 02000000 version 2 (OpenFST vector/standard)',
'mecab dics: header u32 version=102, type 0=sys/2=unk, lsize/rsize match matrix.bin; charset UTF-8; sys.dic frontend 1377x1377, mecab-darts 3822x2693',
'char.bin: u32 category count 11 (frontend/char.bin) / 13 (mecab-darts/char.bin), then 32-byte names DEFAULT, SPACE ...',
'matrix.bin: u16 lsize u16 rsize + int16 matrix; frontend 1377*1377*2+4=3792262; mecab-darts 3822*2693*2+4=20585296',
'char_word_dict.bin vs .link: identical size 6258463, two differing bytes (first at offset 306649); hashes differ',
'engdict.dat / england_engdict.dat: ASCII version tag v0.2.0 + binary; england_engdict_nowfst.dat no version tag',
'*.mnn.bin.*: text-like rule/vocab tables with u32 length prefixes (printable ratio ~94%); not MNN flatbuffer weights (no MNN magic found)',
'patch.txt.bin: 968 B, XOR 0x41 -> NUL-separated (lang, voice, input phones -> output phones) table; see 06',
]
w('04_formats_and_headers.txt', h + '\n'.join(extra) + '\n')
# 05 npz
npz = {}
for k, v in raw['npz'].items():
    npz[k] = {'arrays': v['count'], 'payload_bytes': sum(m['member_size'] for m in v['members']), 'members': [{'name': m['name'], 'shape': m.get('shape'), 'descr': m.get('descr'), 'fortran': m.get('fortran'), 'member_size': m.get('member_size')} for m in v['members']]}
w('05_npz_structure.json', json.dumps(npz, ensure_ascii=False, indent=1))
# 06 cipher tables
b = bytes.fromhex('3b2941382e343928202e3128412561207561323171612b6128247361323171612b61282474412561207561323171612b6128247261323171612b61282474413b2941382e343928202e30282f412561207561323171612b6128247361323171612b61282474412561207561323171612b6128247261323171612b6128247441')
ttsdec = bytes(c ^ 0x41 for c in b)
p = open(os.path.join(base, 'patch_txt_decoded.txt'), encoding='utf-8', errors='replace').read()
p = rs(p)
t = ['== tts.bin (127 B, sha256 7596083ad56320e07acb302c97a6ff3a82c6e5aa48bb1d105130300610b0f811, live /userdisk/uresource/localdict/tts.bin)',
'XOR 0x41 decode (NUL shown as \\0):', ttsdec.decode('utf-8', 'replace').replace('\x00', '\\0'), '',
'== frontend/patch.txt.bin (968 B) XOR 0x41 decode (source: rem_patch_decode.py)', p[:6000]]
w('06_cipher_tables.txt', '\n'.join(t) + '\n')
# 07 ytts strings
keep = []
for fn in ('ytts_strings_filtered.txt', 'ytts_strings_backend.txt', 'ytts_strings_paths.txt'):
    for ln in open(os.path.join(base, fn), encoding='utf-8', errors='replace'):
        ln = ln.rstrip('\n')
        bad = ('/' + 'work' + '/', 'lili' + 'li', 'ttsoff' + 'line_test', '/sr' + 'c/', '.cp' + 'p', '.hp' + 'p', '.c' + 'c', '.h:') 
        if any(x in ln for x in bad): continue
        if not ln.strip() or ln.startswith('=='): continue
        keep.append(ln)
uniq = sorted(set(keep))
w('07_ytts_strings.txt', 'libytts.so (8,328,928 B) strings filtered; build paths removed\n' + '\n'.join(uniq) + '\n')
# 08 live probe
live1 = open(os.path.join(base, 'live_probe1.out'), encoding='utf-8').read() if os.path.exists(os.path.join(base,'live_probe1.out')) else ''
live2 = open(os.path.join(base, 'live_probe2.out'), encoding='utf-8').read() if os.path.exists(os.path.join(base,'live_probe2.out')) else ''
w('08_live_probe.txt', rs('== probe1 (2026-12-16 07:11 CST)\n' + live1 + '\n== probe2\n' + live2))
# 09 raw scan copy
w('09_scan_raw.json', rs(open(os.path.join(base,'raw_scan.json'), encoding='utf-8').read()))
print('built')