# -*- coding: utf-8 -*-
# Enumerate audio-related inventory items (files + links) from inventory.json
import json, re, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
INV = os.path.join(HERE, '..', '..', 'inventory.json')
inv = json.load(open(INV, encoding='utf-8'))
pat = re.compile(r'(speex|opus|flac|libmad|sndfile|asound|alsa|afe_lim|player_lim|soundplayer|soundrecord|/SoundPlayer|/SoundRecord|librockaa|rkaudio|libytts|rockaa_|/speex|libavcodec|libavformat|libavutil|libswresample|libmpg123|libmp3lame|libfaad|libogg|libvorbis|libsbc|libpulse|pulseaudio|bluealsa)', re.I)
rows = [it for it in inv['items'] if pat.search(it['p'])]
f = [it for it in rows if it['t'] == 'f']
l = [it for it in rows if it['t'] == 'l']
with open(os.path.join(HERE, 'audio_inventory.tsv'), 'w', encoding='utf-8') as out:
    out.write('type\tsize\tmode\tsha256\tpath\tlink_target\n')
    for it in sorted(rows, key=lambda x: x['p']):
        out.write('%s\t%s\t%s\t%s\t%s\t%s\n' % (it['t'], it.get('s',''), it.get('m',''), it.get('h',''), it['p'], it.get('to','')))
print('files', len(f), 'links', len(l), 'bytes', sum(int(x.get('s',0)) for x in f))
print('inventory totals: files', inv['files'], 'links', inv['links'], 'bytes', inv['bytes'], 'items', len(inv['items']))
for it in sorted(f, key=lambda x: -int(x.get('s',0)))[:40]:
    print(it['s'], it['h'][:16], it['p'])
