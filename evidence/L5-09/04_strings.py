#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""04_strings.py <x_dir> <out_json> — .so 可打印串与 URL/端点/JSAPI 关键字提取（脱敏：不输出疑似密钥值）。"""
import sys, os, re, json, hashlib, collections
root, outp = sys.argv[1], sys.argv[2]
rx_print = re.compile(rb'[\x20-\x7e]{6,}')
url_re = re.compile(r'(?:https?|wss?)://[^\s"\'<>]+')
dom_re = re.compile(r'\b(?:[a-z0-9-]+\.)+(?:youdao\.com|163\.com|netease\.com|aliyuncs\.com|aliyun\.com|amazonaws\.com|yd\.com|cn|com|net)(?::\d+)?(?:/[^\s"\'<>]*)?')
secret_like = re.compile(r'^[A-Za-z0-9+/_=\-]{24,}$')
res={}
for dp,dn,fn in os.walk(root):
    for f in sorted(fn):
        if not (f.endswith('.so') or f.endswith('.js.bin')): continue
        p=os.path.join(dp,f); rel=os.path.relpath(p,root).replace(os.sep,'/')
        b=open(p,'rb').read()
        strs=[m.group().decode('latin1') for m in rx_print.finditer(b)]
        offs=[m.start() for m in rx_print.finditer(b)]
        urls=[]; doms=[]; other=[]
        for s,o in zip(strs,offs):
            if url_re.search(s): urls.append((o,s[:300]))
            elif dom_re.search(s): doms.append((o,s[:300]))
            else: other.append((o,s))
        res[rel]={'sha256':hashlib.sha256(b).hexdigest(),'size':len(b),'strings':len(strs),'urls':urls,'domains':doms,'all':other,
                   'keywords':[ (o,s[:240]) for s,o in zip(strs,offs) if re.search(r'(?i)clouddisk|cloud_disk|jsapi|sync|upload|download|share|token|secret|sign|oauth|api/|/v\d',s)]}
json.dump(res, open(outp,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
for rel,r in res.items():
    print('===',rel,r['size'],r['sha256'][:16],'strings',r['strings'])
    u=sorted(set(s for _,s in r['urls'])); print('  urls(%d):'%len(u)); [print('   ',x[:160]) for x in u[:60]]
    dm=sorted(set(s for _,s in r['domains'])); print('  domains(%d):'%len(dm)); [print('   ',x[:160]) for x in dm[:40]]
    kw=collections.Counter(s for _,s in r['keywords']); print('  keywords', len(kw))