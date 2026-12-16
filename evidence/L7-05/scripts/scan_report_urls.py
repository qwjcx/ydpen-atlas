import os,re
R=os.environ['ROOTFS_X']
RX=re.compile(rb'https?://[\x21-\x7e]{4,160}')
kw=re.compile(r'(?i)log|report|upload|track|monitor|stat|collect|apm|event|analy|buried|beacon|sentry|crash')
uniq={}
for dp,dn,fn in os.walk(R):
    for f in fn:
        p=os.path.join(dp,f)
        if os.path.islink(p): continue
        try:
            if os.path.getsize(p)>15*1024*1024: continue
            b=open(p,'rb').read()
        except OSError: continue
        if b'http' not in b: continue
        for m in RX.finditer(b):
            s=m.group().decode('latin-1')
            s=s.split('"')[0].split("'")[0]
            if kw.search(s):
                key=s[:150]
                uniq.setdefault(key, set()).add(os.path.relpath(p,R))
for k in sorted(uniq):
    files=sorted(uniq[k])[:3]
    print(k, '||', ','.join(files))