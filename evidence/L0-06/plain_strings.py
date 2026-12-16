import sys, re
data = open(sys.argv[1],'rb').read()
pat = re.compile(sys.argv[2])
out = []
for m in re.finditer(rb'[\x20-\x7e]{3,}', data):
    s = m.group().decode('latin1')
    if s.startswith('_Z') or '_ZN' in s: continue
    if pat.search(s): out.append(s)
seen=set(); n=0
for s in out:
    if s in seen: continue
    seen.add(s); print(s[:260]); n+=1
    if n>=int(sys.argv[3]): break
print('unique', len(seen))