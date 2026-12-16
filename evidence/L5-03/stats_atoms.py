import json,sys
a=json.load(open(sys.argv[1],encoding='utf-8'))
def mods(kw): return [fn for fn,v in a.items() if kw in v['atoms']]
for kw in ['created','beforeDestroy','render','staticRenderFns','_scopeId','_compiled','_withStripped','__file','__KEYFRAMES','watch','computed','methods','mixins','pageShowing','loadRootPage']:
    print(kw, len(mods(kw)))
r=set(mods('render')); s2=set(mods('staticRenderFns'))
print('render not staticRenderFns', sorted(x.replace('.js.bin','') for x in r-s2))
print('staticRenderFns not render', sorted(x.replace('.js.bin','') for x in s2-r))
c=set(mods('created'))
print('created count',len(c))
bd=set(mods('beforeDestroy')); print('beforeDestroy count',len(bd))
# vue src files
import re
files=set()
for fn,v in a.items():
    for x in v['atoms']:
        if x.endswith('.vue') or x.endswith('.js') and '/' in x and x.startswith('src/'): files.add(x)
print('src files',len(files))
for f in sorted(files): print('  ',f)
# scopeIds
scope=set()
for fn,v in a.items():
    for x in v['atoms']:
        m=re.search(r'data-v-[0-9a-f]{8}', x)
        if m: scope.add(m.group(0))
print('scopeIds',len(scope))