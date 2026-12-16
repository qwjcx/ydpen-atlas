#!/usr/bin/env python3
# decode_samples.py - validate localdict .dat format on 4 sample files.
# Raw sample binaries are Tier-0 (not shipped); pass their directory via env L6_07_SAMPLES.
# Output: out/samples.json (derived facts only, no full dictionary contents).
import os, sys, json, struct, zlib, re, collections

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
OUT = os.path.join(BASE, 'out')
SAMPLES = os.environ.get('L6_07_SAMPLES', os.path.join(BASE, 'raw', 'samples'))
FILES = ['dictpen-charV2-patchV2.dat', 'dictpen-ancientwordV2-patchV2.dat',
         'dictpen-phoneme-guideV2.dat', 'dictpen-spellV2.dat']

def xd(b):
    return bytes(x ^ ((i * 7) % 0x8897 & 0xff) for i, x in enumerate(b))

def dec(b, off, clen):
    x = xd(b[off:off + clen])
    do = zlib.decompressobj()
    d = do.decompress(x)
    return d, do.eof, len(x) - len(do.unused_data)

def parse_header(b):
    a, bid = struct.unpack_from('<QQ', b, 0)
    nl = b[16]
    nm = b[17:17 + nl].decode('utf-8')
    o = 17 + nl
    c, D = struct.unpack_from('<QQ', b, o)
    e, f = struct.unpack_from('<II', b, o + 16)
    o2 = o + 24
    cfg = b[o2:o2 + f].decode('latin1')
    o3 = o2 + f
    mm = re.match(r'index1Size=(\d+)&configInfo=\$configInfo\$_(\d+)$', cfg)
    return {'magic': a, 'dict_id': bid, 'title': nm, 'const_c': hex(c), 'D': D, 'const_e': e,
            'cfg_len': f, 'index1Size': int(mm.group(1)), 'cfg_ms': int(mm.group(2)), 'o3': o3}

def parse_index1(b, H):
    o3 = H['o3']; end = o3 + H['index1Size']; p = o3
    n1 = struct.unpack_from('<I', b, p)[0]; p += 4
    q = b.index(9, p); cfg_info = b[p:q].decode('ascii'); p = q + 1
    recs = []
    for k in range(n1):
        v = struct.unpack_from('<5I', b, p); p += 20
        if p < end:
            qt = b.index(9, p); w = b[p:qt].decode('utf-8', 'replace'); p = qt + 1
        else:
            w = None
        recs.append({'v': list(v), 'headword': w})
    return n1, cfg_info, recs, p, end

def parse_index2(x2):
    q = x2.index(9)
    prefix = x2[:q].decode('ascii')
    p = q + 1
    items = []; tail = None
    while p + 4 <= len(x2):
        val = struct.unpack_from('>I', x2, p)[0]; p += 4
        if p < len(x2):
            qt = x2.find(b'\t', p)
            if qt < 0:
                tail = val; break
            items.append({'offset': val, 'word': x2[p:qt].decode('utf-8', 'replace')}); p = qt + 1
        else:
            tail = val
    return prefix, items, tail

def parse_records(x):
    p = 0; recs = []; hdr_len = {}
    while p < len(x):
        p0 = p; b0 = x[p]
        if b0 < 0x40:
            L = b0; p += 1; hl = 1
        else:
            L = ((b0 - 0x40) << 8) | x[p + 1]; p += 2; hl = 2
        body = x[p:p + L]; p += L
        obj = json.loads(body.decode('utf-8'))
        recs.append({'offset': p0, 'len': L, 'obj': obj}); hdr_len[p0] = hl
    return recs

