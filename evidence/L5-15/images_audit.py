#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""images_audit.py - reconcile image files against literal atoms.
Usage: python3 images_audit.py <unpacked_dir> <atom_tables.json> <images_audit.json>"""
import sys, os, json, re, collections

def main():
    bdir, atomf, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    a = json.load(open(atomf, encoding='utf-8'))
    atoms = set(); per = {}
    for k, v in a.items():
        s = set(v['atoms']); atoms |= s
        hit = {x for x in s if x.startswith('images/')}
        if hit: per[k] = len(hit)
    files = []
    for dp, dn, fn in os.walk(bdir):
        for f in fn:
            rel = os.path.relpath(os.path.join(dp,f), bdir).replace(os.sep,'/')
            if rel.lower().endswith(('.png','.jpg','.jpeg')): files.append(rel)
    bydir = collections.Counter(os.path.dirname(f) or '.' for f in files)
    ext = collections.Counter(os.path.splitext(f)[1].lower() for f in files)
    imgdir = sorted(f for f in files if f.startswith('images/'))
    exact = [f for f in imgdir if f in atoms]
    embedded = [f for f in imgdir if f not in atoms and any(f in x for x in atoms)]
    unreferenced = [f for f in imgdir if f not in exact and f not in embedded]
    icons = sorted(f for f in files if f.startswith('assets/images/app_icon/'))
    td = sorted(f for f in files if f.startswith('assets/images/td_images/'))
    td_dirs = [x for x in sorted(atoms) if x.startswith('/assets/images/td_images/')]
    out = dict(total=len(files), ext=dict(ext), by_dir=dict(bydir),
               images_dir=dict(total=len(imgdir), exact_atom=len(exact),
                               embedded_in_string=len(embedded), unreferenced=len(unreferenced),
                               unreferenced_files=unreferenced,
                               referencers=len(per),
                               top_referencers=sorted(per.items(), key=lambda kv:-kv[1])[:10]),
               theme_icons=dict(total=len(icons), full_path_atoms=sum(1 for f in icons if f in atoms)),
               td_images=dict(total=len(td), dir_prefix_atoms=td_dirs,
                              basename_atoms=sum(1 for f in td if os.path.basename(f) in atoms)),
               other_images=sorted(set(files)-set(imgdir)-set(icons)-set(td)))
    json.dump(out, open(outp,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({k:v for k,v in out.items() if k not in ('by_dir',)}, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
