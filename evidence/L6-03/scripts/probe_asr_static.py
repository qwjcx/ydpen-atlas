#!/usr/bin/env python3
# Read-only static probe for L6-03 ASR model data (run on server against rootfs_x).
# Usage: ROOTFS_X=<unpacked rootfs_x> OUT_DIR=<out dir> python3 probe_asr_static.py
import os, sys, json, struct, hashlib, zipfile, ast, array, collections

ROOT = os.environ.get('ROOTFS_X')
OUT = os.environ.get('OUT_DIR', '.')
if not ROOT:
    sys.exit('ROOTFS_X not set')
ASR = os.path.join(ROOT, 'oem/YoudaoDictPen/output/asr')
os.makedirs(OUT, exist_ok=True)

def w(name, text):
    with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f:
        f.write(text)

def hexdump(data, n=128):
    lines = []
    for off in range(0, min(len(data), n), 16):
        chunk = data[off:off+16]
        hx = ' '.join('%02x' % b for b in chunk)
        tx = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
        lines.append('%08x  %-47s  %s' % (off, hx, tx))
    return '\n'.join(lines)

files = {
    '4gram': 'cn6en4_common6_dictpen2_aladdin2_prune_0_00000001_pc_quantize_20220623.4gram.bin',
    'onnx': 'cnn.onnx',
    'npz': 'model-weight.npz',
    'conf': 'conf.json',
    'words': 'words.txt',
    'ncnn_bin': 'cnnblock/model.model',
    'ncnn_param': 'cnnblock/model.param',
}
raw = {k: open(os.path.join(ASR, v), 'rb').read() for k, v in files.items()}

# ---- 02 conf.json (verbatim, no secrets in this file) ----
w('02_conf.json', raw['conf'].decode('utf-8'))
conf = json.loads(raw['conf'].decode('utf-8'))

# ---- 03 speechasr.json redacted ----
sp = os.path.join(ROOT, 'oem/YoudaoDictPen/output/configs/speechasr/speechasr.json')
sp_obj = json.loads(open(sp, encoding='utf-8').read())
w('03_speechasr_redacted.txt', 'source: oem/YoudaoDictPen/output/configs/speechasr/speechasr.json\nkeys: ' + ', '.join(sp_obj.keys()) + '\nvalues: <redacted for all keys>\n')

# ---- 04 headers ----
hd = []
for label in ('4gram', 'onnx', 'npz', 'ncnn_bin'):
    hd.append('=== %s (%s) size=%d sha256=%s ===' % (label, files[label], len(raw[label]), hashlib.sha256(raw[label]).hexdigest()))
    hd.append(hexdump(raw[label], 128))
    hd.append('')
hd.append('=== ncnnblock/model.param (verbatim) ===')
hd.append(raw['ncnn_param'].decode('utf-8'))
w('04_headers.txt', '\n'.join(hd))

# ---- 05 npz structure ----
npz_path = os.path.join(ASR, files['npz'])
z = zipfile.ZipFile(npz_path)
items = []
dtype_hist = collections.Counter()
dtype_bytes = collections.Counter()
shape_hist = collections.Counter()
group = collections.OrderedDict()
scales = []
layers_enc = set(); layers_dec = set()
for info in z.infolist():
    with z.open(info) as f:
        magic = f.read(6); ver = f.read(2)
        hlen = struct.unpack('<H', f.read(2))[0] if ver[0] == 1 else struct.unpack('<I', f.read(4))[0]
        d = ast.literal_eval(f.read(hlen).decode('latin1'))
    nm = info.filename
    items.append({'name': nm, 'size': info.file_size, 'dtype': d['descr'], 'shape': list(d['shape']), 'fortran': bool(d['fortran_order'])})
    dtype_hist[d['descr']] += 1; dtype_bytes[d['descr']] += info.file_size
    shape_hist[str(list(d['shape']))] += 1
    top = nm.split('/')[0]
    g = group.setdefault(top, {'n': 0, 'bytes': 0}); g['n'] += 1; g['bytes'] += info.file_size
    if 'quantscale' in nm:
        try: scales.append(float(nm.rsplit('quantscale_', 1)[1].rsplit('.npy', 1)[0]))
        except Exception: pass
    import re
    m = re.search(r'encoder/layer_(\d+)/', nm)
    if m: layers_enc.add(int(m.group(1)))
    m = re.search(r'decoder/(?:layer_|r2l/layer_)(\d+)/', nm)
    if m: layers_dec.add(int(m.group(1)))
