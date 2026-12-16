import sys, os, json, hashlib, zipfile, ast, struct
base = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ROOTFS_X', 'rootfs_x')
rel = 'oem/YoudaoDictPen/output/nmt/llmModel'
d = os.path.join(base, rel)
def sha(p):
    h = hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda: f.read(1<<20), b''):
            h.update(b)
    return h.hexdigest()
out = {}
files = []
for n in sorted(os.listdir(d)):
    p = os.path.join(d, n)
    st = os.stat(p)
    files.append({'name': n, 'size': st.st_size, 'sha256': sha(p)})
out['files'] = files
out['cfg'] = open(os.path.join(d,'model.cfg'),'rb').read().decode('utf-8','replace')
# tokenizer
tp = os.path.join(d,'tokenizer.txt')
raw = open(tp,'rb').read()
out['tokenizer'] = {'size': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'newline_bytes': raw.count(b'\n'), 'crlf': raw.count(b'\r\n'), 'starts_with_bom': raw[:3] == b'\xef\xbb\xbf', 'first_bytes_hex': raw[:64].hex()}
txt = raw.decode('utf-8','replace')
lines = txt.split('\n')
out['tokenizer']['lines_split_n'] = len(lines)
out['tokenizer']['first_lines'] = lines[:8]
out['tokenizer']['last_lines'] = lines[-5:]
# classify numeric lines
num = 0; nonnum = 0; multiline = 0
for ln in lines:
    if ln == '': continue
    parts = ln.split(' ')
    if all(p.lstrip('-').isdigit() for p in parts if p != ''): num += 1
    else: nonnum += 1
out['tokenizer']['numeric_lines'] = num
out['tokenizer']['nonnumeric_lines'] = nonnum
# npz
zp = os.path.join(d,'model.npz')
zf = zipfile.ZipFile(zp)
entries = []
tot_bytes = 0; tot_elems = 0; tot_uncomp = 0
dtype_bytes = {}
for zi in zf.infolist():
    with zf.open(zi) as f:
        magic = f.read(6)
        ver = f.read(2)
        hl = struct.unpack('<H', f.read(2))[0]
        hdr = f.read(hl).decode('latin1')
        d = ast.literal_eval(hdr.strip())
        if ver[0] == 1:
            pre = 10 + hl
        else:
            hl2 = struct.unpack('<I', f.read(4))[0]
            hdr = f.read(hl2).decode('latin1'); d = ast.literal_eval(hdr.strip()); pre = 12 + hl2
    shape = d['shape']; dt = d['descr']
    import re as _re
    _m = _re.match(r'([<>=|])([a-zA-Z])(\d+)', str(dt))
    itemsize = int(_m.group(3)) if _m else 1
    elems = 1
    for s in shape: elems *= int(s)
    nb = elems * itemsize
    tot_elems += elems; tot_bytes += nb; tot_uncomp += zi.file_size
    dtype_bytes[str(dt)] = dtype_bytes.get(str(dt), 0) + elems
    entries.append({'name': zi.filename, 'shape': list(shape), 'dtype': str(dt), 'fortran': d.get('fortran_order'), 'elems': elems, 'nbytes': nb, 'zip_compressed': zi.compress_size, 'zip_uncompressed': zi.file_size, 'header_off': pre, 'expected_zip_uncomp': pre + nb, 'crc': '%08x' % zi.CRC})
out['npz'] = {'zip_comment': zf.comment.decode('latin1'), 'entry_count': len(entries), 'total_elems': tot_elems, 'total_array_bytes': tot_bytes, 'total_zip_uncompressed': tot_uncomp, 'sum_elems_by_dtype': dtype_bytes, 'entries': entries}
json.dump(out, open('/tmp/l6_01_probe.json','w'))
print(json.dumps({'files': out['files'], 'cfg': out['cfg'], 'tokenizer': out['tokenizer'], 'npz_summary': {k:v for k,v in out['npz'].items() if k!='entries'}}, ensure_ascii=False, indent=1))
print('--- entries(first 40) ---')
for e in entries[:40]: print(json.dumps(e))
print('... total entries', len(entries))