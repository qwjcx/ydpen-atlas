import collections, json
p='evidence/L4-02/raw/pen_app_atom_scan.txt'
apps={}
for ln in open(p,encoding='utf-8',errors='replace'):
    ln=ln.rstrip('\n')
    if not ln.startswith('APP|'): continue
    parts=ln.split('|')
    if len(parts)<4: continue
    apps[parts[1]]=(parts[2], [a for a in parts[3].split(',') if a])
atom2apps=collections.defaultdict(list)
for aid,(name,atoms) in apps.items():
    for a in atoms: atom2apps[a].append(name+'('+aid[-4:]+')')
for a in sorted(atom2apps):
    print('%-28s %2d  %s'%(a,len(atom2apps[a]),', '.join(sorted(atom2apps[a]))))
print('apps',len(apps))
