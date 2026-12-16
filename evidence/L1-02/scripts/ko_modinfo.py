import sys, os, hashlib, struct, glob
if len(sys.argv) < 2:
    print('usage: ko_modinfo.py <rootfs>/system/lib/modules'); sys.exit(2)
d = sys.argv[1]
def modinfo(path):
    b = open(path,'rb').read()
    if b[:4] != b'\x7fELF': return None
    is64 = b[4]==2; le = b[5]==1
    end = '<' if le else '>'
    shoff = struct.unpack_from(end+'Q', b, 0x28)[0]
    shentsize, shnum, shstrndx = struct.unpack_from(end+'HHH', b, 0x3A)
    secs = [struct.unpack_from(end+'IIQQQQIIQQ', b, shoff+i*shentsize) for i in range(shnum)]
    shstr = secs[shstrndx]
    def sname(off):
        s = b[shstr[4]+off:]; return s.split(b'\x00',1)[0].decode('ascii','replace')
    out = {}
    order = []
    for s in secs:
        nm = sname(s[0])
        if nm == '.modinfo':
            data = b[s[4]:s[4]+s[5]]
            for rec in data.split(b'\x00'):
                if not rec: continue
                t = rec.decode('utf-8','replace')
                k = t.split('=',1)[0]
                out.setdefault(k, []).append(t)
                order.append(t)
    return out, order
for f in sorted(glob.glob(os.path.join(d,'*.ko'))):
    b = open(f,'rb').read()
    h = hashlib.sha256(b).hexdigest()
    r = modinfo(f)
    print('===== ' + os.path.basename(f) + ' size=' + str(len(b)) + ' sha256=' + h)
    if not r: print('  not ELF'); continue
    out, order = r
    for key in ['name','vermagic','depends','alias','parm','parmtype','license','description','author','srcversion','retpoline','intree','supported']:
        vals = out.get(key, [])
        if key == 'alias':
            print('  alias count=' + str(len(vals)))
            for v in vals[:6]: print('    ' + v)
            if len(vals)>6: print('    ... (+' + str(len(vals)-6) + ')')
        else:
            for v in vals: print('  ' + v)
    other = [t for t in order if t.split('=',1)[0] not in ('name','vermagic','depends','alias','parm','parmtype','license','description','author','srcversion','retpoline','intree','supported')]
    for t in other: print('  [other] ' + t)
