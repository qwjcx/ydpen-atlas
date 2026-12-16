#!/usr/bin/env python3
# netlib_scan.py -- static inventory of network-facing libraries in an unpacked rootfs image.
# Pure standard library. Run on the Linux host that holds rootfs_x (or any local copy).
# Usage:
#   python3 netlib_scan.py --root <rootfs_x> --bundle > bundle.json
#   python3 netlib_scan.py --root <rootfs_x> --out <outdir>
# bundle.json is an ASCII JSON dict {relpath: base64(gzip(bytes))}; decode with unpack_bundle.py.
import argparse, base64, gzip, hashlib, json, os, re, shutil, struct, subprocess, sys

LIBS = [
    # id, relpath, group_mode, full_table
    ("libcurl", "usr/lib/libcurl.so.4.7.0", "2tok", True),
    ("libcpr", "oem/YoudaoDictPen/output/libs/libcpr.so", "cpp", True),
    ("libssl", "usr/lib/libssl.so.1.1", "1tok", True),
    ("libcrypto", "usr/lib/libcrypto.so.1.1", "1tok", True),
    ("libmbedtls", "usr/lib/libmbedtls.so.2.16.11", "2tok", True),
    ("libmbedcrypto", "usr/lib/libmbedcrypto.so.2.16.11", "2tok", True),
    ("libmbedx509", "usr/lib/libmbedx509.so.2.16.11", "2tok", True),
    ("libgnutls", "usr/lib/libgnutls.so.30.30.0", "2tok", True),
    ("libgnutlsxx", "usr/lib/libgnutlsxx.so.28.1.0", "2tok", True),
    ("libsoup", "usr/lib/libsoup-2.4.so.1.11.1", "2tok", True),
    ("librtmp", "usr/lib/librtmp.so.1", "1tok", True),
    ("libuwsc", "usr/lib/libuwsc.so.3.3.5", "2tok", True),
    ("libnanomsg", "usr/lib/libnanomsg.so.5.1.0", "2tok", True),
    ("libevent", "usr/lib/libevent-2.1.so.7.0.1", "1tok", True),
    ("libevent_core", "usr/lib/libevent_core-2.1.so.7.0.1", "1tok", True),
    ("libevent_extra", "usr/lib/libevent_extra-2.1.so.7.0.1", "1tok", True),
    ("libevent_openssl", "usr/lib/libevent_openssl-2.1.so.7.0.1", "1tok", True),
    ("libevent_pthreads", "usr/lib/libevent_pthreads-2.1.so.7.0.1", "1tok", False),
    ("libev", "usr/lib/libev.so.4.0.0", "1tok", True),
    ("libcares", "usr/lib/libcares.so.2.5.1", "1tok", True),
    ("libpsl", "usr/lib/libpsl.so.5.3.2", "1tok", False),
    ("libidn2", "usr/lib/libidn2.so.0.3.7", "1tok", False),
    ("libtasn1", "usr/lib/libtasn1.so.6.6.1", "1tok", False),
    ("libnettle", "usr/lib/libnettle.so.8.4", "1tok", False),
    ("libhogweed", "usr/lib/libhogweed.so.6.4", "1tok", False),
]

TARGET_SONAMES = [
    "libcurl.so.4", "libcpr.so", "libssl.so.1.1", "libcrypto.so.1.1",
    "libmbedtls.so.12", "libmbedcrypto.so.3", "libmbedx509.so.0",
    "libgnutls.so.30", "libgnutlsxx.so.28", "libsoup-2.4.so.1", "librtmp.so.1",
    "libuwsc.so.3", "libnanomsg.so.5", "libevent-2.1.so.7", "libevent_core-2.1.so.7",
    "libevent_extra-2.1.so.7", "libevent_openssl-2.1.so.7", "libevent_pthreads-2.1.so.7",
    "libev.so.4", "libcares.so.2", "libpsl.so.5", "libidn2.so.0",
]