npz = {
    'file': 'oem/YoudaoDictPen/output/asr/model-weight.npz',
    'file_bytes': len(raw['npz']), 'sha256': hashlib.sha256(raw['npz']).hexdigest(),
    'zip_entries': len(items), 'uncompressed_bytes': sum(i.file_size for i in z.infolist()),
    'compress_types': sorted(set(i.compress_type for i in z.infolist())),
    'dtype_hist': dict(dtype_hist), 'dtype_bytes': dict(dtype_bytes),
    'shape_hist': dict(shape_hist), 'groups': group,
    'quantscale_in_name_count': len(scales), 'quantscale_min': min(scales) if scales else None, 'quantscale_max': max(scales) if scales else None,
    'encoder_layer_indices': sorted(layers_enc), 'decoder_layer_indices': sorted(layers_dec),
    'items': items,
}
w('05_npz_structure.json', json.dumps(npz, ensure_ascii=False, indent=1) + '\n')

# ---- 06 onnx graph ----
b = raw['onnx']
def varint(b, i):
    r = 0; s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 0x7f) << s
        if not c & 0x80: break
        s += 7
    return r, i
def fields(b):
    i = 0; out = []
    while i < len(b):
        k, i = varint(b, i); f = k >> 3; wv = k & 7
        if wv == 0: v, i = varint(b, i)
        elif wv == 2:
            l, i = varint(b, i); v = b[i:i+l]; i += l
        elif wv == 5: v = b[i:i+4]; i += 4
        elif wv == 1: v = b[i:i+8]; i += 8
        else: raise ValueError('wire %d' % wv)
        out.append((f, wv, v))
    return out
model = fields(b)
meta = {'ir_version': None, 'producer_name': None, 'producer_version': None, 'opset_import': []}
graph_bytes = None
for f, wv, v in model:
    if f == 1: meta['ir_version'] = v
    elif f == 2: meta['producer_name'] = v.decode('utf-8', 'replace')
    elif f == 3: meta['producer_version'] = v.decode('utf-8', 'replace')
    elif f == 7: graph_bytes = v
    elif f == 8:
        op = {}
        for ff, ww, vv in fields(v):
            if ff == 1: op['domain'] = vv.decode('utf-8', 'replace')
            elif ff == 2: op['version'] = vv
        meta['opset_import'].append(op)
def vi(v):
    d = {'name': '', 'elem_type': None, 'shape': []}
    for f, wv, x in fields(v):
        if f == 1: d['name'] = x.decode('utf-8', 'replace')
        elif f == 2:
            for tf, tw, tv in fields(x):
                if tf == 1:
                    for ef, ew, ev in fields(tv):
                        if ef == 1: d['elem_type'] = ev
                        elif ef == 2:
                            for sf, sw, sv in fields(ev):
                                if sf == 1:
                                    for df, dw, dv in fields(sv):
                                        if df == 1: d['shape'].append(dv)
                                        elif df == 2: d['shape'].append(dv.decode('utf-8', 'replace'))
    return d
def tensor(t):
    d = {'dims': [], 'data_type': 0, 'name': '', 'raw_bytes': 0}
    for f, wv, v in fields(t):
        if f == 1:
            if wv == 0: d['dims'].append(v)
            else:
                i = 0
                while i < len(v): x, i = varint(v, i); d['dims'].append(x)
        elif f == 2: d['data_type'] = v
        elif f == 8: d['name'] = v.decode('utf-8', 'replace')
        elif f == 9: d['raw_bytes'] = len(v)
    return d
