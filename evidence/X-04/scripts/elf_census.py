#!/usr/bin/env python3
# X-04 ELF build-metadata census (read-only). Run with read access to every file (root / sudo).
# Usage: python3 elf_census.py <rootfs_dir>
# Emits TSV: path, bytes, class, etype, machine, comment, build_id, symtab, debug, rpath_kind, rpath_marker, dynsym
# Unreadable regular files are NEVER silently dropped: each is reported on stderr as
#   #SKIPPED<TAB>rel<TAB>ExcName   and the process exits 4 if any file was skipped.
import os, sys, re
from elftools.elf.elffile import ELFFile

root = sys.argv[1]
skipped = []
walk_errors = []

def norm_comment(b):
    s = b.decode('utf-8', 'replace')
    parts = [x.strip() for x in s.replace('\x00', '\n').split('\n') if x.strip()]
    return ' | '.join(parts)

def on_walk_error(e):
    walk_errors.append('%s: %s' % (type(e).__name__, getattr(e, 'filename', '')))

rows = []
for dp, dn, fn in os.walk(root, onerror=on_walk_error):
    for n in sorted(fn):
        p = os.path.join(dp, n)
        if os.path.islink(p): continue
        rel = os.path.relpath(p, root).replace(os.sep, '/')
        try:
            with open(p, 'rb') as f:
                magic = f.read(4)
        except OSError as e:
            skipped.append((rel, type(e).__name__))
            continue
        if magic != b'\x7fELF': continue
        try:
            size = os.path.getsize(p)
            with open(p, 'rb') as f:
                try:
                    ef = ELFFile(f)
                except Exception as e:
                    rows.append([rel, size, '?', '?', '?', '<parse-error:%s>' % type(e).__name__, '-', '0', '0', 'none', '0', '0'])
                    continue
                cls = {1: 'ELF32', 2: 'ELF64'}.get(ef.elfclass, str(ef.elfclass))
                etype = ef.header.e_type
                mach = ef.header.e_machine
                comment = ''; build_id = '-'; symtab = 0; debug = 0; dynsym = 0
                rpath_kind = 'none'; rpath_marker = '0'
                for sec in ef.iter_sections():
                    nm = sec.name
                    if nm == '.comment':
                        try: comment = norm_comment(sec.data())
                        except Exception: comment = '<unreadable>'
                    elif nm == '.note.gnu.build-id':
                        try:
                            d = sec.data()
                            if len(d) >= 16: build_id = d[16:].hex()
                        except Exception: pass
                    elif nm == '.symtab': symtab = 1
                    elif nm.startswith('.debug'): debug = 1
                    elif nm == '.dynsym':
                        try: dynsym = sec.num_symbols()
                        except Exception: pass
                try:
                    dyn = ef.get_section_by_name('.dynamic')
                    if dyn is not None:
                        kinds = set()
                        for t in dyn.iter_tags():
                            if t.entry.d_tag in ('DT_RPATH', 'DT_RUNPATH'):
                                kinds.add(t.entry.d_tag[3:])
                                val = t.rpath if t.entry.d_tag == 'DT_RPATH' else t.runpath
                                # only record presence of build markers; raw value is not exported
                                if re.search(r'(data1|data2|/home/|workspace|/build|hardware|out/target|jenkins)', val, re.I):
                                    rpath_marker = '1'
                        if kinds: rpath_kind = '+'.join(sorted(kinds))
                except Exception: pass
                rows.append([rel, str(size), cls, etype, mach, comment or '-', build_id, symtab, debug, rpath_kind, rpath_marker, str(dynsym)])
        except OSError as e:
            skipped.append((rel, type(e).__name__))

for rel, exc in skipped:
    print('#SKIPPED\t%s\t%s' % (rel, exc), file=sys.stderr)
for w in walk_errors:
    print('#WALK_ERROR\t%s' % w, file=sys.stderr)
print('\t'.join(['path', 'bytes', 'class', 'etype', 'machine', 'comment', 'build_id', 'symtab', 'debug', 'rpath_kind', 'rpath_marker', 'dynsym']))
for r in rows: print('\t'.join(str(x) for x in r))
print('#TOTAL\t%d\tSKIPPED\t%d\tWALK_ERRORS\t%d' % (len(rows), len(skipped), len(walk_errors)), file=sys.stderr)
sys.exit(4 if (skipped or walk_errors) else 0)
