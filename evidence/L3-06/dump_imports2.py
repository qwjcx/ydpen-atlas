import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
a = json.load(open(os.path.join(HERE,'_work','l306_audio_exports.json'), encoding='utf-8'))
for k, rx in [('oem/YoudaoDictPen/output/SoundRecord', r'(Speex|Record|Asr|ASR|Audio|audio|YFollow|Yapp|Codec|Hal|hal|Vad|VAD|Silence|Wake|wake)'),
              ('oem/YoudaoDictPen/output/SoundPlayer', r'(Speex|Player|Audio|audio|Codec|Hal|hal|Lim|Ffmpeg|Fmpeg|Tts|TTS|Stream|Decode|Output)')]:
    d = a.get(k)
    print('====', k)
    for n in sorted(set(d['imported'])):
        if re.search(rx, n): print(' ', n)