ASCII_RE = re.compile(rb'[\x20-\x7e]{6,}')
VER_PATTERNS = [
    re.compile(r'OpenSSL[ _-]?[0-9]+\.[0-9]+\.[0-9]+[a-z]?(?:-[a-z0-9]+)?'),
    re.compile(r'libcurl/[0-9]+\.[0-9]+\.[0-9]+'),
    re.compile(r'curl [0-9]+\.[0-9]+\.[0-9]+'),
    re.compile(r'mbedtls[- _/][0-9]+\.[0-9]+\.[0-9]+'),
    re.compile(r'libmbedtls[/ ][0-9]+\.[0-9]+\.[0-9]+'),
    re.compile(r'GnuTLS[ /][0-9]+\.[0-9]+\.[0-9]+'),
    re.compile(r'gnutls[-_/][0-9]+\.[0-9]+\.[0-9]+'),
    re.compile(r'libevent[ /-][0-9]+\.[0-9]+\.[0-9]+(?:-[a-z]+)?'),
    re.compile(r'[0-9]+\.[0-9]+\.[0-9]+-stable'),
    re.compile(r'libpsl/[0-9]+\.[0-9]+\.[0-9]+'),
    re.compile(r'libsoup/[0-9]+\.[0-9]+\.[0-9]+'),
    re.compile(r'c-ares[ /][0-9]+\.[0-9]+\.[0-9]+'),
    re.compile(r'libev[ /-][0-9]+\.[0-9]+'),
    re.compile(r'nanomsg[ /-][0-9]+\.[0-9]+\.[0-9]+'),
    re.compile(r'uwsc[ /-][0-9]+\.[0-9]+\.[0-9]+'),
    re.compile(r'[0-9]+\.[0-9]+\.[0-9]+'),
]
KEY_RES = [
    ("ca_path", re.compile(r'/etc/(?:ssl|pki)/[A-Za-z0-9_./-]*')),
    ("ca_env", re.compile(r'(?:SSL_CERT_FILE|SSL_CERT_DIR|CURL_CA_BUNDLE|SSL_CERT_PATH|GNUTLS_DEFAULT_DB)')),
    ("verify_msg", re.compile(r'(?i)(certificate verify|verify failed|certificate problem|self[- ]signed|local issuer|no peer certificate|peer certificate|certificate has expired|hostname mismatch|CN mismatch|unable to verify|verify result|insecure)')),
    ("tls_proto", re.compile(r'TLSv1\.[0-3]|SSLv3|SSLv23')),
    ("cainfo", re.compile(r'(?:CAfile|capath|CURLOPT_CAINFO|CURLOPT_CAPATH|ca-bundle|cacert)')),
]