graph = {'name': '', 'nodes': [], 'initializers': [], 'inputs': [], 'outputs': [], 'value_info_count': 0}
for f, wv, v in fields(graph_bytes):
    if f == 1:
        n = {'in': [], 'out': [], 'name': '', 'op': '', 'attrs': []}
        for nf, nw, nv in fields(v):
            if nf == 1: n['in'].append(nv.decode('utf-8', 'replace'))
            elif nf == 2: n['out'].append(nv.decode('utf-8', 'replace'))
            elif nf == 3: n['name'] = nv.decode('utf-8', 'replace')
            elif nf == 4: n['op'] = nv.decode('utf-8', 'replace')
            elif nf == 5:
                a = {'name': '', 'ints': [], 'floats': [], 's': ''}
                for af, aw, av in fields(nv):
                    if af == 1: a['name'] = av.decode('utf-8', 'replace')
                    elif af == 2: a['floats'].append(struct.unpack('<f', av)[0])
                    elif af == 3: a['ints'].append(av)
                    elif af == 4: a['s'] = av.decode('utf-8', 'replace')
                    elif af == 7:
                        if aw == 5: a['floats'].append(struct.unpack('<f', av)[0])
                        else:
                            i = 0
                            while i < len(av): x, i = varint(av, i); a['floats'].append(struct.unpack('<f', struct.pack('<I', x))[0])
                    elif af == 8:
                        if aw == 0: a['ints'].append(av)
                        else:
                            i = 0
                            while i < len(av): x, i = varint(av, i); a['ints'].append(x)
                n['attrs'].append(a)
        graph['nodes'].append(n)
    elif f == 2: graph['name'] = v.decode('utf-8', 'replace')
    elif f == 5: graph['initializers'].append(tensor(v))
    elif f == 11: graph['inputs'].append(vi(v))
    elif f == 12: graph['outputs'].append(vi(v))
    elif f == 13: graph['value_info_count'] += 1
