import json,sys
a=json.load(open(sys.argv[1],encoding='utf-8'))
n=0
for fn,v in sorted(a.items()):
    if v['wide']:
        print('==',fn,len(v['wide']))
        for w in v['wide']: print('   ',w[:200])
        n+=len(v['wide'])
print('TOTAL',n)