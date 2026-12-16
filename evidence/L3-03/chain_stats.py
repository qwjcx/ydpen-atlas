#!/usr/bin/env python3
import os,json,csv,collections,re
D=os.path.dirname(os.path.abspath(__file__))
meta=json.load(open(os.path.join(D,'elf_meta.json'),encoding='utf-8'))
g=json.load(open(os.path.join(D,'dep_graph.json'),encoding='utf-8'))
e=json.load(open(os.path.join(D,'sym_edges.json'),encoding='utf-8'))
print('edges among libs (DT_NEEDED):',sum(len(v) for v in g['direct_edges_among_21'].values()))
print('total needed:',sum(len(meta[f]['needed']) for f in meta))
print('symbol-resolution edges:',len(e),'resolved symbol refs:',sum(x['count'] for x in e))
ext=g['external_consumers']
rows=open(os.path.join(D,'revdeps_rootfs.tsv'),encoding='utf-8').read().splitlines()[1:]
print('revdep rows:',len(rows),'self lib rows:',sum(1 for r in rows if r.startswith('oem/YoudaoDictPen/output/libs/libyd')))
cons=[r.split('\t')[0] for r in rows if not r.startswith('oem/YoudaoDictPen/output/libs/libyd')]
cats=collections.Counter()
for c in cons:
    if c.startswith('usr/bin/'): cats['usr/bin']+=1
    elif c.startswith('usr/lib/'): cats['usr/lib']+=1
    elif c.startswith('etc/miniapp/'): cats['etc/miniapp']+=1
    elif c.startswith('oem/secondary/'): cats['oem/secondary']+=1
    elif c.startswith('oem/YoudaoDictPen/output/'): cats['oem output binaries']+=1
    else: cats['other']+=1
print('external consumers:',len(cons),dict(cats))
print('usr/lib:',[c for c in cons if c.startswith('usr/lib/')])
print('oem binaries:',[c for c in cons if c.startswith('oem/YoudaoDictPen/output/')])
print('etc/oem secondary:',[c for c in cons if c.startswith('etc/miniapp/') or c.startswith('oem/secondary/')])
# selected chain excerpts
idx={(x['consumer'],x['provider']):x['symbols'] for x in e}
def pick(c,p,pat,limit=12):
    ss=[s for s in idx.get((c,p),[]) if re.search(pat,s)]
    print(f'--- {c} <- {p} /{pat}/ {len(ss)}')
    for s in ss[:limit]: print('   ',s[:170])
pick('libyddal_business_core.so','libyddal_adapter_core.so','YBrightnessAdapter',14)
pick('libyddal_business_core.so','libyddal_adapter_core.so','YVolumeAdapter',14)
pick('libyddal_business_core.so','libyddal_adapter_core.so','YWifiAdapter',14)
pick('libyddal_adapter_core.so','libydhal_devices.so','yd_hal_',40)
pick('libyddal_adapter.so','libydhal_devices.so','yd_hal_',20)
pick('libyddal_adapter_core.so','libydhal_ota.so','',20)
pick('libyddal_business_core.so','libyddal_base_ipc.so','YUbus',12)
pick('libyddal_common_soundplayer.so','libyddal_base_ipc.so','YUbus',12)
pick('libyddal_business.so','libyddal_adapter.so','YAudio|YRecord|YFollow|YPin',20)
pick('libyddal_business_core.so','libyddal_adapter_core.so','YButtonEvent|YHeadSet|YOta|YGsensor|YSystemInfo',20)
