import sys, re, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_elf as A
# usage: python dump_bin_strings.py <dir-with-extracted-binaries>
tmp = sys.argv[1]
targets = ['hal-screen','screen_switch_nodrm','single_drm','drmdevice','input-event-handle','hynitron_touch.ko']
pat = re.compile(r'(?i)backlight|brightness|bl_power|/sys/|/dev/|drm|panel|screen|touch|hyn|esd|gpio|error|fail|usage|suspend|resume|ioctl|display|blank|unblank|setmode|power|debugfs')
for t in targets:
    p = os.path.join(tmp, t)
    ss = A.strings(p, 4)
    hits = [s for s in ss if pat.search(s)]
    print('='*10, t, 'total strings', len(ss), 'matched', len(hits))
    seen=set()
    for s in hits:
        if s in seen: continue
        seen.add(s); print(s)