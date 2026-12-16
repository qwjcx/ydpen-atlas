import sys, re
libdir = sys.argv[1]
for nm in sys.argv[2:]:
    data=open(libdir+nm,'rb').read()
    ss=re.findall(rb'[ -~]{6,}', data)
    out=[]
    for b in ss:
        s=b.decode('ascii','ignore')
        if re.search(r'(?i)key|token|secret|password|credential', s): continue
        out.append(s)
    print('====', nm, 'strings', len(ss), 'kept', len(out))
    for s in out[:40]: print('   ', s[:160])