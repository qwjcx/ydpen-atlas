#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""compare_installed_libs.py - L5-16: compare amr-packaged .so vs pen-installed .so.
Use: python compare_installed_libs.py <amr_elf_report.json> <amr_so_dir> <installed_so_dir>"""
import json,sys,os,hashlib,struct
rep=json.load(open(sys.argv[1],encoding='utf-8'))
amr_dir=sys.argv[2]; inst_dir=sys.argv[3]
pairs=[('libjsapi_universal_scan.so','libjsapi_universal_scan_1244313591.so'),
       ('libbusiness_universal_scan.so','libbusiness_universal_scan_1244313591.so')]
def find(rep,base):
    for k,v in rep.items():
        if k.replace(chr(92),'/').split('/')[-1]==base: return v
    return None
def sect(v): return {s['name']:s for s in v['secs']}
for a,b in pairs:
    va=find(rep,a); vb=find(rep,b)
    print('==== %s  vs  %s ====' % (a,b))
    print('amr  size=%d sha256=%s md5=%s' % (va['size'],va['sha256'],va['md5']))
    print('inst size=%d sha256=%s md5=%s' % (vb['size'],vb['sha256'],vb['md5']))
    print('delta bytes=%+d' % (vb['size']-va['size']))
    print('SONAME amr=%s inst=%s' % (va['soname'],vb['soname']))
    print('rpath_or_runpath_entries amr=%d inst=%d' % (va['rpath_or_runpath_entries'],vb['rpath_or_runpath_entries']))
    na=va['needed']; nb=vb['needed']
    print('NEEDED n amr=%d inst=%d ; only_amr=%s ; only_inst=%s' % (len(na),len(nb),sorted(set(na)-set(nb)),sorted(set(nb)-set(na))))
    sa=sect(va); sb=sect(vb)
    print('sections amr=%d inst=%d' % (len(sa),len(sb)))
    print('%-18s %10s %10s %8s' % ('section','amr_size','inst_size','delta'))
    for n in sa:
        x=sa[n]['size']; y=sb.get(n,{}).get('size')
        print('%-18s %10d %10s %8s' % (n, x, y if y is not None else '-', (y-x) if y is not None else '-'))
    for n in sb:
        if n not in sa: print('%-18s %10s %10d  only-in-inst' % (n,'-',sb[n]['size']))
    print('section order amr : %s' % (','.join(sa.keys())))
    print('section order inst: %s' % (','.join(sb.keys())))
    da={s['name']:s for s in va['dynsym'] if s['name']}; db={s['name']:s for s in vb['dynsym'] if s['name']}
    print('dynsym(named) amr=%d inst=%d equal_nameset=%s' % (len(da),len(db), set(da)==set(db)))
    # shndx -> section name (installed tree moves .hash/.dynstr to the end, so raw section indices differ)
    na_map={i:s['name'] for i,s in enumerate(va['secs'])}; nb_map={i:s['name'] for i,s in enumerate(vb['secs'])}
    def sname(s,m): return m.get(s['shndx'], 'SHN_'+str(s['shndx'])) if s['shndx']<0xff00 else 'SHN_'+str(s['shndx'])
    diff=[n for n in da if n in db and (da[n]['size']!=db[n]['size'] or da[n]['type']!=db[n]['type'] or sname(da[n],na_map)!=sname(db[n],nb_map))]
    print('dynsym entries with different size/type/section-name: %d %s' % (len(diff), diff[:10]))
    shndx_raw_diff=sum(1 for n in da if n in db and da[n]['shndx']!=db[n]['shndx'])
    print('dynsym entries whose raw shndx index differs (section index shift): %d' % shndx_raw_diff)
    ex_a=set(n for n,s in da.items() if s['shndx']!=0); ex_b=set(n for n,s in db.items() if s['shndx']!=0)
    print('exported nameset equal=%s (%d vs %d)' % (ex_a==ex_b, len(ex_a), len(ex_b)))
    im_a=set(va['imported']); im_b=set(vb['imported'])
    print('imported nameset equal=%s (%d vs %d)' % (im_a==im_b, len(im_a), len(im_b)))
    pa=os.path.join(amr_dir,a); pb=os.path.join(inst_dir,b)
    ba=open(pa,'rb').read(); bb=open(pb,'rb').read()
    # byte compare selected sections (same offset when sizes equal)
    for n in ['.text','.rodata','.data.rel.ro','.plt','.init','.eh_frame','.eh_frame_hdr','.gcc_except_table','.rela.dyn','.rela.plt']:
        if n not in sa or n not in sb: continue
        x=sa[n]; y=sb[n]
        if x['size']==y['size']:
            same = ba[x['offset']:x['offset']+x['size']] == bb[y['offset']:y['offset']+y['size']]
            print('  section %-16s same_size=%d bytes_equal=%s' % (n, x['size'], same))
    print('  dynstr amr len=%d inst len=%d' % (sa['.dynstr']['size'], sb['.dynstr']['size']))
    # dynstr sample diff: show only that strings gained _1244313591 suffix
    print('  soname strings in inst dynstr: %s' % (vb['soname'] in bb.decode('latin1')))
    print()