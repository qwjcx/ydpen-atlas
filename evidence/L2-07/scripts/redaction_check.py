# L2-07 replay: scan card + evidence for redaction hits
# usage: python evidence/L2-07/scripts/redaction_check.py  (cwd = project root)
import os, re
targets = ['docs/L2-07-工厂测试调试模式.md', 'evidence/L2-07']
pats = {
  'sn_full': re.compile(r'MEB0[0-9A-Z]{8,}'),
  'ip_192_168': re.compile(r'192\.168\.\d+\.\d+'),
  'win_abs_path': re.compile(r'[A-Za-z]:\\'),
  'server_home': re.compile(r'/home/ydpen'),
  'hostname': re.compile(r'YoudaoDictionaryPen-'),
  'server_key': re.compile(r'server_key'),
  'private_key': re.compile(r'BEGIN [A-Z ]*PRIVATE KEY'),
  'password_assign': re.compile(r'(?i)(password|psk|secret|passwd)\s*[=:]\s*\S+'),
}
hits = 0
for t in targets:
    paths = [t] if os.path.isfile(t) else [os.path.join(dp, f) for dp, _, fs in os.walk(t) for f in fs]
    for p in paths:
        if p.endswith('manifest.json') or p.endswith('redaction_check.py'):
            continue  # manifest/self: hashes and scanner patterns are not evidence content
        try:
            text = open(p, encoding='utf-8').read()
        except UnicodeDecodeError:
            continue
        for name, rx in pats.items():
            for m in rx.finditer(text):
                hits += 1
                ln = text.count('\n', 0, m.start()) + 1
                print('HIT', name, p + ':' + str(ln), m.group(0)[:40])
print('total_hits', hits)
raise SystemExit(1 if hits else 0)