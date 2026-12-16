import csv, os, collections, json
HERE = os.path.dirname(os.path.abspath(__file__))
rd = list(csv.DictReader(open(os.path.join(HERE,'out3_reverse_deps.tsv'),encoding='utf-8'),delimiter='\t'))
for so in ['libasound.so.2','libspeex.so.1','libFLAC.so.8']:
    r = [x for x in rd if x['soname']==so][0]
    print('====', so, r['dependents_count']); print(r['dependents'])
rows = {r['path']: r for r in csv.DictReader(open(os.path.join(HERE,'_work','l306_elfscan.tsv'),encoding='utf-8'),delimiter='\t')}
for p in ['usr/bin/hal-audio','oem/YoudaoDictPen/output/libs/libbf.so','oem/YoudaoDictPen/output/libs/libfspTst_RK3326_Release.so','oem/YoudaoDictPen/output/libs/libyddal_base.so']:
    r = rows.get(p); print('====', p, r['size'] if r else None); print('  NEEDED:', r['needed'] if r else '')
print('==== dependents of libbf.so:', [r['path'] for r in rows.values() if 'libbf.so' in r['needed'].split(';')])
print('==== dependents of libfspTst:', [r['path'] for r in rows.values() if any(n.startswith('libfspTst') for n in r['needed'].split(';'))])
audio = json.load(open(os.path.join(HERE,'_work','l306_audio_exports.json'),encoding='utf-8'))
c = collections.Counter()
for p in audio:
    parts = p.split('/')
    c['/'.join(parts[:2]) if parts[0]!='usr' or parts[1] not in ('lib','bin','share') else '/'.join(parts[:3])] += 1
print('==== 74 breakdown'); [print(' ', k, v) for k,v in sorted(c.items())]