class Elf:
    def __init__(self, data):
        self.d = data
        assert data[:4] == b'\x7fELF'
        self.cls = data[4]
        self.end = '<' if data[5] == 1 else '>'
        if self.cls != 2:
            raise ValueError("only ELF64 supported")
        hdr = struct.unpack_from(self.end + '16sHHIQQQIHHHHHH', data, 0)
        (_, self.e_type, self.e_machine, self.e_version, self.e_entry, self.e_phoff,
         self.e_shoff, self.e_flags, self.e_ehsize, self.e_phentsize, self.e_phnum,
         self.e_shentsize, self.e_shnum, self.e_shstrndx) = hdr
        self.secs = []
        for i in range(self.e_shnum):
            off = self.e_shoff + i * self.e_shentsize
            name, typ, flags, addr, offset, size, link, info, addralign, entsize = struct.unpack_from(
                self.end + 'IIQQQQIIQQ', data, off)
            self.secs.append(dict(name_off=name, type=typ, flags=flags, addr=addr, offset=offset,
                                  size=size, link=link, info=info, align=addralign, entsize=entsize))
        shstr = self.secs[self.e_shstrndx] if 0 <= self.e_shstrndx < len(self.secs) else None
        for s in self.secs:
            s['name'] = self.cstr(shstr['offset'] + s['name_off']) if shstr else ''
        self.by_name = {}
        for s in self.secs:
            self.by_name.setdefault(s['name'], s)

    def cstr(self, off):
        d = self.d
        if off < 0 or off >= len(d):
            return ''
        e = d.find(b'\x00', off)
        if e < 0:
            e = len(d)
        return d[off:e].decode('utf-8', 'replace')

    def dynamic(self):
        s = self.by_name.get('.dynamic')
        out = []
        if not s:
            return out
        fmt = self.end + 'qQ'
        n = s['size'] // 16
        for i in range(n):
            tag, val = struct.unpack_from(fmt, self.d, s['offset'] + i * 16)
            out.append((tag, val))
        return out

    def dynstr(self):
        s = self.by_name.get('.dynstr')
        if not s:
            return b'', 0
        return self.d[s['offset']:s['offset'] + s['size']], s['offset']

    def dynsyms(self):
        s = self.by_name.get('.dynsym')
        if not s:
            return []
        rows = []
        n = s['size'] // 24
        for i in range(n):
            name, info, other, shndx, value, size = struct.unpack_from(self.end + 'IBBHQQ', self.d, s['offset'] + i * 24)
            rows.append(dict(idx=i, name_off=name, bind=info >> 4, type=info & 0xf, other=other,
                             shndx=shndx, value=value, size=size))
        return rows

    def versyms(self):
        s = self.by_name.get('.gnu.version')
        if not s: return None
        n = s['size'] // 2
        return list(struct.unpack_from(self.end + 'H' * n, self.d, s['offset']))

    def verneed(self):
        s = self.by_name.get('.gnu.version_r')
        out = []
        if not s or not s['size']:
            return out
        dstr, _ = self.dynstr()
        off = s['offset']; end = off + s['size']
        while off + 16 <= end:
            version, cnt, file_, aux, nxt = struct.unpack_from(self.end + 'HHIII', self.d, off)
            if version == 0: break
            fn = self._dstr(file_)
            auxoff = off + aux
            vers = []
            for _ in range(cnt):
                if auxoff + 16 > end: break
                h, flags, other, name, anext = struct.unpack_from(self.end + 'IHHII', self.d, auxoff)
                vers.append(self._dstr(name))
                if anext == 0: break
                auxoff += anext
            out.append(dict(file=fn, versions=vers))
            if nxt == 0: break
            off += nxt
        return out

    def verdef(self):
        s = self.by_name.get('.gnu.version_d')
        out = []
        if not s or not s['size']:
            return out
        off = s['offset']; end = off + s['size']
        while off + 20 <= end:
            version, flags, ndx, cnt, h, aux, nxt = struct.unpack_from(self.end + 'HHHHIII', self.d, off)
            if version == 0: break
            auxoff = off + aux
            if auxoff + 8 <= end:
                name, anext = struct.unpack_from(self.end + 'II', self.d, auxoff)
                out.append(dict(ndx=ndx & 0x7fff, name=self._dstr(name)))
            if nxt == 0: break
            off += nxt
        return out

    def _dstr(self, off):
        s = self.by_name.get('.dynstr')
        if not s: return ''
        return self.cstr(s['offset'] + off)

def demangle(names):
    if not names: return {}
    filt = shutil.which('c++filt')
    if not filt: return {}
    try:
        p = subprocess.run([filt], input='\n'.join(names), capture_output=True, text=True, timeout=120)
        if p.returncode != 0: return {}
        lines = p.stdout.splitlines()
        if len(lines) != len(names): return {}
        return dict(zip(names, lines))
    except Exception:
        return {}

def group_cpp(dem, mangled):
    s = dem or mangled
    if '::' in s:
        head = s.split('(')[0]
        parts = [x for x in head.split('::') if x]
        if parts:
            if parts[0] in ('std', '__gnu_cxx', 'operator'):
                return parts[0]
            if len(parts) >= 2:
                return parts[0] + '::' + parts[1]
            return parts[0]
    return group_tok(s, '1tok')

def group_tok(name, mode):
    n = name.lstrip('_')
    toks = n.split('_')
    if mode == '2tok' and len(toks) >= 2 and toks[1]:
        return toks[0] + '_' + toks[1]
    return toks[0]

