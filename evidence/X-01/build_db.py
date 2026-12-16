#!/usr/bin/env python3
# X-01 build_db.py: parse raw SQLite metadata/schema probe -> sanitized evidence artifacts
import io, json, re, sys
from pathlib import Path
from posixpath import basename

HERE = Path(__file__).resolve().parent
VAULT = HERE.parents[2] / 'vault_evidence_raw' / 'X-01'
RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else VAULT / 'raw_db.txt'
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE
raw = io.open(RAW, encoding='utf-8', errors='replace').read()

def sanitize(s):
    s = re.sub(r'_urs[A-Za-z0-9]+', '_<user-tag>', s)
    s = re.sub(r'(?<=/download/)u[0-9]{5,}', '<user-id>', s)
    return s

journal = {}
jm = VAULT / 'raw_meta.txt'
if jm.exists():
    txt = io.open(jm, encoding='utf-8', errors='replace').read()
    sec = txt.split('== db journal_mode ==', 1)[1].split('== ', 1)[0] if '== db journal_mode ==' in txt else ''
    for ln in sec.splitlines():
        ln = ln.strip()
        if ln.startswith('/') and ' ' in ln:
            p, m = ln.rsplit(' ', 1)
            journal[p] = m

dbs = []
for b in re.split(r'^FILE ', raw, flags=re.M)[1:]:
    lines = b.splitlines()
    path_raw = lines[0].strip()
    def grab(prefix):
        for ln in lines[1:]:
            if ln.startswith(prefix):
                return ln[len(prefix):].strip()
        return ''
    st = re.match(r'size=([0-9]+) mode=([^ ]+) mtime=(.*)$', grab('STAT '))
    if not st:
        continue
    js = st.group(1), st.group(2), st.group(3)
    schema = b.split('SCHEMA_BEGIN\n', 1)[1].split('SCHEMA_END', 1)[0].strip('\n') if 'SCHEMA_BEGIN\n' in b else ''
    rows = b.split('ROWS_BEGIN\n', 1)[1].split('ROWS_END', 1)[0].splitlines() if 'ROWS_BEGIN\n' in b else []
    tables = []
    for ln in rows:
        ln = ln.strip()
        if ln:
            p = ln.rsplit(' ', 1)
            tables.append({'name': sanitize(p[0]), 'rows_magnitude': p[1]})
    pr = grab('PRAGMAS ').split()
    objs = {}
    for tok in grab('OBJECTS ').split():
        if '=' in tok:
            k, v = tok.split('=', 1); objs[k] = int(v)
    hdr = ' '.join(grab('HDR16 ').split())
    dbs.append({
        'path': sanitize(path_raw),
        'file': basename(path_raw),
        'size_bytes': int(js[0]),
        'mode': js[1],
        'mtime_ls': js[2],
        'md5': grab('MD5 '),
        'sha256': grab('SHA256 '),
        'header16_hex': hdr,
        'sqlite_header_ok': hdr == '53 51 4c 69 74 65 20 66 6f 72 6d 61 74 20 33 00',
        'pragmas': {
            'user_version': int(pr[0]) if len(pr) > 0 else None,
            'page_size': int(pr[1]) if len(pr) > 1 else None,
            'page_count': int(pr[2]) if len(pr) > 2 else None,
            'application_id': int(pr[3]) if len(pr) > 3 else None,
            'journal_mode': journal.get(path_raw, ''),
        },
        'objects': {k: objs.get(k, 0) for k in ('table','index','view','trigger')},
        'user_tables': tables,
        'ddl_sanitized': sanitize(schema),
    })

doc = {
    'bucket': 'X-01',
    'title': '用户数据与持久化',
    'probe': 'device read-only live 2026-12-16 (SQLite metadata + schema + row-count magnitude only)',
    'sanitize': ['user-derived table suffix _urs… -> _<user-tag>', 'download/u<digits> -> download/<user-id>'],
    'db_count': len(dbs),
    'dbs': dbs,
}
with io.open(OUT / 'db_inventory.json', 'w', encoding='utf-8', newline='\n') as f:
    json.dump(doc, f, ensure_ascii=False, indent=2)
    f.write('\n')

t = ['# X-01 · SQLite 库 schema 与行量级（脱敏）', '# 设备只读探针 2026-12-16；仅 DDL/对象计数/行数量级，不含行内容；用户派生表后缀以 <user-tag> 掩码。', '']
for d in dbs:
    t.append('## ' + d['path'])
    pr = d['pragmas']
    t.append('size=%d B  mode=%s  mtime=%s  md5=%s' % (d['size_bytes'], d['mode'], d['mtime_ls'], d['md5']))
    t.append('sha256=%s' % d['sha256'])
    t.append('header16=%s  sqlite_header_ok=%s' % (d['header16_hex'], d['sqlite_header_ok']))
    t.append('user_version=%s page_size=%s page_count=%s application_id=%s journal_mode=%s' % (pr['user_version'], pr['page_size'], pr['page_count'], pr['application_id'], pr['journal_mode']))
    t.append('objects: table=%d index=%d view=%d trigger=%d' % (d['objects']['table'], d['objects']['index'], d['objects']['view'], d['objects']['trigger']))
    t.append('user_tables (row magnitude):')
    for x in d['user_tables']:
        t.append('  %s  %s' % (x['name'], x['rows_magnitude']))
    t.append('DDL:')
    t.append(d['ddl_sanitized'])
    t.append('')
with io.open(OUT / 'db_schema.txt', 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(t))
print('dbs=%d' % len(dbs))
for d in dbs:
    print('%-13s size=%-9d md5=%s tables=%d objects=%s' % (d['file'][:13], d['size_bytes'], d['md5'][:12], len(d['user_tables']), d['objects']))