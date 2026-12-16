#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""summarize.py - L5-25 汇总：读同目录 amr_analysis.json / elf_report.json / installed_compare.json / so_strings.json，
写 summary.json、audit.txt、depgraph.txt、kw_matrix.txt、sensitive_scan.txt（均为派生文本，不含凭据原值/本机路径）。"""
import os, json, re, hashlib, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(HERE, 'amr_analysis.json'), encoding='utf-8'))
E = json.load(open(os.path.join(HERE, 'elf_report.json'), encoding='utf-8'))
I = json.load(open(os.path.join(HERE, 'installed_compare.json'), encoding='utf-8'))
S = json.load(open(os.path.join(HERE, 'so_strings.json'), encoding='utf-8'))

def w(name, text):
    with open(os.path.join(HERE, name), 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)

m = A['manifest']; cs = m['cert_summary']
js = A['js_summary']; dg = A['depgraph']; im = A['images']; asx = A['assets']
km = A['keyword_matrix']
jsrows = []
for k in sorted(A['js_bins']):
    v = A['js_bins'][k]
    jsrows.append({'file': k, 'bytes': v['file_size'], 'atoms': v['atom_count'], 'wide': v['wide_count'],
                   'table_end': v['table_end'], 'sha256': v['sha256'], 'md5': v['md5'],
                   'unparsed_bytes': v['unparsed_bytes'], 'masked': v['masked_count'], 'sources': len(v['sources'])})
libs = []
for k in sorted(E):
    v = E[k]
    libs.append({'file': k, 'size': v['size'], 'sha256': v['sha256'], 'md5': v['md5'],
                 'dynsym': v['summary']['dynsym'], 'exported': v['summary']['exported'],
                 'exported_func': v['summary']['exported_func'], 'imported': v['summary']['imported'],
                 'jsapi': v['jsapi'], 'needed_count': len(v['needed']),
                 'rpath_segments': v['rpath_segments'], 'jsapi_nonJS_top': v['jsapi_nonJS_top']})
summary = {
    'bucket': 'L5-25', 'appid': '8001736586947101', 'title': 'YoudaoOpenEar',
    'amr': A['amr'], 'manifest': m,
    'js': {'summary': js, 'files': jsrows, 'depgraph': dg, 'pages': A['app']['pages_atoms'],
           'hooks_present': A['hooks_present'], 'sources_by_bin': A['sources_by_bin'],
           'wide_by_bin': A['wide_by_bin'], 'scope_ids_count': len(A['scope_ids']),
           'scope_ids': A['scope_ids'], 'getters': A['getters']},
    'images': {k: im[k] for k in ('count', 'bytes', 'ext', 'referenced_by_atoms', 'referenced_by_raw', 'unreferenced_by_atoms', 'raw_only', 'missing_atoms')},
    'image_refs_by_file': {k: len(v) for k, v in im['atom_refs_by_file'].items()},
    'assets': asx, 'icon': A['icon'],
    'native_libs': libs,
    'endpoints': A['endpoints'],
    'sensitive': A['sensitive'],
    'installed': {'cert_entries': I['cert_entries'], 'listed': I['installed_listed_files'], 'matched': I['matched'],
                  'mismatched': I['mismatched'], 'missing_in_installed': I['missing_in_installed'],
                  'extra_installed': I['extra_installed'], 'installed_libs': I['installed_libs'],
                  'key_files': I['key_files'], 'jsapi_dump': I['jsapi_dump'], 'process_maps': I['process_maps']},
    'keywords': {k: {'total': v['total'], 'modules': v['modules']} for k, v in km.items()},
}
json.dump(summary, open(os.path.join(HERE, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- audit.txt ----
L = []
L.append('L5-25 YoudaoOpenEar (appid 8001736586947101) - 预设 .amr 审计')
L.append('amr bytes=%d sha256=%s magic=%s' % (A['amr']['bytes'], A['amr']['sha256'], A['amr']['magic']))
L.append('zip members=%d member_bytes=%d compressed_bytes=%d compress_types=%s create_systems=%s' % (A['amr']['members'], A['amr']['member_bytes'], A['amr']['compressed_bytes'], A['amr']['compress_types'], A['amr']['create_systems']))
L.append('zip crc_bad=%s has_zip64=%s duplicates=%s unsafe_names=%s' % (A['amr']['testzip_bad'], A['amr']['has_zip64'], A['amr']['duplicates'], A['amr']['unsafe_names']))
L.append('ext_breakdown=%s root_breakdown=%s' % (A['amr']['ext_breakdown'], A['amr']['root_breakdown']))
L.append('manifest appName=%r version=%s appid=%s icon=%s quickjs=%s meta=%s' % (m.get('appName'), m.get('version'), m.get('appid'), m.get('icon'), m.get('quickjs'), m.get('meta')))
L.append('manifest props=%s' % json.dumps(m.get('props'), ensure_ascii=False, sort_keys=True))
L.append('manifest.json bytes=%d sha256=%s md5=%s' % (m['manifest_json_bytes'], m['manifest_json_sha256'], m['manifest_json_md5']))
L.append('cert entries=%d size_sum=%d keys_ok=%s md5_format_ok=%s path_relative=%s' % (cs['entries'], cs['size_sum'], cs['keys_ok'], cs['md5_format_ok'], cs['path_relative']))
L.append('cert matched=%d bad=%s not_in_cert=%s missing_in_zip=%s' % (cs['matched'], len(cs['bad']), cs['not_in_cert'], cs['missing_in_zip']))
L.append('cert ext_breakdown=%s top_breakdown=%s' % (cs['ext_breakdown'], cs['top_breakdown']))
L.append('js files=%d bytes=%d atoms=%d wide_atoms=%d sources_unique=%d masked_atoms=%d' % (js['files'], js['bytes'], js['atoms'], js['wide_atoms'], js['sources_unique'], js['masked_atoms']))
for r in jsrows:
    L.append('  %-28s bytes=%6d atoms=%4d wide=%2d table_end=%5d unparsed=%6d sha256=%s' % (r['file'], r['bytes'], r['atoms'], r['wide'], r['table_end'], r['unparsed_bytes'], r['sha256']))
L.append('depgraph nodes=%d edges=%d roots=%s indegree=%s dangling=%s' % (len(dg['nodes']), dg['edge_count'], dg['roots'], dg['indegree'], dg['dangling']))
for e in dg['require_atoms']:
    L.append('  edge %s --(%s)--> %s' % (e[0], e[1], e[2]))
L.append('pages=%s' % A['app']['pages_atoms'])
L.append('images count=%d bytes=%d ext=%s ref_atoms=%d ref_raw=%d unref_atoms=%d missing_atoms=%d' % (im['count'], im['bytes'], im['ext'], im['referenced_by_atoms'], im['referenced_by_raw'], len(im['unreferenced_by_atoms']), len(im['missing_atoms'])))
L.append('images raw_only=%s' % im['raw_only'])
L.append('image_refs_by_bin=%s' % {k: len(v) for k, v in im['atom_refs_by_file'].items()})
L.append('assets count=%d files=%s' % (asx['count'], [(f['name'], f['bytes']) for f in asx['files']]))
L.append('icon=%s' % json.dumps(A['icon'], ensure_ascii=False))
for l in libs:
    L.append('so %-34s size=%6d sha256=%s dynsym=%d exported=%d func=%d imported=%d needed=%d jsapi=%s' % (l['file'], l['size'], l['sha256'], l['dynsym'], l['exported'], l['exported_func'], l['imported'], l['needed_count'], l['jsapi']))
L.append('installed: listed=%d cert=%d matched=%d mismatched=%d missing_in_installed=%s extra=%s' % (I['installed_listed_files'], I['cert_entries'], I['matched'], len(I['mismatched']), I['missing_in_installed'], I['extra_installed']))
for k, v in I['key_files'].items():
    L.append('installed key %-14s size=%d sha256_equal=%s sha256=%s' % (k, v['installed_size'], v['sha256_equal'], v['installed_sha256']))
L.append('installed libs=%s' % I['installed_libs'])
L.append('jsapi_dump=%s' % I['jsapi_dump'])
L.append('process_maps=%s' % I['process_maps'])
L.append('endpoint domains=%s' % sorted(A['endpoints']['domains'].keys()))
L.append('endpoint urls=%s' % sorted(A['endpoints']['urls'].keys()))
L.append('endpoint falcon_uris=%s' % sorted(A['endpoints']['falcon_uris'].keys()))
L.append('dashboard_paths=%s' % sorted(k for k in A['endpoints']['paths_raw'] if k.startswith('/purchase/')))
w('audit.txt', '\n'.join(L) + '\n')

# ---- depgraph.txt ----
D = []
D.append('L5-25 依赖图（require 边：atom 以 ./ 开头且以 .js 结尾 → <name>.js.bin）')
D.append('nodes=%d edges=%d roots=%s indegree=%s dangling=%s' % (len(dg['nodes']), dg['edge_count'], dg['roots'], dg['indegree'], dg['dangling']))
D.append('裸 ./ atom（不构成边）: %s' % dg['bare_dot_slash'])
for k in sorted(A['js_bins']):
    v = A['js_bins'][k]
    D.append('%s  bytes=%d atoms=%d sha256=%s  requires=%s' % (k, v['file_size'], v['atom_count'], v['sha256'], dg['edges'].get(k, [])))
D.append('')
D.append('require atom 明细:')
for e in dg['require_atoms']:
    D.append('  %s  --%s-->  %s' % tuple(e))
w('depgraph.txt', '\n'.join(D) + '\n')

# ---- kw_matrix.txt ----
K = ['keyword token | total | modules | per-file(count)']
for tok, v in km.items():
    pf = ','.join('%s=%d' % (k, c) for k, c in v['per_file'].items())
    K.append('%s | %d | %d | %s' % (tok, v['total'], v['modules'], pf))
w('kw_matrix.txt', '\n'.join(K) + '\n')

# ---- sensitive_scan.txt ----
AMR = os.environ.get('L525_AMR') or os.path.normpath(os.path.join(HERE, '..', '..', '..', 'vault_evidence_raw', 'L5-25', '8001736586947101.amr'))
z = zipfile.ZipFile(AMR)
cnt = {'ipv4_raw': set(), 'email_raw': set(), 'privkey_raw': 0, 'long_hex_atoms': 0, 'hex24_raw': set()}
ipre = re.compile(rb'(?<![0-9.])(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9.])')
emre = re.compile(rb'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
hxre = re.compile(rb'(?<![0-9a-fA-F])[0-9a-fA-F]{24,}(?![0-9a-fA-F])')
for n in sorted(z.namelist()):
    if not (n.endswith('.js.bin') or n.endswith('.so')): continue
    b = z.read(n)
    for mm in ipre.findall(b):
        s = mm.decode('latin1')
        if all(0 <= int(x) <= 255 for x in s.split('.')): cnt['ipv4_raw'].add(s)
    for mm in emre.findall(b): cnt['email_raw'].add(mm.decode('latin1'))
    if b'PRIVATE KEY' in b: cnt['privkey_raw'] += 1
    for mm in hxre.findall(b):
        s = mm.decode('latin1')
        if len(s) >= 32: cnt['hex24_raw'].add(s[:8] + '...(%d)' % len(s))
atoms_all = [s for v in A['js_bins'].values() for s in v['atoms']]
for s in atoms_all:
    if re.fullmatch(r'[0-9a-fA-F]{24,}', s): cnt['long_hex_atoms'] += 1
urls_atoms = [s for s in atoms_all if re.search(r'https?://|wss?://|falcon://', s)]
T = []
T.append('L5-25 脱敏 / 敏感字面量扫描（派生计数；不输出疑似凭据原值）')
T.append('masked_atoms_total=%d masked_by_file=%s' % (A['sensitive']['masked_atoms_total'], A['sensitive']['masked_by_file']))
T.append('credential_adjacent_field_names=%s' % A['sensitive']['secret_adjacent_field_names'])
T.append('atoms_with_http_ws_falcon_url=%d %s' % (len(urls_atoms), urls_atoms))
T.append('atoms_long_hex(>=24)=%d' % cnt['long_hex_atoms'])
T.append('raw_ipv4_distinct=%d %s' % (len(cnt['ipv4_raw']), sorted(cnt['ipv4_raw'])))
T.append('raw_email_distinct=%d %s' % (len(cnt['email_raw']), sorted(cnt['email_raw'])))
T.append('raw_privkey_marker_files=%d' % cnt['privkey_raw'])
T.append('raw_hex24_distinct=%d (masked)' % len(cnt['hex24_raw']))
T.append('domains_in_js_bins=%s' % sorted(k for k in A['endpoints']['domains'] if not k.endswith('w3.org/2001/10/synthesis') and not k.endswith('2001/mstts')))
T.append('web_paths_in_js_bins=%s' % sorted(k for k in A['endpoints']['paths_raw'] if k.startswith('/purchase/')))
T.append('so_build_path_strings=%s' % {k: v['redacted']['build_path_strings'] for k, v in S.items()})
T.append('note=疑似 OpenAPI 凭据字段（keyId/secretKey/dictpen_keyid）与 1 条疑似字面量出现在 index.js.bin；该字面量已替换为 [REDACTED]，原值/前缀不进入公开证据与卡片。')
w('sensitive_scan.txt', '\n'.join(T) + '\n')
print('WROTE summary.json audit.txt depgraph.txt kw_matrix.txt sensitive_scan.txt')
print('ipv4', len(cnt['ipv4_raw']), 'email', len(cnt['email_raw']), 'privkey', cnt['privkey_raw'], 'longhex_atoms', cnt['long_hex_atoms'])
