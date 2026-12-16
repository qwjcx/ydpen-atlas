#!/usr/bin/env python3
# L7-04 app-lib range context dump (Tier 1 sanitized), reads preset .amr members in memory.
import re, os, zipfile, hashlib
ROOT = os.environ['ROOTFS_X']
PRESET = ROOT + '/oem/secondary/etc/miniapp/resources/presetpkgs'
RANGES = [
  ('app_parentcontrol', '8001671616562847.amr', 'libs/arm64-orange/libbusiness_parentcontrol.so', [(0x3d400,0x3e100), (0x3e400,0x40e50)]),
  ('app_universal_scan', '8001684209830578.amr', 'libs/arm64-orange/libbusiness_universal_scan.so', [(0x31c00,0x32000), (0x34e00,0x35440)]),
  ('app_littlep', '8001707294117702.amr', 'libs/arm64-orange/libbusiness_littlep.so', [(0xbff00,0xc0800), (0xc2600,0xc3100)]),
  ('app_hiecho', '8001712908385557.amr', 'libs/arm64-orange/libbusiness_hiecho.so', [(0x3e000,0x3e520), (0x3f380,0x3f730)]),
  ('app_record', '8001670668055425.amr', 'libs/arm64-orange/libbusiness_record.so', [(0x26b80,0x26d90)]),
  ('app_appstore', '8001657592345846.amr', 'libs/arm64-orange/libbusiness_appstore.so', [(0x2e500,0x2e620), (0x32040,0x32300)]),
]
STR_RE = re.compile(rb'[\x20-\x7e]{3,}')
def sanitize(s):
    s = re.sub(r'/data1/[^\s"\']*', '<BUILD_PATH>', s)
    s = re.sub(r'<BUILD_PATH>[^\s"\']*', '<BUILD_PATH>', s)
    s = re.sub(r'\bMEB[0-9A-Za-z]{6,}\b', '<SN>', s)
    s = re.sub(r'ydsecret://[^\s"\']+', 'ydsecret://<REDACTED>', s)
    s = re.sub(r'\b192\.168\.\d{1,3}\.\d{1,3}\b', '<pen-ip>', s)
    s = re.sub(r'(?i)((?:appsecret|secretkey|appkey|secret|keyid|key)["\']?\s*[:=]\s*["\']?)([A-Za-z0-9@#!$^*+_.\-]{6,})', r'\1<REDACTED>', s)
    s = re.sub(r'(?i)([?&](?:sign|key|token|secret|app_key|app_secret|appkey|appsecret)=)([^&\s"\']{6,})', r'\1<REDACTED>', s)
    # conservative whole-token redaction: >=12 chars, >=3 classes among upper/lower/digit/symbol
    if re.fullmatch(r'[A-Za-z0-9@#!$%^&*+_.\-]{12,80}', s):
        cls = sum([bool(re.search(r'[A-Z]', s)), bool(re.search(r'[a-z]', s)), bool(re.search(r'[0-9]', s)), bool(re.search(r'[@#!$%^&*+]', s))])
        if cls >= 3:
            return '<REDACTED-CRED len=%d>' % len(s)
        if re.fullmatch(r'[0-9a-fA-F]{16,64}', s):
            return '<REDACTED-HEX len=%d>' % len(s)
    return s
for key, amr, member, ranges in RANGES:
    try:
        z = zipfile.ZipFile(PRESET + '/' + amr); data = z.read(member)
    except Exception as e:
        print('!! MISSING %s %s' % (key, e)); continue
    print('@@FILE\t%s\t%d\t%s' % (key, len(data), hashlib.sha256(data).hexdigest()))
    for (a,b) in ranges:
        print('@@RANGE\t%s\t0x%x\t0x%x' % (key, a, b))
        seen=set()
        for m in STR_RE.finditer(data, a, b):
            s = m.group().decode('ascii','replace')
            if len(s) > 400: s = s[:400] + '...'
            ss = sanitize(s)
            if ss in seen: continue
            seen.add(ss)
            print('%s\t0x%x\t%s' % (key, m.start(), ss))
