import json,sys
a=json.load(open(sys.argv[1],encoding='utf-8'))
kws=sys.argv[2:]
for k in kws:
    hits=[fn[:-7] for fn,v in a.items() if any(k==x or k in x for x in v['atoms'])]
    exact=[fn[:-7] for fn,v in a.items() if k in v['atoms']]
    print('%-30s exact(%d): %s' % (k, len(exact), ', '.join(exact) or '-'))