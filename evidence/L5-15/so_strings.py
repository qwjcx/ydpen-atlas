#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""so_strings.py - extract printable strings from ELF .so files and summarize
endpoints / paths / SQL / module-init strings. Credential-like values are masked.
Usage: python3 so_strings.py <out.json> <out_filtered.txt> <a.so> [b.so ...]"""
import sys, os, re, json, hashlib

PRINT = re.compile(rb'[\x20-\x7e]{4,}')

def strings_of(data):
    return [m.group(0).decode('latin1') for m in PRINT.finditer(data)]

def mask(s):
    low = s.lower()
    if re.search(r'(secret|token|password|passwd|api[_-]?key|appkey|appsecret|access[_-]?key|private[_-]?key)\s*[=:]\s*([^\s,;]{4,})', low):
        return re.sub(r'(?i)((?:secret|token|password|passwd|api[_-]?key|appkey|appsecret|access[_-]?key|private[_-]?key)\s*[=:]\s*)([^\s,;]+)', r'\1****', s)
    if re.match(r'^[A-Za-z0-9+/_-]{40,}={0,2}$', s) and (any(c.isdigit() for c in s) and any(c.isalpha() for c in s)):
        return s[:2] + '****'
    return s

def main():
    outp, txtp = sys.argv[1], sys.argv[2]
    report = {}; tlines = []
    for p in sys.argv[3:]:
        data = open(p,'rb').read()
        raw = strings_of(data)
        strs = [mask(s) for s in raw]
        urls = sorted(set(s for s in strs if re.match(r'^(https?|wss?|ftp)://', s, re.I)))
        domains = sorted(set(re.findall(r'(?i)\b(?:[a-z0-9-]+\.)+(?:com|cn|net|org|io|top|xyz)\b', ' '.join(strs))))
        paths = sorted(set(s for s in strs if s.startswith('/') and len(s) > 3 and ' ' not in s))
        sql = sorted(set(s for s in strs if re.match(r'^\s*(CREATE|INSERT|SELECT|UPDATE|DELETE|DROP|ALTER|PRAGMA)\b', s, re.I) and len(s) < 600))
        modinit = sorted(set(s for s in strs if re.search(r'(module_init|init_jsapis|register .* module|setObjectCreator)', s)))
        jsapi = sorted(set(s for s in strs if re.search(r'^(JS[A-Z][A-Za-z0-9_]+Proxy|_ZN\d+JS)', s)))
        keywords = ('dictation','Dictation','DICTATION','youdao','http','https','request','Request','timeout','error','fail','Error','json','JSON','sqlite','database','db','path','Path','dir','Dir','voice','tts','TTS','url','URL','host','Host','api','Api','log','Log','file','File','word','Word','unit','Unit','book','Book','record','Record')
        interesting = sorted(set(s for s in strs if any(k in s for k in keywords) and len(s) <= 400))
        report[p.split('/')[-1]] = dict(path=p, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
            string_count=len(raw), unique_strings=len(set(strs)), urls=urls, domains=domains,
            paths=paths, sql=sql, module_init=modinit, jsapi_strings=jsapi,
            interesting=interesting)
        tlines.append('===== %s bytes=%d sha256=%s strings=%d =====' % (os.path.basename(p), len(data), report[p.split('/')[-1]]['sha256'], len(raw)))
        tlines.append('-- URLs --'); tlines += urls
        tlines.append('-- DOMAINS --'); tlines += domains
        tlines.append('-- PATHS --'); tlines += paths
        tlines.append('-- SQL --'); tlines += sql
        tlines.append('-- MODULE_INIT --'); tlines += modinit
        tlines.append('-- JSAPI STRINGS --'); tlines += jsapi
        tlines.append('-- INTERESTING --'); tlines += interesting
    json.dump(report, open(outp,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
    open(txtp,'w',encoding='utf-8').write('\n'.join(tlines)+'\n')
    print('\n'.join(tlines[:80]))
    print('... total lines', len(tlines))

if __name__ == '__main__':
    main()
