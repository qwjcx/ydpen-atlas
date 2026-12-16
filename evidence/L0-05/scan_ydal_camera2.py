import os,re,subprocess
root='.'
def strs(p):
    d=open(p,'rb').read()
    return [m.group().decode(errors='ignore') for m in re.finditer(rb'[ -~]{4,}', d)]
print('=== hal-ccamera all strings ===')
for s in strs('usr/bin/hal-ccamera'): print(s[:200])
print('=== libyddal_business.so camera-related strings ===')
ss=strs('oem/YoudaoDictPen/output/libs/libyddal_business.so')
print('total strings',len(ss))
for s in sorted(set(ss)):
    if '/data1/' in s: continue
    if re.search(r'camera|TakePicture|Takepicture|takepicture|YCcCamera|hal-c|video\d|/dev/video|rkaiq|rkisp|share', s, re.I):
        print(s[:200])
print('=== libyddal_business.so needs ===')
print(subprocess.run(['readelf','-d','oem/YoudaoDictPen/output/libs/libyddal_business.so'],capture_output=True,text=True).stdout[:1500])