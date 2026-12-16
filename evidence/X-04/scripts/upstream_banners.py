#!/usr/bin/env python3
# X-04 upstream version-banner scan (read-only). Usage: python3 upstream_banners.py <rootfs_dir> -> JSON on stdout
import os, re, sys, json, collections
root = sys.argv[1]
PATS = [
 ('glibc', rb'GNU C Library[^\x00\n]{0,70}'),
 ('openssl', rb'OpenSSL [0-9][0-9a-zA-Z.\-]{1,18}'),
 ('curl', rb'libcurl/[0-9]+\.[0-9.]+'),
 ('sqlite', rb'SQLite version [0-9.]+'),
 ('gstreamer', rb'GStreamer [0-9]+\.[0-9.]+'),
 ('glib', rb'GLib [0-9]+\.[0-9.]+'),
 ('libpng', rb'libpng version [0-9.]+'),
 ('jpeg', rb'libjpeg-turbo[^\x00\n]{0,30}|Independent JPEG Group[^\x00\n]{0,30}'),
 ('zlib', rb'zlib [0-9]+\.[0-9.]+[^\x00\n]{0,20}'),
 ('pcre', rb'PCRE[^\x00\n]{0,10}[0-9]+\.[0-9]+[^\x00\n]{0,30}'),
 ('mbedtls', rb'mbed TLS [0-9.]+|mbedtls-[0-9.]+'),
 ('pulse', rb'PulseAudio [0-9.]+'),
 ('alsa', rb'alsa-lib [0-9.]+|alsa-lib version [0-9.]+'),
 ('ffmpeg', rb'FFmpeg version [^\x00\n]{0,25}|Lavc[0-9]+\.[0-9]+\.[0-9]+'),
 ('bluez', rb'bluez-[0-9.]+'),
 ('wpa', rb'wpa_supplicant [0-9.]+'),
 ('busybox', rb'BusyBox v[0-9.]+[^\x00\n]{0,40}'),
 ('dropbear', rb'Dropbear v[0-9.]+|Dropbear20[0-9.]+'),
 ('dnsmasq', rb'dnsmasq-[0-9.]+|dnsmasq version [0-9.]+'),
 ('libevent', rb'libevent [0-9.]+'),
 ('libusb', rb'libusb [0-9.]+'),
 ('freetype', rb'FreeType [0-9.]+'),
 ('harfbuzz', rb'harfbuzz[^\x00\n]{0,20}'),
 ('lz4', rb'LZ4[^\x00\n]{0,30}'),
 ('json', rb'json-c\.so\.[0-9]+|json-c-[0-9.]+'),
 ('expat', rb'expat_[0-9.]+'),
 ('libwebsockets', rb'libwebsockets[^\x00\n]{0,20}'),
 ('libsoup', rb'libsoup[ /][0-9.]+'),
 ('gnutls', rb'GnuTLS [0-9.]+'),
]
hits = {k: collections.defaultdict(set) for k, _ in PATS}
elf_scanned = 0
unreadable = []
for dp, dn, fn in os.walk(root):
    for n in fn:
        p = os.path.join(dp, n)
        if os.path.islink(p): continue
        rel = os.path.relpath(p, root).replace(os.sep, '/')
        try:
            with open(p, 'rb') as f:
                if f.read(4) != b'\x7fELF': continue
                data = f.read()
        except OSError as e:
            unreadable.append([rel, type(e).__name__]); continue
        elf_scanned += 1
        for k, rx in PATS:
            for m in re.finditer(rx, data):
                s = m.group(0).decode('latin1')
                s = ''.join(ch if 32 <= ord(ch) < 127 else '.' for ch in s).strip()
                hits[k][s].add(rel)
out = {}
for k, _ in PATS:
    if not hits[k]: continue
    arr = sorted(hits[k].items(), key=lambda kv: -len(kv[1]))
    out[k] = {'matches': [{'text': t, 'files': len(fs), 'examples': sorted(fs)[:5]} for t, fs in arr[:6]]}
print(json.dumps({'scope': 'version banner regex hits in ELF bytes (rootfs_x); examples truncated', 'elf_scanned': elf_scanned, 'unreadable': unreadable, 'patterns': out}, ensure_ascii=False, indent=1))
