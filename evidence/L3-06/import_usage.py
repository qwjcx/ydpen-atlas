# -*- coding: utf-8 -*-
import os, json, re, collections
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.join(HERE, '_work')
audio = json.load(open(os.path.join(W,'l306_audio_exports.json'), encoding='utf-8'))
def users(pfx, limit=30):
    out = []
    for p, d in sorted(audio.items()):
        hits = sorted(set(n for n in d['imported'] if re.match(pfx, n)))
        if hits: out.append((p, len(hits), hits[:6]))
    return out[:limit]
lines = []
for pfx in [r'^snd_pcm_open$', r'^snd_pcm_(writei|readi)$', r'^snd_pcm_hw_params$', r'^snd_ctl_open$', r'^avcodec_', r'^avformat_', r'^swr_', r'^sws_', r'^opus_', r'^speex_', r'^FLAC__stream_(decoder|encoder)_', r'^mad_', r'^mpg123_', r'^lame_', r'^sf_', r'^vorbis_synthesis$', r'^ogg_stream_', r'^sbc_', r'^rockaa_', r'^rkaudio_', r'^YouDao(Afe|Player)Lim_', r'^_ZN13YDALCOMMONAPI']:
    u = users(pfx)
    lines.append('==== importers of ' + pfx + '  (' + str(len(u)) + ' shown)')
    for p, n, h in u:
        lines.append('  %-70s %3d  %s' % (p, n, ','.join(h)))
# SoundPlayer/SoundRecord audio-related imports
for p in ['oem/YoudaoDictPen/output/SoundPlayer','oem/YoudaoDictPen/output/SoundRecord','usr/lib/libydhal_devices.so','oem/libs/libyddal_common_soundplayer.so','oem/libs/libyddal_common_soundrecord.so','oem/libs/libyddal_adapter.so']:
    key = [k for k in audio if k.endswith(p.split('/')[-1]) and (p.startswith('usr') == k.startswith('usr'))]
    for k in key[:1]:
        im = audio[k]['imported']
        sel = [n for n in im if re.search(r'^(snd_|av|swr|opus|speex|FLAC|mad_|mpg123|lame|sf_|vorbis|ogg_|sbc_|rockaa|rkaudio_|YouDao|pcm_|_ZN13YDALCOMMONAPI|_ZN11YADAPTERAPI7YFfmpeg|_ZN13YDAL)', n)]
        lines.append('==== audio-ish imports of ' + k + ' (' + str(len(sel)) + ' of ' + str(len(im)) + ')')
        lines.append('  ' + ', '.join(sorted(set(sel))[:120]))
open(os.path.join(HERE,'out10_import_usage.txt'),'w',encoding='utf-8').write('\n'.join(lines)+'\n')
print('lines', len(lines))