def analyze_lib(root, lid, rel, mode, full_table, dem_cache):
    path = os.path.join(root, rel)
    data = open(path, 'rb').read()
    sha = hashlib.sha256(data).hexdigest()
    e = Elf(data)
    st = os.stat(path)
    dyn = e.dynamic()
    needed = []; soname = ''; rpath = False; runpath = False; flags = None; flags1 = None
    for tag, val in dyn:
        if tag == 1: needed.append(e._dstr(val))
        elif tag == 14: soname = e._dstr(val)
        elif tag == 15: rpath = True
        elif tag == 29: runpath = True
        elif tag == 30: flags = val
        elif tag == 0x6ffffffb: flags1 = val
    vs = e.versyms(); vn = e.verneed(); vd = e.verdef()
    vdmap = {x['ndx']: x['name'] for x in vd}
    vnmap = {}
    for i, name in enumerate(e.dynsyms()):
        pass
    # verneed mapping is by (file, ndx) order of aux entries; build global index order as they appear
    vn_index = {}
    nxt = 2
    for grp in vn:
        pass
    # recompute verneed ndx sequence properly
    sec = e.by_name.get('.gnu.version_r')
    if sec and sec['size']:
        off = sec['offset']; end = off + sec['size']
        while off + 16 <= end:
            version, cnt, file_, aux, nxtoff = struct.unpack_from(e.end + 'HHIII', e.d, off)
            if version == 0: break
            auxoff = off + aux
            for _ in range(cnt):
                if auxoff + 16 > end: break
                h, fl, other, name, anext = struct.unpack_from(e.end + 'IHHII', e.d, auxoff)
                vn_index[other & 0x7fff] = e._dstr(name)
                if anext == 0: break
                auxoff += anext
            if nxtoff == 0: break
            off += nxtoff
    syms = e.dynsyms()
    named = 0; defined = 0; undef = 0; exports = []; imports = []
    bindc = {}; typec = {}
    rows = []
    for i, s in enumerate(syms):
        nm = e._dstr(s['name_off'])
        v = ''
        if vs and i < len(vs):
            vi = vs[i] & 0x7fff
            if vi >= 2:
                v = vdmap.get(vi) or vn_index.get(vi) or ''
        s['name'] = nm; s['ver'] = v
        if nm:
            named += 1
            bind = {0:'LOCAL',1:'GLOBAL',2:'WEAK'}.get(s['bind'], str(s['bind']))
            typ = {0:'NOTYPE',1:'OBJECT',2:'FUNC',3:'SECTION',4:'FILE',6:'TLS',10:'IFUNC'}.get(s['type'], str(s['type']))
            if s['shndx'] == 0:
                undef += 1
            else:
                defined += 1
                exports.append(s)
                bindc[bind] = bindc.get(bind, 0) + 1
                typec[typ] = typec.get(typ, 0) + 1
            rows.append((i, s['value'], s['size'], bind, typ, s['shndx'], v, nm))
    # groups of defined exports
    cpp = [s['name'] for s in exports if s['name'].startswith('_Z') and s['name'] not in dem_cache]
    if cpp:
        dem = demangle(cpp)
        dem_cache.update(dem)
    groups = {}
    for s in exports:
        nm = s['name']
        if nm.startswith('_Z'):
            g = group_cpp(dem_cache.get(nm, ''), nm)
        else:
            g = group_tok(nm, mode)
        groups[g] = groups.get(g, 0) + 1
    groups_sorted = sorted(groups.items(), key=lambda kv: (-kv[1], kv[0]))
    # strings
    vers = []
    seenv = set()
    keys = []
    for m in ASCII_RE.finditer(data):
        s = m.group().decode('ascii', 'replace')
        for pat in VER_PATTERNS[:15]:
            if pat.search(s):
                if s not in seenv and len(seenv) < 60:
                    seenv.add(s); vers.append(dict(s=s, off=m.start(), pat=pat.pattern[:30]))
                break
    labelled = {}
    for m in ASCII_RE.finditer(data):
        s = m.group().decode('ascii', 'replace')
        for label, pat in KEY_RES:
            if pat.search(s):
                key = (label, s)
                if key not in seenv:
                    seenv.add(key); keys.append(dict(label=label, s=s[:300], off=m.start()))
                break
        if len(keys) > 400:
            break
    info = dict(id=lid, path=rel, bytes=len(data), sha256=sha, mode=oct(st.st_mode & 0o7777),
                elf=dict(e_type=e.e_type, e_machine=e.e_machine, e_entry=e.e_entry, e_flags=e.e_flags,
                         phnum=e.e_phnum, shnum=e.e_shnum),
                sections=[dict(name=s['name'], addr=s['addr'], size=s['size'], type=s['type']) for s in e.secs if s['name']],
                soname=soname, needed=needed, rpath_present=rpath, runpath_present=runpath,
                dt_flags=flags, dt_flags_1=flags1,
                verneed=[dict(file=g['file'], versions=g['versions']) for g in vn],
                verdef=[x['name'] for x in vd],
                dynsym=dict(total=len(syms), named=named, defined=defined, undef=undef,
                            bind=bindc, type=typec, group_count=len(groups), groups_top=groups_sorted[:40]),
                export_groups=dict(groups_sorted),
                version_strings=vers, key_strings=keys)
    tsv = None
    if full_table:
        lines = ['idx\tvalue\tsize\tbind\ttype\tshndx\tver\tname']
        for (i, val, sz, bind, typ, shndx, v, nm) in rows:
            lines.append('%d\t0x%x\t%d\t%s\t%s\t%d\t%s\t%s' % (i, val, sz, bind, typ, shndx, v, nm))
        tsv = ('\n'.join(lines) + '\n').encode('utf-8')
    exset = set()
    for s in exports:
        if s['type'] in (2, 10):
            exset.add(s['name'])
    return info, tsv, exset, len(data)

