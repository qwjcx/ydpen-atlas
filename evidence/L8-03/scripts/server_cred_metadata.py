#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L8-03 read-only rootfs_x credential metadata probe (Tier 1 output: metadata only).

Requires ROOTFS_X in the environment (path to the unpacked rootfs_x tree).
Reads preset .amr ZIP members and rootfs config files in memory; writes nothing
to the target tree or device. Output contains ONLY lengths, character classes,
offsets, field labels, equality-cluster membership and counts. Credential-like
values, prefixes, suffixes and fingerprints are never printed or written.
"""
import json, os, re, sys, zipfile
sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.environ.get('ROOTFS_X', '')
BASE = os.path.join(ROOT, 'oem/secondary/etc/miniapp/resources/presetpkgs')
LABELS = {'appId','appid','appKey','appkey','appSecret','secretKey','keyId','keyid','dictpen_keyid','key_id','STREAM_TTS','accessKey','secret','token','password','apollo_keyid'}
APPS = {'L5-02':'8001650599023931','L5-03':'8001654057944134','L5-09':'8001667273038889','L5-11':'8001671616562847',
        'L5-14':'8001678699362882','L5-15':'8001679380845889','L5-16':'8001684209830578','L5-18':'8001699004677776',
        'L5-19':'8001707294117702','L5-20':'8001712908385557','L5-21':'8001730445555047','L5-23':'8001733817189797',
        'L5-24':'8001735023580768','L5-25':'8001736586947101','L5-29':'8080212680903142','L5-35':'8080282263329158',
        'L5-38':'8080292157485624'}

def leb(b, i):
    r = 0; s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 0x7f) << s
        if not c & 0x80: break
        s += 7
    return r, i
def atoms(b):
    i = 1; n, i = leb(b, i); out = []
    for _ in range(n):
        h, i = leb(b, i); ln = h >> 1; w = h & 1
        if w: out.append(b[i:i+ln*2].decode('utf-16le', 'replace')); i += ln*2
        else: out.append(b[i:i+ln].decode('utf-8', 'replace')); i += ln
    return out
def strings(b, minlen=4):
    return [(m.start(), m.group().decode('ascii')) for m in re.finditer(rb'[\x20-\x7e]{%d,}' % minlen, b)]
def meta(s):
    return {'len': len(s), 'lower': any(c.islower() for c in s), 'upper': any(c.isupper() for c in s),
            'digit': any(c.isdigit() for c in s), 'non_alnum': any(not c.isalnum() for c in s),
            'at': '@' in s, 'hash': '#' in s, 'slash': '/' in s, 'space': ' ' in s, 'pct': '%' in s, 'eq': '=' in s, 'colon': ':' in s,
            'hex': bool(re.fullmatch(r'[0-9a-fA-F]+', s)) and any(c.isdigit() for c in s) and any(c in 'abcdefABCDEF' for c in s)}
def shape(s):
    return (len(s) >= 12 and ((re.fullmatch(r'[0-9a-fA-F]+', s) and any(c.isdigit() for c in s) and any(c in 'abcdefABCDEF' for c in s))
            or (any(c.isupper() for c in s) and any(c.islower() for c in s) and any(c.isdigit() for c in s))
            or ('@' in s or '#' in s)))
def amr(bucket):
    p = os.path.join(BASE, APPS[bucket] + '.amr')
    return zipfile.ZipFile(p) if os.path.exists(p) else None
def member(z, suffix):
    ns = [n for n in z.namelist() if n.endswith(suffix)]
    return z.read(ns[0]) if ns else None
def cstr(b, off):
    e = b.find(b'\x00', off)
    if e < 0 or e - off > 400: e = min(len(b), off + 400)
    return b[off:e].decode('latin1', 'replace')

CAND = {}
def add(bucket, where, label, s):
    d = CAND.setdefault(s, {'meta': meta(s), 'members': []})
    d['members'].append({'bucket': bucket, 'where': where, 'label': label})
OUT = {}
def rec(bucket, **kw): OUT.setdefault(bucket, []).append(kw)

def scan_js(bucket, z, suffixes):
    for n in z.namelist():
        if not any(n.endswith(x) for x in suffixes): continue
        at = atoms(z.read(n)); hits = []
        for i, a in enumerate(at):
            if a in LABELS:
                for off in (-1, 1):
                    j = i + off
                    if 0 <= j < len(at) and at[j] not in LABELS:
                        v = at[j]; sh = shape(v)
                        hits.append({'label': a, 'label_idx': i, 'dir': 'prev' if off < 0 else 'next', 'value_meta': meta(v), 'cred_shape': sh})
                        if sh and len(v) >= 8: add(bucket, '%s#%d' % (os.path.basename(n), i), a, v)
        rec(bucket, artifact=os.path.basename(n), kind='js_atom_label_adjacent', atom_count=len(at), hits=hits)

def scan_so(bucket, z, suffix, rules):
    for n in [x for x in z.namelist() if x.endswith(suffix)]:
        ss = strings(z.read(n), 4)
        for rn, rule in rules:
            hits = []
            for off, s in ss:
                k = rule(s)
                if k:
                    add(bucket, '%s@%s' % (os.path.basename(n), hex(off)), rn, s)
                    hits.append({'offset': hex(off), 'rule': k, 'meta': meta(s)})
            rec(bucket, artifact=os.path.basename(n), kind='so_rule:' + rn, count=len(hits), hits=hits[:40])

def near_label(bucket, z, suffix, needles, radius=4):
    for n in [x for x in z.namelist() if x.endswith(suffix)]:
        ss = strings(z.read(n), 4); hits = []
        for k, (off, s) in enumerate(ss):
            if not any(nd in s for nd in needles) or len(s) > 90: continue
            for j in range(max(0, k-radius), min(len(ss), k+radius+1)):
                if j == k: continue
                t = ss[j][1]
                if shape(t) or (len(t) >= 8 and meta(t)['non_alnum'] and meta(t)['digit'] and meta(t)['lower']):
                    add(bucket, '%s@rel%+d' % (os.path.basename(n), j-k), 'near:' + needles[0].split('=')[0], t)
                    hits.append({'rel': j-k, 'offset': hex(ss[j][0]), 'meta': meta(t)})
        rec(bucket, artifact=os.path.basename(n), kind='so_near_label', needles=needles, radius=radius, hits=hits[:40])

r_keyeq = lambda s: ('key= literal' if ('key=' in s and len(s) <= 200 and len(s.rsplit('key=', 1)[1]) >= 8 and '%' not in s.rsplit('key=', 1)[1] and re.fullmatch(r'[A-Za-z0-9@#$%^&*!_.\-]+', s.rsplit('key=', 1)[1])) else None)
def r_l529(s):
    if s.startswith('key=') and len(s) > 8: return 'key= form'
    if re.fullmatch(r'[A-Za-z0-9]{16,40}', s) and not re.match(r'^N[A-Za-z0-9_]+E$', s) and sum(c.isdigit() for c in s) >= 2 and sum(c.isupper() for c in s) >= 2 and sum(c.islower() for c in s) >= 3: return 'standalone high-entropy'
    return None
r_l535 = lambda s: ('mixed10-24' if 10 <= len(s) <= 24 and re.fullmatch(r'[A-Za-z0-9@#+$]{10,24}', s) and any(c.isupper() for c in s) and any(c.islower() for c in s) and any(c.isdigit() for c in s) else None)
def r_lookssecret(s):
    if re.fullmatch(r'[A-Za-z0-9@#$%^&*!_\-]{6,40}', s) and re.search(r'[@#$%^&*!]', s): return 'secret-punct'
    if re.fullmatch(r'[A-Za-z0-9+/=]{32,}', s): return 'b64-like32+'
    return None
r_ulds = lambda s: ('ULDS12-40' if 12 <= len(s) <= 40 and re.fullmatch(r'[A-Za-z0-9@#!$%^&*+_.\-]+', s) and sum([any(c.islower() for c in s), any(c.isupper() for c in s), any(c.isdigit() for c in s), any(not c.isalnum() for c in s)]) >= 4 else None)
r_mixed20 = lambda s: ('alnum20+mixed' if re.fullmatch(r'[A-Za-z0-9]+', s) and len(s) >= 20 and any(c.isupper() for c in s) and any(c.islower() for c in s) and any(c.isdigit() for c in s) else None)
r_mixed32 = lambda s: ('alnum32m' if re.fullmatch(r'[A-Za-z0-9]{32}', s) and any(c.isupper() for c in s) and any(c.islower() for c in s) and any(c.isdigit() for c in s) else None)
r_alnum20_48 = lambda s: ('alnum20-48' if re.fullmatch(r'[A-Za-z0-9+/=]{20,48}', s) and any(c.isupper() for c in s) and any(c.islower() for c in s) and any(c.isdigit() for c in s) else None)
r_alnum24_50 = lambda s: ('alnum24-50' if re.fullmatch(r'[A-Za-z0-9]{24,50}', s) and any(c.isalpha() for c in s) else None)
r_at = lambda s: ('at-shape8-40' if 8 <= len(s) <= 40 and re.fullmatch(r'[A-Za-z0-9@#$%^&*!~+_\-]+', s) and ('@' in s or '#' in s) else None)

def appear(bucket, z, suffix, rules): scan_so(bucket, z, suffix, rules)

z = amr('L5-14'); z and scan_js('L5-14', z, ['index.js.bin'])
z = amr('L5-18'); z and (scan_js('L5-18', z, ['cut.js.bin']), scan_so('L5-18', z, 'libbusiness_ai_camera.so', [('keyeq', r_keyeq)]), scan_so('L5-18', z, 'libjsapi_ai_camera.so', [('keyeq', r_keyeq)]))
z = amr('L5-23'); z and (scan_js('L5-23', z, ['index-763c07dc.js.bin']), scan_so('L5-23', z, 'libbusiness_chinese_article.so', [('at', r_at)]), scan_so('L5-23', z, 'libjsapi_chinese_article.so', [('at', r_at), ('mixed20', r_mixed20)]))
z = amr('L5-25'); z and (scan_js('L5-25', z, ['index.js.bin']), scan_so('L5-25', z, 'libbusiness_youdao_openear.so', [('at', r_at), ('mixed20', r_mixed20)]), scan_so('L5-25', z, 'libjsapi_youdao_openear.so', [('at', r_at), ('mixed20', r_mixed20)]))
z = amr('L5-29'); z and (scan_so('L5-29', z, 'libbusiness_article.so', [('l529', r_l529)]), scan_so('L5-29', z, 'libjsapi_article.so', [('l529', r_l529)]))
z = amr('L5-35'); z and (scan_so('L5-35', z, 'libbusiness_user_center.so', [('l535', r_l535)]), scan_so('L5-35', z, 'libjsapi_user_center.so', [('l535', r_l535)]), near_label('L5-35', z, 'libbusiness_user_center.so', ['dictpen_keyid', 'from=dictpen&yid=']))
z = amr('L5-38'); z and (scan_so('L5-38', z, 'libbusiness_history.so', [('looksSecret', r_lookssecret)]), scan_so('L5-38', z, 'libjsapi_history.so', [('looksSecret', r_lookssecret)]), near_label('L5-38', z, 'libbusiness_history.so', ['dictpen_keyid', 'keyid=%s&mysticTime']))
z = amr('L5-02'); z and (near_label('L5-02', z, 'libbusiness_mediaplayer.so', ['mediaIdKey=']), scan_so('L5-02', z, 'libbusiness_mediaplayer.so', [('hex16', lambda x: 'hex16' if len(x) == 16 and re.fullmatch(r'[0-9a-fA-F]+', x) and any(c in 'abcdefABCDEF' for c in x) else None)]))
z = amr('L5-03'); z and (scan_so('L5-03', z, 'libbusiness_reciter.so', [('alnum24-50', r_alnum24_50)]), scan_js('L5-03', z, ['.js.bin']))
z = amr('L5-09'); z and scan_so('L5-09', z, 'libbusiness_clouddisk.so', [('alnum20-48', r_alnum20_48)])
z = amr('L5-11'); z and (scan_so('L5-11', z, 'libbusiness_parentcontrol.so', [('keyeq', r_keyeq)]), scan_so('L5-11', z, 'libjsapi_parentcontrol.so', [('keyeq', r_keyeq)]))
z = amr('L5-15'); z and (scan_js('L5-15', z, ['wordInput.js.bin']), [near_label('L5-15', z, lib, ['package.zip', 'output.json']) for lib in ('libjsapi_dictation.so', 'libbusiness_dictation.so')])
z = amr('L5-16'); z and (scan_so('L5-16', z, 'libbusiness_universal_scan.so', [('ulds', r_ulds)]), scan_so('L5-16', z, 'libjsapi_universal_scan.so', [('ulds', r_ulds)]))
z = amr('L5-19'); z and (scan_js('L5-19', z, ['index-bedd6193.js.bin']), scan_so('L5-19', z, 'libbusiness_littlep.so', [('at', r_at), ('mixed20', r_mixed20)]), near_label('L5-19', z, 'libbusiness_littlep.so', ['dictpen_keyid']))
z = amr('L5-20'); z and (scan_so('L5-20', z, 'libjsapi_hiecho.so', [('mixed32', r_mixed32), ('at', r_at)]), scan_so('L5-20', z, 'libbusiness_hiecho.so', [('mixed32', r_mixed32), ('at', r_at)]), near_label('L5-20', z, 'libbusiness_hiecho.so', ['dictpen_keyid']))
z = amr('L5-21'); z and (scan_so('L5-21', z, 'libbusiness_mathbook.so', [('mixed20', r_mixed20), ('at', r_at), ('keyeq', r_keyeq)]), scan_so('L5-21', z, 'libjsapi_mathbook.so', [('mixed20', r_mixed20), ('at', r_at)]))
z = amr('L5-24'); z and (scan_js('L5-24', z, ['index-e10c9db1.js.bin', 'detailMixin-9250948c.js.bin']), scan_so('L5-24', z, '.so', [('mixed20', r_mixed20), ('at', r_at), ('keyeq', r_keyeq)]))

# clarity: attach cluster ids to candidates that occur in 2+ buckets
clusters = []; singles = 0
for s, d in sorted(CAND.items(), key=lambda kv: (-len(set(m['bucket'] for m in kv[1]['members'])), kv[1]['meta']['len'])):
    bs = sorted(set(m['bucket'] for m in d['members']))
    if len(bs) < 2:
        singles += 1; continue
    clusters.append({'cluster': 'K%02d' % (len(clusters) + 1), 'meta': d['meta'], 'buckets': bs, 'members': d['members']})
print(json.dumps({'buckets': OUT, 'clusters': clusters, 'singleton_candidates': singles, 'candidate_total': len(CAND)}, ensure_ascii=False, indent=1))