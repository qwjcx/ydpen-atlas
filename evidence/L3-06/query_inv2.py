import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
inv = json.load(open(os.path.join(HERE,'..','..','inventory.json'), encoding='utf-8'))
items = inv['items']
for pat in [r'speexdsp', r'libbf\.so', r'usr/bin/hal-audio', r'usr/bin/ffmpeg$', r'usr/bin/lame$', r'usr/bin/sox$', r'usr/bin/mpg123$', r'^usr/lib/mpg123/', r'gstreamer-1\.0/libgst(flac|alsa|pulseaudio|mpg123|opus|speex|vorbis|ogg|faad|aac|sbc)', r'pulse-14\.2/modules/module-(alsa|udev|bluetooth)', r'libyasr2', r'libfspTst']:
    rx = re.compile(pat)
    hits = [it for it in items if rx.search(it['p'])]
    print('==== ' + pat + ' -> ' + str(len(hits)))
    for it in hits[:25]:
        if it['t']=='f': print('  f %9s %s %s' % (it.get('s'), it.get('h','')[:16], it['p']))
        else: print('  l %s -> %s' % (it['p'], it.get('to','')))
