import json, re, os
base = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(base, 'engines_elf_meta.json')
d = json.load(open(p, encoding='utf-8'))
pat = re.compile(r'(?i)(/data1/|/home/|/work/|/ssd3/|/opt/|/root/|/dictpen-3rdparty/|[A-Za-z]:\\\\|192\.168\.|\b10\.\d+\.\d+\.\d+|MEB0[0-9A-Za-z]|server_key|chenhanying|lilili)')
n = 0
for lib, v in d.items():
    if 'sample_key_strings' in v:
        orig = v['sample_key_strings']; keep = [s for s in orig if not pat.search(s)]; n += len(orig) - len(keep); v['sample_key_strings'] = keep
json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('removed', n)