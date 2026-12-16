#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Print context of text/IME/ICU/fuzzy-related strings inside a given libfalcon.so copy.
Usage: python ime_strings_probe.py <libfalcon.so> <out.txt>"""
import sys, re

src, out = sys.argv[1], sys.argv[2]
b = open(src, 'rb').read()
lines = []
pats = [b'dict_pinyin', b'ime_res', b'user_dict', b'icudt56l', b'libfuzzy_search', b'libopencc', b'pcre32', b'ime_pinyin']
for pat in pats:
    idxs = [m.start() for m in re.finditer(re.escape(pat), b)]
    lines.append('%s hits=%d' % (pat.decode(), len(idxs)))
    for i in idxs[:4]:
        seg = b[max(0, i - 48):i + 72]
        t = ''.join(chr(c) if 32 <= c < 127 else '.' for c in seg)
        lines.append('  @0x%x %s' % (i, t))
open(out, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
print('\n'.join(lines))