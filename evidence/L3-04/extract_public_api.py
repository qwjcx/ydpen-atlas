import csv, re, os
base = os.path.dirname(os.path.abspath(__file__))
def rows(short):
    with open(os.path.join(base, 'dynsym_%s.tsv' % short), encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t'))
rules = {
 'yocr': lambda raw, d: d.startswith('YOCR::') or 'yocr_' in raw or raw in ('_Z12change_modelv','_Z9init_langB5cxx11i') ,
 'ytts': lambda raw, d: True,
 'yasr2': lambda raw, d: d.startswith('ydasroffline::'),
 'mini-nmt': lambda raw, d: True,
 'qwen2translate': lambda raw, d: ('Qwen2Translate' in raw) and not d.startswith('std::'),
 'mini-llm': lambda raw, d: d.startswith('MiniLLM') or d.startswith('youdao::mini_llm::GPTModel') or d.startswith('youdao::mini_llm::prepost::'),
 'vhumanoffline': lambda raw, d: True,
 'fuzzy_search': lambda raw, d: 'fuzzy_search_' in raw or d.startswith('FuzzySearch::') or raw.startswith('_ZN11FuzzySearch') or 'searchers' in raw,
}
out = []
for short, rule in rules.items():
    rs = rows(short)
    sel = []
    seen = set()
    for r in rs:
        if r['defined'] != '1': continue
        d = r['demangled'] if r['demangled'] != r['name'] else r['name']
        if not rule(r['name'], d): continue
        if 'typeinfo' in d or 'vtable' in d or 'guard variable' in d: continue
        key = (r['value'], d)
        if key in seen: continue
        seen.add(key); sel.append((r, d))
    print('====', short, 'public_api', len(sel))
    for r, d in sel:
        out.append((short, r['value'], r['size'], r['bind'], r['type'], r['name'], d))
        print('  ', r['value'], r['size'], d[:165])
with open(os.path.join(base, 'public_api.tsv'), 'w', encoding='utf-8', newline='') as fo:
    w = csv.writer(fo, delimiter='\t')
    w.writerow(['engine','addr','size','bind','type','name','demangled'])
    for row in out: w.writerow(row)
print('TOTAL', len(out))