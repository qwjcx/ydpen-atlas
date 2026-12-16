#!/usr/bin/env python3
# build_manifest.py - content-addressed manifest for evidence/L6-07
import os, json, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
BUCKET = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(BUCKET))
REL = os.path.relpath(BUCKET, ROOT).replace(os.sep, '/')

DESC = {
 'out/inventory.tsv': '117 行 localdict 文件清单（名字、字节、mtime、sha256、类别、.dat 头字段）',
 'out/summary.json': 'localdict 计数/常量/D 统计/verify 时间戳/全量条目列表',
 'out/samples.json': '4 个全量样本的格式解码校验与 JSON schema 统计（无完整正文）',
 'out/disasm_base_dict_excerpt.txt': 'libyddal_base_dict.so 反汇编摘录（decodeXORDefault/decodeXOR/readHeader）',
 'out/probe_meta.txt': '设备只读探针条件、时间、工具记录',
 'raw/ls_sha_2026-12-16.txt': '设备只读探针原始输出：ls -lan + sha256sum *',
 'raw/heads_256B_2026-12-16.txt': '设备只读探针原始输出：每文件前 256 B 十六进制',
 'README.md': '证据包说明与复算步骤',
}

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

entries = []
for dp, dn, fn in os.walk(BUCKET):
    for f in sorted(fn):
        if f == 'manifest.json': continue
        p = os.path.join(dp, f)
        rel = os.path.relpath(p, BUCKET).replace(os.sep, '/')
        sh = sha256(p)
        entries.append({
            'id': 'E-' + sh[:12],
            'path': REL + '/' + rel,
            'sha256': sh,
            'bytes': os.path.getsize(p),
            'desc': DESC.get(rel, '脚本/证据文件: ' + rel),
        })
entries.sort(key=lambda e: e['path'])
# 去重保护：若有相同 sha 的前缀冲突不会发生（前 12 hex 唯一性由内容决定）
manifest = {
    'bucket': 'L6-07',
    'title': 'localdict（本地离线词典数据）',
    'snapshot': 'SNAP-2026-12-15',
    'probe_time': '2026-12-16T08:42:48+0800 (device clock)',
    'tier0_note': 'Tier 0 raw .dat samples not included; only derived facts and 256-byte prefixes are public.',
    'entries': entries,
}
out = os.path.join(BUCKET, 'manifest.json')
json.dump(manifest, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries', len(entries))
for e in entries:
    print(e['id'], e['bytes'], e['path'])
