# -*- coding: utf-8 -*-
import os, re, struct, hashlib, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.join(HERE, '_work')
def strings(data, minlen=4):
    return [m.group().decode('latin1') for m in re.finditer(rb'[\x20-\x7e]{%d,}' % minlen, data)]
for fn in ['libbf.so','hal-audio','libfspTst_RK3326_Release.so','libyddal_base.so','libyddal_adapter.so']:
    p = os.path.join(W, fn); data = open(p,'rb').read()
    print('====', fn, len(data), hashlib.sha256(data).hexdigest())
    ss = strings(data)
    pat = re.compile(r'(speex|opus|flac|mad_|snd_|alsa|limiter|Lim|bf|beam|vad|VAD|wake|wakeup|resample|pcm|audio|Audio|opal|Opus|aec|AEC|kws|KWS|tts|TTS|ffmpeg|error|not found|unsupported)', re.I)
    seen=set(); hits=[]
    for s in ss:
        if pat.search(s) and s not in seen and len(s) < 160:
            seen.add(s); hits.append(s)
    for s in hits[:60]: print('  ', s)
