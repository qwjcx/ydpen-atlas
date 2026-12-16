import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
kws=sys.argv[2:]
for k in kws:
    hits=[]
    for fn,v in d.items():
        n=sum(1 for s in v['ascii'] if k in s) + sum(1 for s in v['cjk'] if k in s)
        if n: hits.append('%s(%d)'%(fn[:-7],n))
    print('%-34s %s' % (k, ', '.join(hits) or '-'))