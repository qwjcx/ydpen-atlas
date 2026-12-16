#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""04_strings.py <x_dir> <out_json> — 两枚 .so 的可打印串分类提取（脱敏）。
- 只保留可公开的字面量：端点/主机/日志模板/参数名/错误文案；
- 构建路径与疑似凭据值不落盘（构建路径→<build-path>；疑似凭据只记计数与长度）。
"""
import sys, os, re, json, hashlib, collections
root, outp = sys.argv[1], sys.argv[2]
rx_print = re.compile(rb'[\x20-\x7e]{4,}')
url_re = re.compile(r'https?://[^\s"\'<>]+')
host_re = re.compile(r'\b(?:[a-z0-9-]+\.)+(?:youdao\.com|163\.com|netease\.com|aliyuncs\.com|aliyun\.com|amazonaws\.com|yd\.com|cn|com|net)(?::\d+)?')
hex24 = re.compile(r'^[0-9a-fA-F]{24,}$')
b64like = re.compile(r'^[A-Za-z0-9+/_=\-]{20,}$')
mangled = re.compile(r'^(?:_Z|_ITM_|_Unwind|_GLOBAL|__|\.|ZN|ZNK|ZNS|ZTS|ZTI|St\d|N\d|\*ZL)|St\d+_|NSt\d|cxx11|EvE|EE$|ELb')
def is_mangled(s):
    return bool(mangled.search(s))

def sanitize(s):
    return re.sub(r'(?:^|[\\s:])(?:/(?:[A-Za-z0-9_.\\-]+)){2,}/?', '<build-path>', s)

res = {}
for dp, dn, fn in os.walk(root):
    for f in sorted(fn):
        if not f.endswith('.so'): continue
        p = os.path.join(dp, f); rel = os.path.relpath(p, root).replace(os.sep, '/')
        b = open(p, 'rb').read()
        allstr = []
        for m in rx_print.finditer(b):
            s = m.group().decode('latin1')
            if is_mangled(s): continue
            if len(s) > 400: s = s[:400]
            allstr.append((m.start(), s))
        urls = []; hosts = set(); logs = []; params = []; build_paths = 0; suspects = collections.Counter()
        for off, s in allstr:
            if re.search(r'(?:^|[\s:])(?:/(?:[A-Za-z0-9_.\-]+)){2,}', s): build_paths += 1
            ss = sanitize(s)
            if ss != s and '<build-path>' in ss and not url_re.search(s):
                logs.append({'off': off, 'text': ss})
                continue
            if url_re.search(s): urls.append({'off': off, 'text': ss})
            for h in host_re.findall(s): hosts.add(h)
            for tok in s.split():
                if len(tok) >= 1 and tok in ('langType','appKey','appSecret','salt','curtime','sign','signType','format','rate','channel','q','fileName','poemTitle','poetId','type','product','label','appVersion','client','comments','result'):
                    params.append({'off': off, 'text': tok})
            if (hex24.match(s) and re.search(r'[a-fA-F]', s)) or (b64like.match(s) and re.search(r'[A-Z]', s) and re.search(r'[a-z]', s) and re.search(r'[0-9]', s)):
                suspects['len=%d' % len(s)] += 1
            logs.append({'off': off, 'text': ss})
        res[rel] = {'sha256': hashlib.sha256(b).hexdigest(), 'size': len(b),
                    'printable_strings': len(allstr),
                    'urls': sorted(set(u['text'] for u in urls)),
                    'hosts': sorted(hosts),
                    'params_seen': sorted(set(x['text'] for x in params)),
                    'build_path_strings_redacted': build_paths,
                    'credential_like_literals': dict(suspects),
                    'texts': logs}
json.dump(res, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for rel, r in res.items():
    print('===', rel, r['size'], r['sha256'][:16], 'printable', r['printable_strings'])
    print('  urls(%d):' % len(r['urls']))
    for x in r['urls']: print('   ', x[:160])
    print('  hosts(%d):' % len(r['hosts']), r['hosts'])
    print('  params:', r['params_seen'])
    print('  build-path strings redacted:', r['build_path_strings_redacted'], ' credential-like:', r['credential_like_literals'])