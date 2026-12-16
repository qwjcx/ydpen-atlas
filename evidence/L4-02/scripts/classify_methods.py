#!/usr/bin/env python3
import sys, re, json, collections
pref=sys.argv[1]
rows=[]
for ln in open(pref+'_dynsym.tsv',encoding='utf-8'):
    p=ln.rstrip('\n').split('\t')
    if p[0]=='idx': continue
    rows.append(dict(i=int(p[0]),bind=int(p[1]),typ=int(p[2]),shndx=p[3],value=p[4],size=int(p[5]),name=p[6]))
dem=[l.rstrip('\n') for l in open(pref+'_demangled.txt',encoding='utf-8')]
named=[r for r in rows if r['name']]
for r,d in zip(named,dem): r['dem']=d
defs=[r for r in named if r['shndx']!='UND']
classes=['JSProxyVHuman','JSOtaProxy','JSCVPlayerProxy','JSCameraProxy','JScreenCastProxy','JSUploadAppLogProxy','JSVideoPlayerProxy','JSResourceProxy','JSStreamTTSProxy','JSPinnessProxy','JSProxy','JBatteryInfoProxy']
out={}
for c in classes:
    jq=set(); members=set(); objs=set()
    for r in defs:
        d=r['dem']
        if not d.startswith(c+'::') and not d.startswith('void '+c+'::') and not d.startswith('bool '+c+'::') and not d.startswith(c+'::') and (' '+c+'::') not in d: continue
        m=re.match(r'.*?\b'+c+r'::(~?[A-Za-z_][A-Za-z0-9_]*)\(', d)
        if not m: continue
        meth=m.group(1)
        if r['typ']==1: objs.add((meth,r['size'],r['value'])); continue
        if 'JQFunctionCallbackInfo&' in d.split('(')[-1] or d.endswith('(JQFunctionCallbackInfo&)'): jq.add(meth)
        elif c+'::'+meth+'(' in d and 'JQFunctionCallbackInfo' not in d: members.add(meth)
    out[c]=dict(jq_methods=sorted(jq), other_members=sorted(members), objects=sorted(objs))
    print('==',c,'jq',len(jq),'other',len(members),'objects',len(objs))
    print('   jq:',', '.join(sorted(jq)))
    print('   other:',', '.join(sorted(members)))
    print('   obj:',', '.join('%s[size=%d]'%(o[0],o[1]) for o in sorted(objs)))
json.dump(out,open(pref+'_methods_classified.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
