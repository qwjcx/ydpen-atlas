import json,sys
a=json.load(open(sys.argv[1],encoding='utf-8'))
for kw in ['memowords','home_memowords_update','buttonEvent','rlogs','logSpy','module_key','memowords_update']:
    print('==',kw)
    for fn,v in a.items():
        hits=[x for x in v['atoms'] if kw in x]
        if hits: print('  ',fn.replace('.js.bin',''),hits[:12])