#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-17 strings_extract.py — 从两个已安装 .so 的 .rodata 抽取端点/schema/标志位，已脱敏。
用法: python strings_extract.py <jsapi.so> <business.so> <out.txt>
脱敏: 不输出构建机绝对路径；疑似凭据/口令形态串只登记长度与字符集类别。
"""
import sys, os, re, struct

def cstr(b, off):
    e = b.index(b'\0', off)
    return b[off:e].decode('latin1')

def rodata_strings(path):
    b = open(path, 'rb').read()
    e_shoff, = struct.unpack_from('<Q', b, 0x28)
    es, en, si = struct.unpack_from('<HHH', b, 0x3A)
    secs = []
    for i in range(en):
        name, typ, flags, addr, off, size, link, info, align, ent = struct.unpack_from('<IIQQQQIIQQ', b, e_shoff + i * es)
        secs.append((name, typ, off, size, link, ent))
    sh = secs[si]
    names = {}
    for i, (no, typ, off, size, link, ent) in enumerate(secs):
        names[i] = cstr(b, sh[2] + no)
    ro = None
    for i, s in enumerate(secs):
        if names[i] == '.rodata':
            ro = b[s[2]:s[2] + s[3]]
    strs = [s.decode('latin1') for s in re.findall(rb'[\x20-\x7e]{4,}', ro)]
    return b, strs

def redact_path(s):
    if s.startswith('/') and ('workspace' in s or 'hardware' in s or 'Backup' in s or 'APP_Package' in s):
        return None
    return s

def secret_shape(s):
    if re.fullmatch(r'[a-z0-9]{8,24}', s) and re.search(r'[0-9]', s) and re.search(r'[a-z]', s):
        return 'lower+digit'
    if 10 <= len(s) <= 24 and re.search(r'[@#$^&*+=!?~]', s) and re.search(r'[0-9]', s) and re.search(r'[A-Za-z]', s) and ' ' not in s and "'" not in s and '"' not in s:
        return 'mixed+symbol'
    return None

out = sys.argv[3]
jsapi, business = sys.argv[1], sys.argv[2]
lines = []
for path, tag in [(jsapi, 'libjsapi_entrance_exam_sprint_1041982827.so'), (business, 'libbusiness_entrance_exam_sprint_1041982827.so')]:
    b, ss = rodata_strings(path)
    lines.append('=' * 16 + ' ' + tag + ' (section .rodata)')
    lines.append('rodata_strings=%d' % len(ss))
    shapes = []
    for s in ss:
        sh = secret_shape(s)
        if sh:
            shapes.append((len(s), sh))
    lines.append('credential_shaped_literals: n=%d shapes=%s (values withheld)' % (len(shapes), sorted(shapes)))
    sec = [s for s in ss if secret_shape(s)]
    def keep(s):
        return (s not in sec) and redact_path(s) is not None
    lines.append('-- endpoints (http/https) --')
    for s in ss:
        if keep(s) and s.startswith('http') and 'www.w3.org' not in s and len(s) < 200:
            lines.append('  ' + s)
    lines.append('-- api paths --')
    for s in ss:
        if keep(s) and s.startswith('/') and len(s) < 120 and 'workspace' not in s and 'hardware' not in s:
            lines.append('  ' + s)
    lines.append('-- flags/env --')
    for s in ss:
        if keep(s) and s.startswith('USE_'):
            lines.append('  ' + s)
    lines.append('-- config / sign-related names --')
    for s in ss:
        if keep(s) and re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_]{2,40}', s) and (re.search(r'key|secret|sign|token|pwd|encrypt|version|status|state|url|path|dir', s, re.I)):
            lines.append('  ' + s)
    lines.append('-- SQL / schema --')
    for s in ss:
        if keep(s) and (s.startswith('CREATE TABLE') or s.startswith('(book_key') or s.startswith('(id TEXT') or s.startswith('REPLACE INTO') or s.startswith('SELECT ') or s.startswith('UPDATE ') or s.startswith('DELETE FROM') or s.startswith('ALTER TABLE') or s.startswith('INSERT ')):
            lines.append('  ' + ' '.join(s.split()))
    lines.append('-- db / table names --')
    for s in ss:
        if keep(s) and (s.startswith('table_') or s.endswith('.db') or '/database/' in s or s in ('/zip/', '/unzip/', '/output.json')):
            lines.append('  ' + s)
    lines.append('-- log / status literals (selected) --')
    for s in ss:
        if keep(s) and len(s) < 160 and re.search(r'^\+|===|^\[test_|failed|error|not_found|no_error|downloading|unzipping|finished|progress|download_state|space|db_is_full', s):
            if not s.startswith('table_') and 'CREATE TABLE' not in s:
                lines.append('  ' + s)

open(out, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('\n'.join(lines[:40]))
print('... written', out, 'lines', len(lines))
