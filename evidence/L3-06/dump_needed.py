# -*- coding: utf-8 -*-
import os, csv, sys
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.join(HERE, '_work')
rows = {r['path']: r for r in csv.DictReader(open(os.path.join(W,'l306_elfscan.tsv'), encoding='utf-8'), delimiter='\t')}
want = ['oem/YoudaoDictPen/output/SoundPlayer','oem/YoudaoDictPen/output/SoundRecord',
        'oem/YoudaoDictPen/output/libs/libyddal_common_soundplayer.so','oem/YoudaoDictPen/output/libs/libyddal_common_soundrecord.so',
        'oem/YoudaoDictPen/output/libs/libytts.so','oem/YoudaoDictPen/output/libs/libyoudao_afe_lim.so',
        'usr/lib/libydhal_devices.so','etc/miniapp/jsapis/libjsapi_export_core.so','usr/lib/libavcodec.so.58.134.100',
        'usr/lib/libavformat.so.58.76.100','usr/lib/libasound.so.2.0.0','usr/lib/librockaa.so',
        'usr/lib/alsa-lib/libasound_module_pcm_rockaa.so','usr/lib/alsa-lib/libasound_module_rate_speexrate.so']
out = []
for w in want:
    r = rows.get(w)
    if not r: out.append('MISSING ' + w); continue
    out.append('==== ' + w)
    out.append('  soname: ' + r['soname'] + '  size=' + r['size'] + ' sha256=' + r['sha256'])
    out.append('  dynsym_total=' + r['dynsym_total'] + ' defined=' + r['defined'] + ' undefined=' + r['undefined'])
    for n in r['needed'].split(';'):
        out.append('  NEEDED ' + n)
open(os.path.join(HERE,'out8_needed_detail.txt'),'w',encoding='utf-8').write('\n'.join(out)+'\n')
print('\n'.join(out))
