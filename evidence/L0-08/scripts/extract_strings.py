#!/usr/bin/env python3
"""Extract printable ASCII strings from a binary; optional JSProxy symbol summary.
Usage: extract_strings.py <binary> <out_dir>
"""
import re, sys, os, hashlib

def strings(data, minlen=4):
    return [s.decode('ascii','replace') for s in re.findall(rb'[\x20-\x7e]{%d,}' % minlen, data)]

def main():
    if len(sys.argv) < 3:
        print(__doc__); return 1
    src, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    data = open(src, 'rb').read()
    ss = strings(data)
    name = os.path.basename(src)
    with open(os.path.join(outdir, name + '.strings.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(ss) + '\n')
    print(name, len(ss), 'sha256=' + hashlib.sha256(data).hexdigest())
    if name == 'libjsapi_export_core.so':
        for cls in ('JSWifiProxy','JSBlueToothProxy','JSLteProxy'):
            members = {}
            for line in ss:
                m = re.match(r'_ZN(\d+)' + cls + r'(\d+)([A-Za-z0-9_]+)', line)
                if not m:
                    continue
                n = int(m.group(2)); nm = m.group(3)[:n]
                if 'JQFunctionCallbackInfo' in line:
                    members[nm] = 'method'
                elif nm.startswith('on') or nm in ('OnGCCollect','initObserver'):
                    members.setdefault(nm, 'callback')
            names = sorted(members)
            print(cls, len(names), ' '.join(names))
    return 0

if __name__ == '__main__':
    sys.exit(main())
