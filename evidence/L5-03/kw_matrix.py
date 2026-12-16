import json,sys,re,collections
a=json.load(open(sys.argv[1],encoding='utf-8'))
kws=['$service_proxy','$falcon','reciter','Reciter','memWords','MemWords','wordbook','Wordbook','WordBook','soundPlayer','SoundPlayer','httpbridge','getHttpBridgeManager','httpBridge','HttpBridge','isUsingTestMode','test','appKey','appSecret','secretKey','keyId','token','pmToken','packageToken','getStore','sqlite','download','upload','http','request','getSignFacade','scanMethod','ScanMethod','useOcr','useOCR','network','isOnline','$jump','$toast']
for kw in kws:
    mods=[fn for fn,v in a.items() if kw in v['atoms']]
    print('%-22s %2d  %s' % (kw,len(mods),', '.join(m[:-7] if m.endswith('.js.bin') else m for m in mods[:20])))