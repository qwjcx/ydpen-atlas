#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""app_audit.py - manifest / cert / file-inventory audit for the unpacked .amr.
Usage: python3 app_audit.py <unpacked_dir> <out_stats.json> <out_audit.txt>"""
import sys, os, json, hashlib, collections

def sha256(p):
    return hashlib.sha256(open(p,'rb').read()).hexdigest()

def md5(p):
    return hashlib.md5(open(p,'rb').read()).hexdigest()

def main():
    bdir, jout, tout = sys.argv[1], sys.argv[2], sys.argv[3]
    m = json.load(open(os.path.join(bdir,'manifest.json'), encoding='utf-8'))
    cert = m['cert']
    files = []
    for dp, dn, fn in os.walk(bdir):
        for f in fn:
            p = os.path.join(dp,f)
            rel = os.path.relpath(p, bdir).replace(os.sep,'/')
            files.append(rel)
    files.sort()
    sizes = {rel: os.path.getsize(os.path.join(bdir, rel)) for rel in files}
    cert_hit = sorted(k for k in cert if k in sizes)
    cert_miss = sorted(k for k in cert if k not in sizes)
    not_in_cert = sorted(f for f in files if f not in cert and f != 'manifest.json')
    bad = []
    for k in cert_hit:
        p = os.path.join(bdir, k)
        v = cert[k]
        if sizes[k] != v['size'] or md5(p) != v['md5']:
            bad.append(k)
    ext = collections.Counter()
    extb = collections.Counter()
    for f in files:
        base = f.split('/')[-1]
        if base.endswith('.js.bin'): e = '.js.bin'
        elif base.endswith('.png'): e = '.png'
        elif base.endswith('.jpg'): e = '.jpg'
        elif base.endswith('.so'): e = '.so'
        elif base.endswith('.json'): e = '.json'
        else: e = os.path.splitext(base)[1] or '(none)'
        ext[e] += 1; extb[e] += sizes[f]
    cert_ext = collections.Counter()
    for k in cert:
        base = k.split('/')[-1]
        if base.endswith('.js.bin'): e = '.js.bin'
        elif base.endswith('.png'): e = '.png'
        elif base.endswith('.jpg'): e = '.jpg'
        elif base.endswith('.so'): e = '.so'
        else: e = os.path.splitext(base)[1] or '(none)'
        cert_ext[e] += 1
    dirs = collections.Counter()
    dirb = collections.Counter()
    for f in files:
        d = os.path.dirname(f) or '.'
        dirs[d] += 1; dirb[d] += sizes[f]
    so_list = []
    for f in files:
        if f.endswith('.so'):
            p = os.path.join(bdir,f)
            so_list.append(dict(path=f, bytes=sizes[f], sha256=sha256(p), md5=md5(p)))
    js = [f for f in files if f.endswith('.js.bin')]
    png = [f for f in files if f.endswith('.png')]
    jpg = [f for f in files if f.endswith('.jpg')]
    out = dict(
        appid=m.get('appid'), appName=m.get('appName'), version=m.get('version'),
        manifest=dict(bytes=sizes.get('manifest.json'), sha256=sha256(os.path.join(bdir,'manifest.json')), keys=list(m.keys())),
        quickjs=m.get('quickjs'), meta=m.get('meta'), icon=m.get('icon'),
        props=m.get('props'),
        cert=dict(entries=len(cert), size_sum=sum(v['size'] for v in cert.values()),
                  matched=len(cert_hit)-len(bad), mismatch=len(bad), missing=cert_miss,
                  not_in_cert=not_in_cert, ext=dict(cert_ext),
                  fields=sorted(set(tuple(sorted(v.keys())) for v in cert.values()))),
        files=dict(count=len(files), bytes=sum(sizes.values()), ext=dict(ext), ext_bytes=dict(extb),
                   dirs=dict(dirs), dir_bytes=dict(dirb), js_bin=len(js),
                   js_bin_bytes=sum(sizes[f] for f in js), png=len(png),
                   png_bytes=sum(sizes[f] for f in png), jpg=len(jpg),
                   jpg_bytes=sum(sizes[f] for f in jpg), so=len(so_list),
                   so_bytes=sum(s['bytes'] for s in so_list)),
        so=so_list,
    )
    json.dump(out, open(jout,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
    lines = []
    lines.append('appName=%s version=%s appid=%s icon=%s' % (m.get('appName'), m.get('version'), m.get('appid'), m.get('icon')))
    lines.append('manifest keys=%s bytes=%d sha256=%s' % (list(m.keys()), out['manifest']['bytes'], out['manifest']['sha256']))
    lines.append('quickjs=%s meta=%s' % (json.dumps(m.get('quickjs')), json.dumps(m.get('meta'))))
    lines.append('props.supportUnInstall=%s props.supportCleanUp=%s' % (m.get('props',{}).get('supportUnInstall'), m.get('props',{}).get('supportCleanUp')))
    lines.append('props.addDesktop=%s' % json.dumps(m.get('props',{}).get('addDesktop'), ensure_ascii=False))
    lines.append('props.Icons=%s' % json.dumps(list(m.get('props',{}).get('Icons',{}).keys()), ensure_ascii=False))
    lines.append('cert entries=%d size_sum=%d ext=%s fields=%s' % (len(cert), out['cert']['size_sum'], dict(cert_ext), out['cert']['fields']))
    lines.append('cert matched=%d mismatch=%d missing=%s not_in_cert=%s' % (out['cert']['matched'], len(bad), cert_miss, not_in_cert))
    lines.append('files=%d bytes=%d ext=%s' % (len(files), out['files']['bytes'], dict(ext)))
    lines.append('js.bin=%d (%d B) png=%d (%d B) jpg=%d (%d B) so=%d (%d B)' % (len(js), out['files']['js_bin_bytes'], len(png), out['files']['png_bytes'], len(jpg), out['files']['jpg_bytes'], len(so_list), out['files']['so_bytes']))
    for s in so_list:
        lines.append('SO %s bytes=%d sha256=%s md5=%s' % (s['path'], s['bytes'], s['sha256'], s['md5']))
    open(tout,'w',encoding='utf-8').write('\n'.join(lines)+'\n')
    print('\n'.join(lines))

if __name__ == '__main__':
    main()