out = {'samples': {}, 'schema': {}}
top_keys = collections.Counter(); detail_keys = collections.Counter(); meaning_keys = collections.Counter()
phonics_keys = collections.Counter(); guide_keys = collections.Counter()
for fn in FILES:
    path = os.path.join(SAMPLES, fn)
    if not os.path.isfile(path):
        print('MISSING sample', fn); continue
    b = open(path, 'rb').read()
    H = parse_header(b)
    n1, cfg_info, recs, p_after, end = parse_index1(b, H)
    e = {'bytes': len(b), 'header': {k: H[k] for k in ('magic','dict_id','title','const_c','D','const_e','cfg_len','index1Size','cfg_ms')},
         'cfg_info_str': cfg_info, 'n1': n1, 'index1_parsed_bytes_end': p_after, 'index1_end': end,
         'headwords': [r['headword'] for r in recs if r['headword'] is not None],
         'headwordless_last': recs[-1]['headword'] is None,
         'sum_count_field': sum(r['v'][1] for r in recs), 'D_matches_sum_count': sum(r['v'][1] for r in recs) == H['D'],
         'blocks': [], 'errors': []}
    for k, r in enumerate(recs):
        i2off, cnt, i2len, doff, dlen = r['v']
        if k + 1 < len(recs):
            nxt = recs[k + 1]['v']
            if i2off + i2len != nxt[0] or doff + dlen != nxt[3]: e['errors'].append(['adjacency', k])
        else:
            if doff + dlen != len(b): e['errors'].append(['last_end', k, doff + dlen, len(b)])
        x2, eof2, used2 = dec(b, i2off, i2len)
        x3, eof3, used3 = dec(b, doff, dlen)
        if not eof2 or used2 != i2len: e['errors'].append(['i2_zlib', k, eof2, used2, i2len])
        if not eof3 or used3 != dlen: e['errors'].append(['data_zlib', k, eof3, used3, dlen])
        pref, items, tail = parse_index2(x2)
        jrecs = parse_records(x3)
        offs = [it['offset'] for it in items]
        starts = [jr['offset'] for jr in jrecs]
        aligned = len(jrecs) == cnt and offs == starts[:cnt - 1]
        if not aligned: e['errors'].append(['align', k, len(items), len(jrecs), cnt, offs[:3], starts[:3]])
        for jr in jrecs:
            o = jr['obj']
            if isinstance(o, dict):
                top_keys.update(o.keys())
                if 'details' in o and isinstance(o['details'], list):
                    for d in o['details']:
                        if isinstance(d, dict):
                            detail_keys.update(d.keys())
                            for m in d.get('meanings', []) or []:
                                if isinstance(m, dict): meaning_keys.update(m.keys())
                if 'phonics' in o and isinstance(o['phonics'], list):
                    for p in o['phonics']:
                        if isinstance(p, dict): phonics_keys.update(p.keys())
                if 'guideVoice' in o: guide_keys.update(o.keys())
        if k < 2 or k == len(recs) - 1:
            e['blocks'].append({
                'k': k, 'v': r['v'], 'headword': r['headword'], 'i2_dec_bytes': len(x2),
                'i2_words': len(items), 'i2_tail_offset': tail, 'data_dec_bytes': len(x3),
                'json_records': len(jrecs), 'aligned': aligned,
                'first_words': [it['word'] for it in items[:4]],
                'data_tail_offset_matches_last_record': (tail == starts[-1] if starts else None),
                'sample_record_keys': [list(jr['obj'].keys()) if isinstance(jr['obj'], dict) else type(jr['obj']).__name__ for jr in jrecs[:3]],
                'last_record_start': starts[-1] if starts else None,
            })
    out['samples'][fn] = e
    print(fn, 'n1', n1, 'blocks', len(recs), 'sum', e['sum_count_field'], 'D', H['D'], 'errors', e['errors'][:3])

out['schema'] = {
    'top_level_json_keys': dict(top_keys), 'details_item_keys': dict(detail_keys),
    'meaning_item_keys': dict(meaning_keys), 'phonics_item_keys': dict(phonics_keys),
    'guide_keys': dict(guide_keys),
    'framing': '1 byte length if <0x40; else 0x40|((len>>8)&0x3f) followed by len&0xff',
    'index2_offset_endian': 'big-endian u32; offsets equal data-block record header starts; tail u32 = last record start',
}
json.dump(out, open(os.path.join(OUT, 'samples.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('schema top', dict(top_keys))
print('schema details', dict(detail_keys))
print('schema phonics', dict(phonics_keys))
print('schema guide', dict(guide_keys))
