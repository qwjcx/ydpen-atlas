#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-05 strings_scan.py - 从 .so 提取 ASCII/UTF-16LE 可打印串并按关键词过滤。
已剔除构建机绝对路径(_Z 符号名、/data1/、workspace)。用法: strings_scan.py <a.so> [<b.so>] ..."""
import re, sys, os

BLOCK = ('/data1/', 'workspace', '/home/', 'C:\\')
KW = re.compile(r'(https?://|wss?://|youdao|appstore|AppStore|module_init|init_jsapi|register|/front/|/hardware/|local_packages|/oem/|control_page|packageToken|deviceName|version|error|fail|success|download|install|uninstall|update|apply|authority|report|category|cloudApp|column|APPSTORE|%s|%d)', re.I)

def ascii_strings(d, minlen=6):
    return [m.group().decode('latin1') for m in re.finditer(rb'[\x20-\x7e]{%d,}' % minlen, d)]

def u16_strings(d, minlen=4):
    out = []
    for m in re.finditer(rb'(?:[\x20-\x7e]\x00){%d,}' % minlen, d):
        out.append(m.group().decode('utf-16le', 'ignore'))
    return out

def mask(s):
    if re.search(r'(secret|password|apikey|appkey)', s, re.I) and '=' in s:
        k, _, v = s.partition('='); return k + '=' + v[:2] + '****'
    return s

def main():
    for p in sys.argv[1:]:
        d = open(p, 'rb').read()
        A = ascii_strings(d); U = u16_strings(d)
        seen = set(); hits = []
        for s in A + U:
            s = s.strip()
            if not s or s in seen: continue
            if s.startswith('_Z') or 'JQSignal' in s or 'basic_string' in s: continue
            if any(b in s for b in BLOCK) or len(s) > 300: continue
            if KW.search(s): seen.add(s); hits.append(mask(s))
        print('===== %s  ascii=%d u16=%d filtered_hits=%d' % (os.path.basename(p), len(A), len(U), len(hits)))
        for s in hits: print('  ' + s)

if __name__ == '__main__':
    main()