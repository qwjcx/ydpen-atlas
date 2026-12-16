import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
a = json.load(open(os.path.join(HERE,'_work','l306_audio_exports.json'), encoding='utf-8'))
for k in ['oem/YoudaoDictPen/output/SoundRecord','oem/YoudaoDictPen/output/SoundPlayer']:
    d = a.get(k)
    print('====', k, 'imports', len(d['imported']) if d else None)
    if d:
        names = sorted(set(d['imported']))
        for n in names[:140]: print(' ', n)
