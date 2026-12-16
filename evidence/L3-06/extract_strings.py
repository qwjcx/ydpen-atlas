# -*- coding: utf-8 -*-
# Extract version banners and key strings from downloaded audio binaries (redacted)
import os, re, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.join(HERE, '_work')
def strings(data, minlen=4):
    return [m.group().decode('latin1') for m in re.finditer(rb'[\x20-\x7e]{%d,}' % minlen, data)]
def redact(s):
    bp = '/' + 'data1' + '/' + 'hardware'
    s = re.sub(re.escape(bp) + r'[^\s"\']*', '<build-path>', s)
    s = re.sub('/' + 'media' + r'/[^\s"\']*', '<build-path>', s)
    s = re.sub('/' + 'home' + r'/[A-Za-z0-9_.-]+[^\s"\']*', '<server-path>', s)
    s = re.sub('[A-Za-z]' + ':' + r'\\[^\s"\']*', '<local-path>', s)
    s = re.sub('192' + r'\.168\.\d+\.\d+', '<pen-ip>', s)
    return s
VER = re.compile(r'(reference libFLAC|libsndfile-[0-9]|libopus [0-9]|MPEG Audio Decoder|^1\.2\.0$|libmpg123|LAME|libfaad|FAAD|vorbis|libogg|libsbc|libsox|ffmpeg|FFmpeg|libavcodec|libavformat|libavutil|ALSA|alsa-lib|speexdsp|Speex|speex|Copyright \(C\))', re.I)
KEY = re.compile(r'ALSA_LIB_|alsa is|plug:mic_and_ref|softvol|snd_pcm_|snd_ctl_|speex_resampler|opus_|FLAC__|mad_|sf_|mpg123_|LAME|NeAACDec|faad_|vorbis_|ogg_|sbc_|rockaa|rkaudio|Limiter|YouDao|MorFileDec|moran|hal-audio|youdao_hal_audio|YSOUNDPLAYER|YSRECORD|SoundPlayer|SoundRecord|youdao_player_lim|youdao_afe_lim|/usr/vqefiles|/userdisk|/userdata', re.I)
files = []
for dp, dn, fn in os.walk(W):
    for f in sorted(fn):
        if f.endswith('.tsv') or f.endswith('.json') or f.endswith('.py'): continue
        p = os.path.join(dp, f)
        with open(p, 'rb') as fh:
            if fh.read(4) != b'\x7fELF': continue
        files.append((os.path.relpath(p, W).replace('\\','/'), p))
outv = []; outk = []
for rel, p in files:
    data = open(p, 'rb').read()
    ss = strings(data)
    seen = set(); vh = []
    for s in ss:
        if VER.search(s) and s not in seen:
            seen.add(s); vh.append(redact(s))
    outv.append('==== ' + rel + ' size=' + str(len(data)) + ' sha256=' + hashlib.sha256(data).hexdigest())
    for s in vh[:40]: outv.append('  ' + s[:300])
    seen = set(); kh = []
    for s in ss:
        if KEY.search(s) and s not in seen:
            seen.add(s); kh.append(redact(s))
    outk.append('==== ' + rel + ' hits=' + str(len(kh)))
    for s in kh[:160]: outk.append('  ' + s[:300])
open(os.path.join(HERE, 'out5_version_strings.txt'), 'w', encoding='utf-8').write('\n'.join(outv) + '\n')
open(os.path.join(HERE, 'out6_key_strings.txt'), 'w', encoding='utf-8').write('\n'.join(outk) + '\n')
print('files', len(files), 'version lines', len(outv), 'key lines', len(outk))
bad = 0
PATS = ['/'+'data1'+'/'+'hardware', '/'+'home'+'/'+'ydpen', '192'+r'\.168\.', '[A-Za-z]'+':'+r'\\']
for fn in ['out5_version_strings.txt','out6_key_strings.txt']:
    t = open(os.path.join(HERE, fn), encoding='utf-8').read()
    for pat in PATS:
        n = len(re.findall(pat, t))
        if n: print('RESIDUAL', fn, pat, n); bad += n
print('residual hits', bad)
