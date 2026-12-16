#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Filter key API/class symbols from the per-lib dynsym TSVs into one table.
Usage: python extract_api.py <outdir>"""
import sys, os, csv, re, json

RULES = {
    'libfuzzy_search.so': re.compile(r'(FuzzySearch|^_Z17fuzzy_search|^_Z20fuzzy_search|^_Z22fuzzy_search|^_Z24fuzzy_search|^_Z26fuzzy_search|^_Z27fuzzy_search|rapidfuzz4fuzz5ratio|dp_utils13edit_distance|dp_utils14to_wide_string|^_Z13remove_symbol|^_Z14is_date_number)'),
    'libyddal_base_dict.so': re.compile(r'(YQueryDictEngine|YOfflineDictParser|YFirstDictParser|^_ZN9BasicInfo)'),
    'libopencc.so': re.compile(r'(opencc_(open|close|convert_utf8|error|convert_utf8_free|convert_utf8_to_buffer)|_ZN6opencc15SimpleConverter|_ZN6opencc9Converter7Convert|_ZN6opencc6Config|_ZN6opencc9DartsDict|_ZN6opencc10BinaryDict|_ZN6opencc14ConfigInternal|_ZN6opencc20MaxMatchSegmentation|_ZN6opencc9DictGroup)'),
    'libpcre32.so.0.0.12': re.compile(r'^pcre32_'),
    'libpcre32.so': re.compile(r'^pcre32_'),
}

def main():
    outdir = sys.argv[1]
    rowsout = []
    counts = {}
    for lib, rx in RULES.items():
        p = os.path.join(outdir, lib + '.dynsym.tsv')
        if not os.path.exists(p):
            continue
        n = 0
        for r in csv.DictReader(open(p, encoding='utf-8'), delimiter='\t'):
            if r['shndx'] == 'UND':
                continue
            if r['type'] != '2':
                continue
            if rx.search(r['name']):
                rowsout.append((lib, r['value'], r['size'], r['bind'], r['type'], r['name']))
                n += 1
        counts[lib] = n
    with open(os.path.join(outdir, 'api_symbols.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('lib\tvalue\tsize\tbind\ttype\tname\n')
        for row in rowsout:
            f.write('\t'.join(row) + '\n')
    json.dump(counts, open(os.path.join(outdir, 'api_symbols_counts.json'), 'w', encoding='utf-8'), indent=2)
    print('api symbols', len(rowsout), counts)

if __name__ == '__main__':
    main()