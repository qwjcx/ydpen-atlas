import json, collections
pre = json.load(open('evidence/L5-19/elf_report.json', encoding='utf-8'))
pairs = [('libbusiness_littlep.so','evidence/L5-19/inst_business_elf.json'), ('libjsapi_littlep.so','evidence/L5-19/inst_jsapi_elf.json')]
for pname, ipath in pairs:
    P = pre[pname]; I = json.load(open(ipath, encoding='utf-8'))
    pn = collections.Counter(s['name'] for s in P['dynsym'])
    in_ = collections.Counter(s['name'] for s in I['dynsym'])
    print('=====', pname, 'vs', I['file'])
    print(' sizes', P['size'], I['size'], 'delta', I['size']-P['size'])
    print(' dynsym', P['dynsym_count'], I['dynsym_count'], 'exp', P['exported_count'], I['exported_count'], 'imp', P['imported_count'], I['imported_count'])
    print(' needed equal?', P['needed'] == I['needed'], len(P['needed']), len(I['needed']))
    if P['needed'] != I['needed']:
        print('  only pre', sorted(set(P['needed'])-set(I['needed'])), 'only inst', sorted(set(I['needed'])-set(P['needed'])))
    print(' soname', P['soname'], I['soname'])
    print(' rpath kind pre', P['rpath_kind'], 'inst rpath', bool(I['rpath']), 'runpath', bool(I['runpath']))
    print(' sections pre', len(P['sections']), 'inst', len(I['sections']), 'same?', P['sections']==I['sections'])
    print(' only preset names', len(pn-in_), sorted((pn-in_).elements())[:15])
    print(' only inst names', len(in_-pn), sorted((in_-pn).elements())[:15])
    diff_size = [(s['name'], s['size']) for s in P['dynsym'] if any(t['name']==s['name'] and t['size']!=s['size'] for t in I['dynsym'])]
    print(' same-name size diffs', len(diff_size), diff_size[:10])
    print(' exported names equal (set)?', {s['name'] for s in P['dynsym'] if s['ndx']!='UND'} == {s['name'] for s in I['dynsym'] if s['ndx']!=0})
    # installed JS class methods
    if 'jsapi' in pname:
        mine = [s for s in I['dynsym'] if s['ndx']!=0 and s['name'].startswith('_ZN14JSLittlePProxy')]
        print(' installed JSLittlePProxy symbols', len(mine))
        for s in mine: print('   ', s['size'], s['name'])
