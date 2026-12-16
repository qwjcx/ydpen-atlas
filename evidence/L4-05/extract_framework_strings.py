#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract printable ASCII runs (>=3 chars) from the miniapp framework js.bin files and record hashes."""
import sys, os, re, hashlib, json
def main():
    bindir, outdir = sys.argv[1], sys.argv[2]
    names = ['js-framework.min.bin', 'jsfm-nvue.js.bin', 'jsfm-service.js.bin']
    meta = []
    for fn in names:
        p = os.path.join(bindir, fn)
        b = open(p, 'rb').read()
        sha = hashlib.sha256(b).hexdigest()
        strs = re.findall(rb'[ -~]{3,}', b)
        outp = os.path.join(outdir, fn + '.strings.txt')
        with open(outp, 'w', encoding='utf-8') as f:
            for s in strs: f.write(s.decode('latin1') + '\n')
        meta.append({'file': fn, 'bytes': len(b), 'sha256': sha, 'printable_runs_ge3': len(strs)})
        print(fn, len(b), sha, 'runs', len(strs))
    json.dump({'source': 'device snapshot /etc/miniapp/resources/framework/*.js.bin', 'note': 'QuickJS bytecode; derived ASCII strings only, binary not redistributed', 'files': meta}, open(os.path.join(outdir, 'framework_bins.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if __name__ == '__main__': main()