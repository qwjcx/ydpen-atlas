# -*- coding: utf-8 -*-
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))
def redact(s):
    s = re.sub('/' + 'data1' + '/' + 'hardware' + r'[^\s"\']*', '<build-path>', s)
    s = re.sub('/' + 'media' + r'/[^\s"\']*', '<build-path>', s)
    s = re.sub('/' + 'home' + r'/[A-Za-z0-9_.-]+[^\s"\']*', '<server-path>', s)
    s = re.sub('192' + r'\.168\.\d+\.\d+', '<pen-ip>', s)
    return s
def strings(data, minlen=4):
    return [m.group().decode('latin1') for m in re.finditer(rb'[\x20-\x7e]{%d,}' % minlen, data)]
out = []
for fn, pat in [('libasound.so.2.0.0', r'ALSA_LIB_|alsa is|dmic|DMIC|ADD_GAIN|softvol|mic_and_ref|Compiled on|ALSA sound|Configured|alsa-lib|^1\.[0-9]+\.[0-9]+$|^[0-9]+\.[0-9]+\.[0-9]+$'),
                ('alsa-lib/libasound_module_rate_speexrate.so', r'speex|alsa_lib_resampler|quality|rate|Compiled|version')]:
    p = os.path.join(HERE, '_work', fn)
    data = open(p,'rb').read()
    ss = strings(data, 3)
    seen=set(); hits=[]
    for s in ss:
        if re.search(pat, s, re.I) and s not in seen:
            seen.add(s); hits.append(redact(s))
    out.append('==== ' + fn + ' hits=' + str(len(hits)))
    for s in hits[:120]: out.append('  ' + s[:250])
open(os.path.join(HERE,'out11_asound_custom_strings.txt'),'w',encoding='utf-8').write('\n'.join(out)+'\n')
print('\n'.join(out)[:6000])
