#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sql_audit.py - extract SQL statements, tables and verbs from .so string tables.
Usage: python3 sql_audit.py <out.json> <a.so> [b.so ...]"""
import sys, re, json, os, hashlib, collections
PRINT = re.compile(rb'[\x20-\x7e]{4,}')
SQL = re.compile(r'^\s*(CREATE|INSERT|SELECT|UPDATE|DELETE|DROP|ALTER|PRAGMA)\b', re.I)
TAB = re.compile(r'\btable_[a-z_]+\b', re.I)
def main():
    outp = sys.argv[1]; out = {}
    for p in sys.argv[2:]:
        d = open(p,'rb').read()
        ss = [m.group(0).decode('latin1') for m in PRINT.finditer(d)]
        sql = [s for s in ss if SQL.match(s) and len(s) < 4000]
        verbs = collections.Counter(SQL.match(s).group(1).upper() for s in sql)
        tabs = sorted(set(t.lower() for s in sql for t in TAB.findall(s)))
        creates = sorted(set(s for s in sql if re.match(r'^\s*CREATE\b', s, re.I)))
        name = os.path.basename(p)
        out[name] = dict(bytes=len(d), sha256=hashlib.sha256(d).hexdigest(), sql_count=len(sql),
                         verbs=dict(verbs), tables=tabs, create_table_count=len(creates),
                         create_tables=[t.lower() for s in creates for t in re.findall(r'CREATE TABLE(?: IF NOT EXISTS)?\s+([A-Za-z0-9_]+)', s, re.I)],
                         sql=sql)
        print(name, 'sql', len(sql), 'verbs', dict(verbs), 'tables', len(tabs), tabs, 'create', len(creates))
    json.dump(out, open(outp,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
if __name__ == '__main__':
    main()
