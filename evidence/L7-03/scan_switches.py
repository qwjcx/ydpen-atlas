#!/usr/bin/env python3
# L7-03 evidence scanner: read-only scan of rootfs_x ELF files and .amr members
# for production/test environment switch literals, test hosts and corp hosts.
# Usage: ssh ... 'python3 -' < scan_switches.py > switch_hits.json
# No files are written on the target; paths printed are relative to rootfs_x.
import os, re, json, zipfile, sys, hashlib

ROOT = os.environ.get('ROOTFS_X') or os.path.join(os.path.expanduser('~'), 'ydpen', 'data', 'rootfs_x')
ENV_RE = re.compile(rb'USE_[A-Z0-9_]{2,80}')
TOKENS = [b'usingTestUrl', b'usingDevUrl', b'shouldUseTestServer', b'isUsingTestMode',
          b'useTestHttp', b'testHttp', b'getMathBookTestUrl', b'interfaceTestServerMap',
          b'isCheckSign', b'usingTestServer', b'usingDevServer', b'testServerUrl',
          b'testUrl', b'testMode', b'TestMode', b'TestUrl', b'TestServer', b'USE_TEST']
URL_RE = re.compile(rb'https?://[A-Za-z0-9._~:/?#@!$&()*+,;=%-]{4,220}')
CORP_RE = re.compile(rb'[A-Za-z0-9._-]{2,80}\.corp\.[A-Za-z0-9.-]{2,60}')
HOST_WORDS = {b'test', b'test2', b'dev', b'daily', b'pre', b'inner', b'corp', b'sandbox', b'staging', b'qa', b'gray'}
PLAIN_OK_SUFFIX = (b'youdao.com', b'youdao.com.cn', b'163.com', b'127.net', b'netease.com', b'ximalaya.com', b'aliyuncs.com', b'amap.com', b'baidu.com')
CAP = 60

env_map, tok_map, url_map, corp_map, plain_map = {}, {}, {}, {}, {}
def add(mp, k, src):
    e = mp.get(k)
    if e is None:
        e = {'count': 0, 'sources': []}
        mp[k] = e
    e['count'] += 1
    if len(e['sources']) < CAP and src not in e['sources']:
        e['sources'].append(src)

def testish(u):
    m = re.match(rb'https?://([^/:?#]+)', u)
    if not m: return None
    host = m.group(1).lower()
    if not host or b'.' not in host: return None
    if host.startswith(b'127.') or host.startswith(b'localhost') or host.startswith(b'0.0.0.0'): return None
    if host.endswith(b'youdao.com') or b'youdao' in host or host.endswith(b'163.com') or host.endswith(b'127.net') or host.endswith(b'netease.com') or host.endswith(b'ximalaya.com') or host.endswith(b'aliyuncs.com'):
        parts = re.split(rb'[.-]', host)
        if any(p in HOST_WORDS for p in parts): return 'testish'
        if u.startswith(b'http://'): return 'plain_http'
    return None

def scan(data, src, ext):
    for m in ENV_RE.finditer(data):
        s = m.group(0)
        if ext == '.bin' and m.start() > 0:
            h = data[m.start()-1]
            # QuickJS atom header: leb128 (len<<1)|wide; for len<64 header=2*len is one byte before atom
            if h < 128 and h % 2 == 0 and 4 <= h // 2 < len(s):
                s = s[:h // 2]
        add(env_map, s.decode('ascii', 'ignore'), src)
    for t in TOKENS:
        if t in data:
            add(tok_map, t.decode(), src)
    for m in URL_RE.finditer(data):
        u = m.group(0).rstrip(b'\x00').decode('ascii', 'ignore')
        u = re.sub(r'sn=[^&]+', 'sn=<sn-literal>', u)
        kind = testish(m.group(0))
        if kind == 'testish': add(url_map, u, src)
        elif kind == 'plain_http': add(plain_map, u, src)
    if ext == '.so':
        for m in CORP_RE.finditer(data):
            add(corp_map, m.group(0).decode('ascii', 'ignore'), src)

elf_n = amr_n = bin_n = so_n = 0
amr_meta = []
for dp, dn, fn in os.walk(ROOT):
    for f in fn:
        p = os.path.join(dp, f)
        if os.path.islink(p): continue
        rel = os.path.relpath(p, ROOT)
        if f.endswith('.amr'):
            amr_n += 1
            appid = f[:-4]
            info = {'appid': appid, 'relpath': rel, 'members': 0, 'so': 0, 'bin': 0}
            try:
                z = zipfile.ZipFile(p)
            except Exception as e:
                info['error'] = str(e); amr_meta.append(info); continue
            for n in z.namelist():
                info['members'] += 1
                ext = os.path.splitext(n)[1].lower()
                if ext not in ('.so', '.bin'): continue
                try: data = z.read(n)
                except Exception: continue
                if ext == '.so': info['so'] += 1; so_n += 1
                else: info['bin'] += 1; bin_n += 1
                scan(data, 'amr:%s!%s' % (appid, n), ext)
            amr_meta.append(info)
            continue
        try:
            with open(p, 'rb') as fh: head = fh.read(4)
        except Exception: continue
        size = os.path.getsize(p)
        if head == b'\x7fELF' and size < 120 * 1048576:
            try: data = open(p, 'rb').read()
            except Exception: continue
            elf_n += 1
            scan(data, 'rootfs:%s' % rel, os.path.splitext(f)[1].lower())

def pack(mp):
    return {k: v for k, v in sorted(mp.items(), key=lambda kv: (-kv[1]['count'], kv[0]))}
out = {
 'meta': {'schema': 'L7-03 switch scan v1', 'source': 'rootfs_x (server, read-only)',
          'elf_scanned': elf_n, 'amr_scanned': amr_n, 'amr_so_members': so_n, 'amr_bin_members': bin_n,
          'env_names': len(env_map), 'test_urls': len(url_map), 'plain_http_urls': len(plain_map), 'corp_strings': len(corp_map),
          'cap_sources_per_key': CAP},
 'amr_packages': sorted(amr_meta, key=lambda x: x['appid']),
 'env_switches': pack(env_map),
 'tokens': pack(tok_map),
 'test_urls': pack(url_map),
 'plain_http_urls': pack(plain_map),
 'corp_strings': pack(corp_map),
}
sys.stdout.write(json.dumps(out, ensure_ascii=False, indent=1))