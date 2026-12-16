import hashlib, os, re
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.join(here, 'rootfs')
names = ['usr__bin__hal-battery','usr__bin__hal-rtc','usr__bin__input-event-daemon','usr__bin__input-event-handle','usr__bin__safepowerdown','usr__bin__msleep','usr__bin__system_sleep_wakeup','usr__bin__system_power_off','usr__bin__system_post_wakeup']
kw = re.compile(r'(batt|charg|power|supply|rk817|rk808|rtc|alarm|sleep|suspend|wake|idle|temp|therm|capacity|voltage|current|health|status|offline|sysfs|/sys/|/proc/|/tmp/|/userdata|/data/|/usr/|usage|Usage|help|error|fail|timeout|screen|onoff|boost|otg|pmic|irq)', re.I)
out = []
for n in names:
    p = os.path.join(root, n)
    if not os.path.exists(p): continue
    b = open(p, 'rb').read()
    out.append('=== %s ===' % n)
    out.append('size=%d sha256=%s' % (len(b), hashlib.sha256(b).hexdigest()))
    if b[:4] == b'\x7fELF':
        out.append('ELF class=%d endian=%d type=%d machine=%d' % (b[4], b[5], int.from_bytes(b[16:18], 'little'), int.from_bytes(b[18:20], 'little')))
        seen = set()
        for s in re.findall(rb'[ -~]{4,}', b):
            t = s.decode('ascii', 'ignore')
            if t in seen: continue
            seen.add(t)
            if kw.search(t): out.append('  S: ' + t[:200])
    out.append('')
open(os.path.join(here, 'out_binaries_meta_strings.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
print('ok', len(out))