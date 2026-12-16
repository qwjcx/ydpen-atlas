import re,sys
for p in sys.argv[1:]:
    d=open(p,'rb').read()
    ss=[m.group().decode('latin1') for m in re.finditer(rb'[\x20-\x7e]{4,}',d)]
    print('=====',p.split(chr(92))[-1], len(ss))
    kw=re.compile(r'(photograph|Photograph|PHOTOGRAPH|TtsCreater|TTS|tts|ocr|Ocr|OCR|requestData|baseUrl|initObserver|OnRequestDataResult|onRequestTtsResult|requestTts|module_init|jsapi|JSAPI|src/|/reading|http|ws://|wss://|appKey|secret)', re.I)
    seen=set()
    for s in ss:
        if kw.search(s) and len(s)<160 and s not in seen:
            seen.add(s); print('  ', s)