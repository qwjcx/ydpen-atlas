#!/usr/bin/env python3
# L7-04 range context dump (Tier 1 sanitized): printable strings fully inside [start,end).
import re, os, sys, hashlib
ROOT = os.environ['ROOTFS_X']
LIBS = ROOT + '/oem/YoudaoDictPen/output/libs'
RANGES = [
  ('ddal_business_core', LIBS + '/libyddal_business_core.so', [(0x1534e0,0x1548a0,), (0x168d40,0x169320,), (0x157800,0x157920,)]),
  ('ddal_business', LIBS + '/libyddal_business.so', [(0x1877a0,0x187f00,), (0x188200,0x188680,), (0x189780,0x189a40,)]),
  ('ddal_common_soundrecord', LIBS + '/libyddal_common_soundrecord.so', [(0x14680,0x15240,)]),
  ('ddal_common_soundplayer', LIBS + '/libyddal_common_soundplayer.so', [(0xefe0,0xf400,)]),
  ('ddal_base_ipc', LIBS + '/libyddal_base_ipc.so', [(0x57780,0x57f00,)]),
  ('SoundRecord', ROOT + '/oem/YoudaoDictPen/output/SoundRecord', [(0x425a0,0x43300,), (0x45e80,0x47460,), (0x47a00,0x49fc0,), (0x4a500,0x4a700,)]),
  ('libyasr2', LIBS + '/libyasr2.so', [(0xda4180,0xda4750,)]),
  ('export_core', ROOT + '/etc/miniapp/jsapis/libjsapi_export_core.so', [(0xef8c0,0xefb60,)]),
  ('ota_mgr', ROOT + '/usr/bin/ota_mgr', [(0x8f00,0x90d0,)]),
  ('update_engine', ROOT + '/usr/bin/update_engine', [(0x11bf0,0x12000,), (0x12960,0x12c40,), (0x132b0,0x13460,)]),
  ('ota_download', ROOT + '/usr/bin/ota_download', [(0x15560,0x15a60,)]),
]
STR_RE = re.compile(rb'[\x20-\x7e]{4,}')
def sanitize(s):
    s = re.sub(r'/data1/[^\s"\']*', '<BUILD_PATH>', s)
    s = re.sub(r'<BUILD_PATH>[^\s"\']*', '<BUILD_PATH>', s)
    s = re.sub(r'\bMEB[0-9A-Za-z]{6,}\b', '<SN>', s)
    s = re.sub(r'ydsecret://[^\s"\']+', 'ydsecret://<REDACTED>', s)
    s = re.sub(r'\b192\.168\.\d{1,3}\.\d{1,3}\b', '<pen-ip>', s)
    s = re.sub(r'(?i)((?:appsecret|secretkey|appkey|secret|keyid|key)["\']?\s*[:=]\s*["\']?)([A-Za-z0-9@#!$^*+_.\-]{6,})', r'\1<REDACTED>', s)
    s = re.sub(r'(?i)([?&](?:sign|key|token|secret|app_key|app_secret|appkey|appsecret)=)([^&\s"\']{6,})', r'\1<REDACTED>', s)
    if re.fullmatch(r'[A-Za-z0-9@#!$%^&*+_.\-]{16,80}', s):
        if re.search(r'[A-Z]', s) and re.search(r'[a-z]', s) and re.search(r'[0-9]', s):
            return '<REDACTED-CRED len=%d>' % len(s)
        if re.fullmatch(r'[0-9a-fA-F]{16,64}', s):
            return '<REDACTED-HEX len=%d>' % len(s)
    return s
for key, path, ranges in RANGES:
    try: data = open(path, 'rb').read()
    except Exception as e: print('!! MISSING %s %s' % (key, e)); continue
    print('@@FILE\t%s\t%d\t%s' % (key, len(data), hashlib.sha256(data).hexdigest()))
    for (a, b) in ranges:
        print('@@RANGE\t%s\t0x%x\t0x%x' % (key, a, b))
        seen=set()
        for m in STR_RE.finditer(data, a, b):
            s = m.group().decode('ascii', 'replace')
            if len(s) > 400: s = s[:400] + '...'
            ss = sanitize(s)
            if ss in seen: continue
            seen.add(ss)
            print('%s\t0x%x\t%s' % (key, m.start(), ss))