onnx_doc = {'file': 'oem/YoudaoDictPen/output/asr/cnn.onnx', 'file_bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest(), 'model': meta, 'graph': graph}
w('06_onnx_graph.json', json.dumps(onnx_doc, ensure_ascii=False, indent=1) + '\n')

# ---- 07 ncnn model ----
m = raw['ncnn_bin']
flags = struct.unpack_from('<I', m, 0)[0]
onnx_inits = {t['name']: t for t in graph['initializers']}
# raw initializer bytes extracted again for comparison
inits_raw = {}
for f, wv, v in fields(graph_bytes):
    if f == 5:
        nm = ''; rw = None
        for tf, tw, tv in fields(v):
            if tf == 8: nm = tv.decode()
            elif tf == 9: rw = tv
        inits_raw[nm] = rw
c0w = len(inits_raw.get('conv.0.weight', b'')); c0b = len(inits_raw.get('conv.0.bias', b'')); c2w = len(inits_raw.get('conv.2.weight', b'')); c2b = len(inits_raw.get('conv.2.bias', b''))
off2 = 4 + c0w + c0b + 4
match = {
    'conv.0.weight@4': m[4:4+c0w] == inits_raw.get('conv.0.weight'),
    'conv.0.bias@4+len(w)': m[4+c0w:4+c0w+c0b] == inits_raw.get('conv.0.bias'),
    'conv.2.weight@%d' % off2: m[off2:off2+c2w] == inits_raw.get('conv.2.weight'),
    'conv.2.bias@%d+len(w)' % off2: m[off2+c2w:off2+c2w+c2b] == inits_raw.get('conv.2.bias'),
}
arr = array.array('f'); arr.frombytes(m[4:4+4*(2304+256+589824+256)])
nz = [abs(x) for x in arr if x != 0.0]
ncnn = {
    'file': 'oem/YoudaoDictPen/output/asr/cnnblock/model.model', 'file_bytes': len(m), 'sha256': hashlib.sha256(m).hexdigest(),
    'flags_u32_le': flags, 'expected_f32_weights': 592640,
    'layout': '4B flags + Conv_0 weight(9216B)+bias(1024B) + 4B padding + Conv_2 weight(2359296B)+bias(1024B)',
    'onnx_initializer_byte_match': match,
    'padding_bytes_between_conv0_and_conv2': m[10244:10248].hex(),
    'f32_count_parsed_from_offset4': len(arr),
    'f32_min': min(arr), 'f32_max': max(arr), 'f32_zero_count': sum(1 for x in arr if x == 0.0),
    'abs_nonzero_min': min(nz), 'abs_nonzero_max': max(nz),
    'total_expected_bytes': 4 + c0w + c0b + 4 + c2w + c2b,
    'unaccounted_bytes': len(m) - (4 + c0w + c0b + 4 + c2w + c2b),
    'param_text': raw['ncnn_param'].decode('utf-8'),
}
w('07_ncnn_model.json', json.dumps(ncnn, ensure_ascii=False, indent=1) + '\n')

# ---- 08 kenlm header ----
g = raw['4gram']
u32 = lambda o: struct.unpack_from('<I', g, o)[0]
u64 = lambda o: struct.unpack_from('<Q', g, o)[0]
f32 = lambda o: struct.unpack_from('<f', g, o)[0]
counts = [u64(0x6c + 8*i) for i in range(4)]
vocab_n = u64(0x90)
run = 0; prev = -1; off = 0x98
while off + 8 <= len(g):
    v = u64(off)
    if v <= prev: break
    prev = v; off += 8; run += 1
kl = []
kl.append('file: oem/YoudaoDictPen/output/asr/' + files['4gram'])
kl.append('size_bytes: %d' % len(g))
kl.append('sha256: %s' % hashlib.sha256(g).hexdigest())
kl.append('magic: %r' % g[:53])
kl.append('magic_ascii: mmap lm http://kheafield.com/code format version 5\\n\\0')
kl.append('observed_u32_words_0x38_0x68: %s' % ', '.join('0x%08x' % u32(o) for o in range(0x38, 0x6c, 4)))
kl.append('observed_f32_0x3c_0x40: %r, %r' % (f32(0x3c), f32(0x40)))
kl.append('u32_at_0x58: %d  (matches 4-gram order; interpretation inferred)' % u32(0x58))
kl.append('u64_counts_at_0x6c[4]: %s' % counts)
kl.append('u64_at_0x90: %d' % vocab_n)
kl.append('strictly_increasing_u64_run_from_0x98: %d (ends at 0x%x); equals u64_at_0x90: %s' % (run, off, run == vocab_n))
kl.append('bytes_after_run_at_0x%x: %s' % (off, g[off:off+64].hex()))
kl.append('note: counts and hash-run semantics are inferred from KenLM format family; not validated by loading the model.')
w('08_kenlm_header.txt', '\n'.join(kl) + '\n')

# ---- 09 words.txt ----
wraw = raw['words']
lines = wraw.decode('utf-8').splitlines()
toks = []; ids = []; bad = 0; maxlen = 0
for ln in lines:
    p = ln.rsplit('\t', 1)
    if len(p) != 2: bad += 1; continue
    toks.append(p[0]); ids.append(int(p[1])); maxlen = max(maxlen, len(p[0].encode('utf-8')))
special = [(t, i) for t, i in zip(toks, ids) if i < 7 or i > 11633 or t.startswith('<') or t.startswith('[')]
wd = []
wd.append('file: oem/YoudaoDictPen/output/asr/words.txt')
wd.append('bytes: %d sha256: %s' % (len(wraw), hashlib.sha256(wraw).hexdigest()))
wd.append('lines: %d bad_lines: %d unique_tokens: %d' % (len(lines), bad, len(set(toks))))
wd.append('ids_sequential_0_to_%d: %s' % (len(ids)-1, ids == list(range(len(ids)))))
wd.append('max_token_utf8_bytes: %d' % maxlen)
wd.append('special_or_boundary_tokens: %s' % special)
wd.append('head_12: %s' % lines[:12])
wd.append('tail_5: %s' % lines[-5:])
w('09_words_txt.txt', '\n'.join(wd) + '\n')
print('probe_asr_static OK ->', OUT)
