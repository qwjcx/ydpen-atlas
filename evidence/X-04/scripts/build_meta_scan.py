#!/usr/bin/env python3
# X-04 embedded-path pattern census (read-only). Usage: python3 build_meta_scan.py <rootfs_dir>  -> JSON on stdout
# Only masked pattern tokens are emitted: product build root -> <build-root>, builder home -> /home/<user>/<project>, CI -> <ci-root>.
import os, sys, re, json, time, collections

root = sys.argv[1]
MT = collections.Counter()
mt_min = None; mt_max = None
abs3 = collections.Counter(); abs4 = collections.Counter()
abs3_files = collections.defaultdict(set)
br_files = set()
home_proj = collections.Counter(); home_proj_files = collections.defaultdict(set)
ci_proj = collections.Counter()
rel_dir = collections.Counter(); rel_files = collections.defaultdict(set)
rel_full = collections.Counter()
ext_abs = collections.Counter()
elf_with_abs = 0; elf_scanned = 0
nfiles = 0
unreadable = []

ABS_RX = re.compile(rb'/(?:data1|data2|home|workspace|jenkins|srv|var/jenkins_home|opt/build|mnt/build|buildroot)/[A-Za-z0-9_+.\-]+(?:/[A-Za-z0-9_+.\-]+)*')
REL_RX = re.compile(rb'(?<![A-Za-z0-9_./\-])((?:[A-Za-z0-9_+.\-]+/){1,8}[A-Za-z0-9_+.\-]+\.(?:cpp|cc|cxx|c|hpp|hh|h|S))')
TOKENS = (b'/da' + b'ta1/', b'/da' + b'ta2/', b'/ho' + b'me/', b'/workspace', b'/jenkins', b'/srv/', b'/opt/build', b'/mnt/build', b'buildroot/')

def mask(parts, depth):
    # parts: path components without leading slash
    p = parts[:]
    if p[0] in ('data1', 'data2'):
        if len(p) >= 2 and p[1] == 'hardware':
            p = ['<build-root>'] + p[2:]
        else:
            p = ['<data-root>'] + p[1:]
    elif p[0] == 'home':
        if len(p) >= 2:
            seg = p[1] if p[1] in ('ASROffline2.0', 'VHumanOffline') else '<user>'
            p = ['home', seg] + p[2:]
    elif p[0] == 'jenkins':
        p = ['<ci-root>'] + p[1:]
    elif p[0] == 'var' and len(p) > 1 and p[1] == 'jenkins_home':
        p = ['<ci-root>'] + p[2:]
    elif p[0] == 'buildroot':
        p = ['<buildroot-out>'] + p[1:]
    return '/' + '/'.join(p[:depth])

for dp, dn, fn in os.walk(root):
    for n in fn:
        p = os.path.join(dp, n)
        if os.path.islink(p): continue
        rel = os.path.relpath(p, root).replace(os.sep, '/')
        try:
            st = os.stat(p)
        except OSError as e:
            unreadable.append([rel, 'stat:' + type(e).__name__]); continue
        nfiles += 1
        mt = time.gmtime(st.st_mtime)
        MT['%04d-%02d-%02d' % (mt.tm_year, mt.tm_mon, mt.tm_mday)] += 1
        if mt_min is None or st.st_mtime < mt_min: mt_min = st.st_mtime
        if mt_max is None or st.st_mtime > mt_max: mt_max = st.st_mtime
        try:
            with open(p, 'rb') as f:
                head = f.read(4)
                if head != b'\x7fELF':
                    continue
                data = head + f.read()
        except OSError as e:
            unreadable.append([rel, 'open:' + type(e).__name__])
            continue
        elf_scanned += 1
        if not any(tok in data for tok in TOKENS):
            continue
        elf_with_abs += 1
        for m in ABS_RX.finditer(data):
            s = m.group(0).decode('latin1')
            parts = [x for x in s.split('/') if x]
            k3 = mask(parts, 3); k4 = mask(parts, 4)
            abs3[k3] += 1; abs4[k4] += 1
            abs3_files[k3].add(rel)
            if k3.startswith('/<build-root>'): br_files.add(rel)
            if parts[0] == 'home' and len(parts) > 2:
                seg = parts[1] if parts[1] in ('ASROffline2.0', 'VHumanOffline') else '<user>'
                key = seg + '/' + parts[2]
                home_proj[key] += 1; home_proj_files[key].add(rel)
            if parts[0] in ('jenkins',) and len(parts) > 2:
                ci_proj[parts[2]] += 1
            ext = os.path.splitext(s)[1].lower()
            if ext: ext_abs[ext] += 1
        for m in REL_RX.finditer(data):
            s = m.group(1).decode('latin1')
            seg = s.split('/')[0]
            rel_dir[seg] += 1
            rel_files[seg].add(rel)
            rel_full[s] += 1

def dump_cnt(c, n=200):
    return [[k, v] for k, v in c.most_common(n)]

out = {
  'scope': 'rootfs_x embedded path-pattern census (ELF bytes only); product build root and builder identities are masked',
  'files_walked': nfiles,
  'elf_scanned': elf_scanned,
  'unreadable': unreadable,
  'elf_with_build_path_tokens': elf_with_abs,
  'mtime_utc': {
    'min': time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(mt_min)) if mt_min else None,
    'max': time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(mt_max)) if mt_max else None,
    'distinct_days': len(MT),
    'hist_day': dict(MT.most_common(20)),
  },
  'abs_prefix3_occ': dump_cnt(abs3, 60),
  'abs_prefix3_files': [[k, len(v)] for k, v in sorted(abs3_files.items(), key=lambda kv: -len(kv[1]))[:60]],
  'build_root_files': sorted(br_files),
  'abs_prefix4_occ': dump_cnt(abs4, 80),
  'home_project_occ': dump_cnt(home_proj, 30),
  'home_project_files': [[k, len(v)] for k, v in sorted(home_proj_files.items(), key=lambda kv: -len(kv[1]))[:30]],
  'ci_project_occ': dump_cnt(ci_proj, 20),
  'abs_ext_occ': dump_cnt(ext_abs, 30),
  'rel_src_dir_occ': dump_cnt(rel_dir, 60),
  'rel_src_dir_files': [[k, len(v)] for k, v in sorted(rel_files.items(), key=lambda kv: -len(kv[1]))[:60]],
  'rel_src_full_top': dump_cnt(rel_full, 50),
}
print(json.dumps(out, ensure_ascii=False, indent=1))
