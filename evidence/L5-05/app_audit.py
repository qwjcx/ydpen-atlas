#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-05 app_audit.py - .amr (ZIP) 结构与 manifest/cert 对账。用法: app_audit.py <8001657592345846.amr> [out.txt]"""
import sys, zipfile, json, hashlib, os, collections

def main():
    p = sys.argv[1]
    z = zipfile.ZipFile(p)
    data = open(p, 'rb').read()
    L = []
    def out(s=''):
        L.append(s); print(s)
    out('file=%s bytes=%d sha256=%s' % (os.path.basename(p), len(data), hashlib.sha256(data).hexdigest()))
    names = z.namelist()
    infos = z.infolist()
    out('members=%d' % len(names))
    ext = collections.Counter(os.path.splitext(n)[1].lstrip('.').lower() or '(none)' for n in names)
    out('exts=' + json.dumps(dict(ext), sort_keys=True))
    top = collections.Counter(n.split('/')[0] if '/' in n else '(root)' for n in names)
    out('topdirs=' + json.dumps(dict(top), sort_keys=True))
    out('dup_names=%d abs_or_dotdot=%d backslash=%d zip64=%s testzip_bad=%s' % (
        len(names) - len(set(names)), sum(1 for n in names if n.startswith('/') or '..' in n.split('/')),
        sum(1 for n in names if chr(92) in n), any(i.file_size >= 0xffffffff for i in infos), z.testzip()))
    m = json.loads(z.read('manifest.json'))
    out('manifest bytes=%d sha256=%s' % (len(z.read('manifest.json')), hashlib.sha256(z.read('manifest.json')).hexdigest()))
    out('manifest keys=' + ','.join(m.keys()))
    out('appName=%s version=%s appid=%s icon=%s' % (m.get('appName'), m.get('version'), m.get('appid'), m.get('icon')))
    out('quickjs=%s meta=%s' % (json.dumps(m.get('quickjs'), ensure_ascii=False), json.dumps(m.get('meta'), ensure_ascii=False)))
    pr = m.get('props') or {}
    out('props keys=' + ','.join(pr.keys()))
    ad = pr.get('addDesktop') or {}
    out('props.supportUnInstall=%s addDesktop keys=%d true=%s' % (pr.get('supportUnInstall'), len(ad), ','.join(k for k,v in ad.items() if v)))
    out('props.Icons entries=%d' % len(pr.get('Icons') or {}))
    cert = m.get('cert') or {}
    out('cert entries=%d sum_size=%d' % (len(cert), sum(v.get('size', 0) for v in cert.values())))
    exts = collections.Counter(os.path.splitext(k)[1].lstrip('.').lower() for k in cert)
    out('cert exts=' + json.dumps(dict(exts), sort_keys=True))
    out('cert arm64_paths=' + ','.join(sorted(k for k in cert if 'arm64' in k)))
    miss = [k for k in cert if k not in names]
    mism = []
    ok = 0
    for k, v in cert.items():
        if k not in names: continue
        b = z.read(k)
        if len(b) == v.get('size') and hashlib.md5(b).hexdigest() == v.get('md5'): ok += 1
        else: mism.append(k)
    out('cert_missing_in_zip=%d cert_size_md5_mismatch=%d cert_ok=%d/%d' % (len(miss), len(mism), ok, len(cert)))
    extra = sorted(set(n for n in names if n not in cert))
    out('zip_members_not_in_cert=%d: %s' % (len(extra), ','.join(extra)))
    out('js_bin=%d' % sum(1 for n in names if n.endswith('.js.bin')))
    out('js_bin_bytes=%d' % sum(i.file_size for i in infos if i.filename.endswith('.js.bin')))
    out('png=%d png_bytes=%d' % (sum(1 for n in names if n.endswith('.png')), sum(i.file_size for i in infos if i.filename.endswith('.png'))))
    out('so=%d so_bytes=%d' % (sum(1 for n in names if n.endswith('.so')), sum(i.file_size for i in infos if i.filename.endswith('.so'))))
    if len(sys.argv) > 2:
        open(sys.argv[2], 'w', encoding='utf-8').write('\n'.join(L) + '\n')

if __name__ == '__main__':
    main()