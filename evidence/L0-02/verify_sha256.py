import hashlib, os, sys, time
base = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'fw_dump'))
sums = {}
for line in open(os.path.join(base,'SHA256SUMS'), encoding='utf-8'):
    h, name = line.strip().split(None, 1)
    sums[name] = h
t0=time.time(); ok=0; bad=0
for name,h in sums.items():
    p=os.path.join(base, name)
    d=hashlib.sha256()
    with open(p,'rb') as f:
        while True:
            b=f.read(8*1024*1024)
            if not b: break
            d.update(b)
    got=d.hexdigest()
    status='OK' if got==h else 'MISMATCH'
    if got==h: ok+=1
    else: bad+=1
    print(f'{status}  {got}  {name}  size={os.path.getsize(p)}')
print(f'# total={len(sums)} ok={ok} mismatch={bad} elapsed_s={time.time()-t0:.1f}')