import os, re
base = os.path.dirname(os.path.abspath(__file__))
pat = re.compile(r'(?i)(/data1/hardware|/home/|/work/|/ssd3/|/opt/|/root/|/dictpen-3rdparty/|[A-Za-z]:\\\\|192\.168\.|\b10\.\d+\.\d+\.\d+|MEB0[0-9A-Za-z]|server_key|chenhanying|lilili)')
changed = 0; removed = 0
for fn in os.listdir(base):
    if fn.startswith('strings_') and fn.endswith('.txt'):
        p = os.path.join(base, fn)
        lines = open(p, encoding='utf-8').read().splitlines()
        keep = [l for l in lines if not pat.search(l)]
        if len(keep) != len(lines):
            removed += len(lines) - len(keep); changed += 1
            open(p, 'w', encoding='utf-8').write('\n'.join(keep) + '\n')
print('sanitized files', changed, 'lines removed', removed)