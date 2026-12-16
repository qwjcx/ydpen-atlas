#!/usr/bin/env python3
# ELF symbol listing filtered by regex for report/log symbols.
import os, re, sys
from elftools.elf.elffile import ELFFile
ROOT = os.environ['ROOTFS_X']
OUT = os.environ['OUT']
os.makedirs(OUT, exist_ok=True)
JOBS = {
 'syms_business_core': ('oem/YoudaoDictPen/output/libs/libyddal_business_core.so', r'LogSpy|LogManager|UploadAppLog|CteiReport|initLogSpy|YUploadFileManager|YLog_print'),
 'syms_base_core': ('oem/YoudaoDictPen/output/libs/libyddal_base_core.so', r'LogSpy|YLogger|LogManager|sdk-log'),
 'syms_business': ('oem/YoudaoDictPen/output/libs/libyddal_business.so', r'UploadAppLog|CteiReporter|LogManager|LogSpy'),
 'syms_jsapi_export_core': ('etc/miniapp/jsapis/libjsapi_export_core.so', r'JSLogManagerProxy|logmanager|LogManager'),
 'syms_jsapi_export_secondary': ('oem/secondary/etc/miniapp/jsapis/libjsapi_export.so', r'UploadAppLog|uploadapplog'),
}
for name, (rel, pat) in JOBS.items():
    p = os.path.join(ROOT, rel); rx = re.compile(pat)
    with open(p, 'rb') as f:
        elf = ELFFile(f)
        syms = []
        for sec_name in ('.dynsym', '.symtab'):
            sec = elf.get_section_by_name(sec_name)
            if not sec: continue
            for s in sec.iter_symbols():
                if not s.name or not rx.search(s.name): continue
                syms.append((s['st_value'], s['st_size'], s['st_info']['type'], s['st_info']['bind'], s['st_shndx'], s.name))
    seen = set(); uniq = []
    for x in syms:
        k = (x[0], x[5])
        if k in seen: continue
        seen.add(k); uniq.append(x)
    uniq.sort()
    with open(os.path.join(OUT, name + '.tsv'), 'w') as f:
        f.write('# {}\n'.format(rel))
        for a, sz, t, b, sh, n in uniq: f.write('{:08x}\t{}\t{}\t{}\t{}\t{}\n'.format(a, sz, t, b, sh, n))
    print(name, len(uniq))