def is_elf(path):
    try:
        with open(path, 'rb') as f:
            return f.read(4) == b'\x7fELF'
    except Exception:
        return False

def scan_tree(root, providers):
    # providers: {lib_id: set(export names)}
    revdeps = {}
    name_to_prov = {}
    for lid, ex in providers.items():
        for nm in ex:
            name_to_prov.setdefault(nm, lid)
    elf_count = 0
    consumer_imports = {}
    all_files = 0
    total_bytes = 0
    for dirpath, dirnames, filenames in os.walk(root):
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            if os.path.islink(fp): continue
            rel = os.path.relpath(fp, root).replace(os.sep, '/')
            all_files += 1
            try:
                sz = os.path.getsize(fp)
            except OSError:
                continue
            total_bytes += sz
            if sz < 64 or not is_elf(fp):
                continue
            elf_count += 1
            try:
                data = open(fp, 'rb').read()
                e = Elf(data)
                dyn = e.dynamic()
                needed = []
                for tag, val in dyn:
                    if tag == 1:
                        needed.append(e._dstr(val))
                for n in needed:
                    if n in TARGET_SONAMES:
                        revdeps.setdefault(n, []).append(rel)
                # imports
                syms = e.dynsyms()
                hit = {}
                for s in syms:
                    if s['shndx'] != 0:
                        continue
                    nm = e._dstr(s['name_off'])
                    if not nm: continue
                    prov = name_to_prov.get(nm)
                    if prov:
                        hit.setdefault(prov, set()).add(nm)
                if hit:
                    consumer_imports[rel] = {k: sorted(v) for k, v in sorted(hit.items())}
            except Exception as ex:
                continue
    return revdeps, consumer_imports, elf_count, all_files, total_bytes

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    ap.add_argument('--out')
    ap.add_argument('--bundle', action='store_true')
    ap.add_argument('--skip-tree', action='store_true')
    a = ap.parse_args()
    root = a.root
    out = {}
    libs = []
    providers = {}
    dem_cache = {}
    for (lid, rel, mode, ft) in LIBS:
        info, tsv, exs, n = analyze_lib(root, lid, rel, mode, ft, dem_cache)
        libs.append(info)
        providers[lid] = exs
        if tsv is not None:
            out['dynsym_%s.tsv' % lid] = tsv
        print('done %s %d exports' % (lid, len(exs)), file=sys.stderr)
    summary = dict(libs=libs, lib_count=len(libs), snapshot='SNAP-2026-12-15')
    revdeps = {}; consumer_imports = {}; elf_count = 0; all_files = 0; total_bytes = 0
    if not a.skip_tree:
        revdeps, consumer_imports, elf_count, all_files, total_bytes = scan_tree(root, providers)
    summary['tree'] = dict(all_files=all_files, elf_files=elf_count, total_bytes=total_bytes)
    out['summary.json'] = json.dumps(summary, ensure_ascii=True, indent=1).encode('utf-8')
    out['revdeps.json'] = json.dumps(revdeps, ensure_ascii=True, indent=1, sort_keys=True).encode('utf-8')
    out['consumer_imports.json'] = json.dumps(consumer_imports, ensure_ascii=True, indent=1, sort_keys=True).encode('utf-8')
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        for k, v in out.items():
            open(os.path.join(a.out, k), 'wb').write(v)
        sys.stderr.write('wrote %d files to %s\n' % (len(out), a.out))
    if a.bundle:
        bundle = {}
        for k, v in out.items():
            bundle[k] = base64.b64encode(gzip.compress(v, 9)).decode('ascii')
        sys.stdout.write(json.dumps(bundle, ensure_ascii=True))

if __name__ == '__main__':
    main()
