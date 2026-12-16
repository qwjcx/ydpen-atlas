import sys, re, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_elf as A
from collections import defaultdict
path=sys.argv[1]
syms=A.dynsyms(path)
cl=defaultdict(list)
for n,i,sh,v,sz in syms:
    m=re.match(r'_ZN(\d+)(JS[A-Za-z0-9]+Proxy)(\d+)([A-Za-z0-9_]+)ER22JQFunctionCallbackInfo', n)
    if m: cl[m.group(2)].append(m.group(4))
print('classes with JQFunctionCallbackInfo methods:', len(cl))
for k in sorted(cl): print(k, len(cl[k]), ','.join(sorted(cl[k])))
print('--- JSBrightnessProxy defined symbols')
for n,i,sh,v,sz in syms:
    if 'JSBrightnessProxy' in n and sh!=0: print(n, sz)
print('--- short brightness/screen strings')
pat=re.compile(r'^(getBrightness|setBrightness|screenOnOff|keepScreenOn|getScreenState|getTpUpdateStatus|startAlwaysScreenOn|stopAlwaysScreenOn|onBrightnessChange|onBrightnessValueChanged|onScreenStatusChanged|onTpUpdateResult|Brightness|brightness|brightness_proxys)$')
seen=set()
for s in A.strings(path,3):
    if pat.match(s) and s not in seen:
        seen.add(s); print('STR', s)
for s in A.strings(path,3):
    if 'rightness' in s and len(s)<40 and s not in seen: seen.add(s); print('S', repr(s))