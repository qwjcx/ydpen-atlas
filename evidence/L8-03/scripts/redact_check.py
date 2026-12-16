import os,re,sys
HERE=os.path.dirname(os.path.abspath(__file__)); BUCKET=os.path.dirname(HERE); ATLAS=os.path.dirname(os.path.dirname(BUCKET))
TARGETS=[os.path.join(ATLAS,'docs','L8-03-凭据硬编码态.md')]
for root,dirs,files in os.walk(BUCKET):
    dirs[:]=[d for d in dirs if d not in ('work','__pycache__')]
    for f in files:
        if f in ('redact_check.txt',): continue
        p=os.path.join(root,f)
        if os.path.abspath(p)==os.path.abspath(__file__): continue
        TARGETS.append(p)
CHECKS=[
 ('drive_path', re.compile(r'(?<![A-Za-z0-9])[A-Za-z]:[\\/]')),
 ('rfc1918_ip', re.compile(r'\b192\.168\.\d{1,3}\.\d{1,3}\b|\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b|\b172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}\b')),
 ('private_key', re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----')),
 ('sn_like', re.compile(r'\bMEB0[0-9A-Za-z]{5,}')),
 ('build_path', re.compile(r'/data1/hardware')),
 ('server_home', re.compile(r'/home/ydpen')),
 ('cred_13_sym', re.compile(r'(?<![A-Za-z0-9@#$%^&*!~+_\-])[A-Za-z0-9@#$%^&*!~+_\-]{13}(?![A-Za-z0-9@#$%^&*!~+_\-])')),
 ('token_32_alnum', re.compile(r'(?<![A-Za-z0-9])[A-Za-z0-9]{32}(?![A-Za-z0-9])')),
 ('token_16_hex', re.compile(r'(?<![0-9A-Za-z])[0-9a-f]{16}(?![0-9A-Za-z])')),
 ('assignment_value', re.compile(r'(?i)(appkey|appsecret|secretkey|dictpen_keyid|apikey|api_key)\s*[:=]\s*["\']?(?!\[|REDACTED|<|\*|%s|\$|placeholder)[A-Za-z0-9+/=@#$%^&*!_-]{8,}')),
]
hits=[]; scanned=0
for p in TARGETS:
    if not os.path.isfile(p): continue
    try: t=open(p,encoding='utf-8',errors='replace').read()
    except Exception: continue
    scanned+=1
    for name,rx in CHECKS:
        for m in rx.finditer(t):
            frag=m.group(0)
            if name=='cred_13_sym' and (not ('@' in frag or '#' in frag) or 'A-Z' in frag or '0-9' in frag or frag.endswith('.so')): continue
            if name=='token_32_alnum' and not (any(c.islower() for c in frag) and any(c.isupper() for c in frag) and any(c.isdigit() for c in frag)): continue
            if name=='token_16_hex' and not any(c in 'abcdef' for c in frag): continue
            line=t.count('\n',0,m.start())+1
            hits.append((os.path.relpath(p,ATLAS),line,name,len(frag)))
print('scanned=%d hits=%d'%(scanned,len(hits)))
from collections import Counter
print('by_type',dict(Counter(h[2] for h in hits)))
for h in hits[:60]: print('HIT',h[0],'L'+str(h[1]),h[2],'len='+str(h[3]))
sys.exit(1 if hits else 0)