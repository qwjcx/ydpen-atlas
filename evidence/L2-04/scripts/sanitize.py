import re, sys
src, dst = sys.argv[1], sys.argv[2]
t = open(src, 'rb').read().decode('utf-8', 'replace').replace('\x00', '')
t = re.sub(r'MEB0[0-9A-Za-z]+', 'MEB0\u2026', t)
t = re.sub(r'(?i)\bSN[=: ]+[0-9A-Za-z]{6,}', 'SN=<redacted>', t)
t = re.sub(r'(?i)\b([0-9a-f]{2}:){5}[0-9a-f]{2}\b', '<MAC>', t)
t = re.sub(r'YoudaoDictionaryPen-[0-9]+', 'YoudaoDictionaryPen-<redacted>', t)
t = re.sub(r'192\.168\.0\.110', '<device-ip>', t)
open(dst, 'w', encoding='utf-8', newline='\n').write(t)
# report suspicious long digit tokens without echoing the token itself
for m in set(re.findall(r'[0-9]{12,}', t)):
    print('long-digit-token len', len(m), 'count', t.count(m))
print('wrote', dst, len(t), 'chars')