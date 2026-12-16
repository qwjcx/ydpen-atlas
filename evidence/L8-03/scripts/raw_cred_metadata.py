#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L8-03 raw-vault credential metadata probe (Tier 0 -> Tier 1 metadata only).

Reads private raw artifacts named by --vault-root (or L8_03_VAULT_ROOT) and emits
ONLY lengths, character classes, offsets and field labels. No credential value,
prefix, suffix, or fingerprint is written to stdout or the output file.
"""
import argparse, json, os, re, zipfile

LABELS = {'appId','appid','appKey','appkey','appSecret','secretKey','keyId','keyid','dictpen_keyid','key_id','STREAM_TTS','accessKey','secret','token','password'}
SAFE_NEIGHBORS = {'dictpen_keyid','originalUserId','uniqueKeys','from=dictpen&yid=','keyid,mysticTime,product,sn,userid'}

def leb128(b, i):
    r = 0; s = 0
    while True:
        c = b[i]; i += 1
        r |= (c & 0x7f) << s
        if not (c & 0x80): break
        s += 7
    return r, i

def parse_atoms(b):
    ver = b[0]; i = 1
    n, i = leb128(b, i)
    out = []
    for _ in range(n):
        h, i = leb128(b, i)
        ln = h >> 1; wide = h & 1
        if wide:
            out.append(b[i:i+ln*2].decode('utf-16le', 'replace')); i += ln*2
        else:
            out.append(b[i:i+ln].decode('utf-8', 'replace')); i += ln
    return {'version': ver, 'count': n, 'atoms': out}

def meta(s):
    return {'len': len(s), 'lower': any(c.islower() for c in s), 'upper': any(c.isupper() for c in s),
            'digit': any(c.isdigit() for c in s), 'non_alnum': any(not c.isalnum() for c in s),
            'at': '@' in s, 'hash': '#' in s,
            'hex': bool(re.fullmatch(r'[0-9a-fA-F]+', s)) and any(c.isdigit() for c in s) and any(c in 'abcdefABCDEF' for c in s)}

def shape(s):
    return (len(s) >= 12 and (
        (re.fullmatch(r'[0-9a-fA-F]+', s) and any(c.isdigit() for c in s) and any(c in 'abcdefABCDEF' for c in s))
        or (any(c.isupper() for c in s) and any(c.islower() for c in s) and any(c.isdigit() for c in s))
        or ('@' in s or '#' in s)))

def strings(b, minlen=4):
    return [(m.start(), m.group().decode('ascii')) for m in re.finditer(rb'[\x20-\x7e]{%d,}' % minlen, b)]

def safe_label(s):
    if s in SAFE_NEIGHBORS: return s
    if 3 <= len(s) <= 30 and not shape(s) and all(32 < ord(c) < 127 for c in s) and not re.search(r'[0-9]{6,}', s):
        return s
    return '<label len=%d>' % len(s)

def atoms_around(atoms, targets, radius=1):
    hits = []
    for i, a in enumerate(atoms):
        if a in targets:
            for off in (-1, 1):
                j = i + off
                if 0 <= j < len(atoms) and atoms[j] not in targets:
                    s = atoms[j]
                    hits.append({'label_idx': i, 'label': a, 'dir': 'prev' if off < 0 else 'next', 'value_meta': meta(s), 'shape': shape(s)})
    return hits

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--vault-root', default=os.environ.get('L8_03_VAULT_ROOT'))
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    if not a.vault_root: ap.error('--vault-root or L8_03_VAULT_ROOT required')
    V = a.vault_root; R = {}

    p = os.path.join(V, 'L5-18', 'raw', 'pkg', 'cut.js.bin')
    if os.path.isfile(p):
        at = parse_atoms(open(p, 'rb').read())
        R['L5-18.cut_atoms'] = {'count': at['count'], 'around': atoms_around(at['atoms'], {'keyId','secretKey','dictpen_keyid','appId','appKey','appSecret'})}
    for name in ('libbusiness_ai_camera.so', 'libjsapi_ai_camera.so'):
        p = os.path.join(V, 'L5-18', 'raw', 'pkg', 'libs', 'arm64-orange', name)
        if not os.path.isfile(p): continue
        b = open(p, 'rb').read(); hits = []
        for off, s in strings(b, 6):
            for m in re.finditer(r'keyid=([^\s&\x00-\x1f]*)', s):
                v = m.group(1); tpl = v in ('%s', '%d')
                hits.append({'offset': hex(off + m.start()), 'value_len': len(v), 'template': tpl, 'value_meta': None if tpl else meta(v)})
        R['L5-18.' + name] = {'keyid_eq_hits': hits}

    p = os.path.join(V, 'L5-23', 'raw', '8001733817189797.amr')
    if os.path.isfile(p):
        z = zipfile.ZipFile(p); names = z.namelist()
        jn = [n for n in names if n.endswith('index-763c07dc.js.bin')]
        if jn:
            at = parse_atoms(z.read(jn[0]))
            R['L5-23.index_763c07dc_atoms'] = {'count': at['count'], 'around': atoms_around(at['atoms'], {'keyId','secretKey','dictpen_keyid','appId'})}
        for name in ('libbusiness_chinese_article.so', 'libjsapi_chinese_article.so'):
            mn = [n for n in names if n.endswith('/' + name) or n == name]
            if not mn: continue
            b = z.read(mn[0]); ss = strings(b, 4); hits = []
            for off, s in ss:
                if re.fullmatch(r'[A-Za-z0-9@#$%^&*!~+_\-]{8,32}', s) and '@' in s and not any(c in s for c in './:'):
                    near = [safe_label(x) for _, x in ss if x != s and x in SAFE_NEIGHBORS][:6]
                    hits.append({'offset': hex(off), 'meta': meta(s), 'near_safe_labels': near})
            R['L5-23.' + name] = {'cred_at_rule_hits': hits}

    p = os.path.join(V, 'L5-25', 'unpacked', 'index.js.bin')
    if os.path.isfile(p):
        at = parse_atoms(open(p, 'rb').read())
        R['L5-25.index_atoms'] = {'count': at['count'], 'around': atoms_around(at['atoms'], {'keyId','secretKey','dictpen_keyid','appId','appKey','appSecret'})}

    for name in ('libbusiness_article.so', 'libjsapi_article.so'):
        p = os.path.join(V, 'L5-29', 'raw', 'pkg', 'libs', 'arm64-orange', name)
        if not os.path.isfile(p): continue
        toks = []
        for off, s in strings(open(p, 'rb').read(), 4):
            if s.startswith('key=') and len(s) > 8:
                toks.append({'kind': 'key= form', 'value_len': len(s)-4, 'total_len': len(s), 'offset': hex(off), 'value_meta': meta(s[4:])})
            elif re.fullmatch(r'[A-Za-z0-9]{16,40}', s) and not re.match(r'^N[A-Za-z0-9_]+E$', s) and sum(c.isdigit() for c in s) >= 2 and sum(c.isupper() for c in s) >= 2 and sum(c.islower() for c in s) >= 3:
                toks.append({'kind': 'standalone high-entropy', 'value_len': len(s), 'offset': hex(off), 'value_meta': meta(s)})
        R['L5-29.' + name] = {'credential_like_tokens': toks}

    for name in ('libbusiness_user_center.so', 'libjsapi_user_center.so'):
        for rootkey, sub, fn in (('preset', ('work','x','libs','arm64-orange'), name), ('installed', ('dev',), name.replace('.so', '_990837814.so'))):
            p = os.path.join(V, 'L5-35', *sub, fn)
            if not os.path.isfile(p): continue
            ss = strings(open(p, 'rb').read(), 4); hits = []
            for off, s in ss:
                if re.fullmatch(r'[A-Za-z0-9@#+$]{10,24}', s) and re.search(r'[A-Z]', s) and re.search(r'[a-z]', s) and re.search(r'\d', s):
                    near = sorted({x for _, x in ss if x in ('dictpen_keyid','from=dictpen&yid=')})[:4]
                    hits.append({'offset': hex(off), 'meta': meta(s), 'near_safe_labels': near})
            R['L5-35.%s.%s' % (rootkey, name)] = {'rule_hits': hits}

    for name in ('libbusiness_history.so', 'libjsapi_history.so'):
        p = os.path.join(V, 'L5-38', 'unpacked', 'libs', 'arm64-orange', name)
        if not os.path.isfile(p): continue
        hits = []
        for off, s in strings(open(p, 'rb').read(), 4):
            rule = (re.fullmatch(r'[A-Za-z0-9@#$%^&*!_\-]{6,40}', s) and re.search(r'[@#$%^&*!]', s)) or re.fullmatch(r'[A-Za-z0-9+/=]{32,}', s)
            if rule:
                hits.append({'offset': hex(off), 'meta': meta(s), 'label_adjacent': False})
        R['L5-38.' + name] = {'looksSecret_hits': len(hits), 'items': hits}
    txt = json.dumps(R, ensure_ascii=False, indent=1)
    if a.out: open(a.out, 'w', encoding='utf-8').write(txt + '\n')
    print(txt)

if __name__ == '__main__':
    main()