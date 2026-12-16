#!/usr/bin/env python3
# L7-04 ASR/WS supplemental scan (Tier 1, sanitized).
import re, os, hashlib
ROOT = os.environ['ROOTFS_X']
TARGETS = [
  ('libyasr2', ROOT + '/oem/YoudaoDictPen/output/libs/libyasr2.so'),
  ('SoundRecord', ROOT + '/oem/YoudaoDictPen/output/SoundRecord'),
  ('SoundPlayer', ROOT + '/oem/YoudaoDictPen/output/SoundPlayer'),
  ('export_core', ROOT + '/etc/miniapp/jsapis/libjsapi_export_core.so'),
  ('export_secondary', ROOT + '/oem/secondary/etc/miniapp/jsapis/libjsapi_export.so'),
  ('ddal_business_core', ROOT + '/oem/YoudaoDictPen/output/libs/libyddal_business_core.so'),
  ('ddal_common_soundrecord', ROOT + '/oem/YoudaoDictPen/output/libs/libyddal_common_soundrecord.so'),
]
STR_RE = re.compile(rb'[\x20-\x7e]{4,}')
MANGLED = re.compile(r'(_Z|__future_base|_Sp_counted|_Bind|_Weak_result|basic_string|std::|NSt|St[0-9]|ZN|GCC:|clang version)')
def sanitize(s):
    s = re.sub(r'/data1/[^\s"\']*', '<BUILD_PATH>', s)
    s = re.sub(r'<BUILD_PATH>.*?(Orange_Package|workspace)[^\s"\']*', '<BUILD_PATH>', s)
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
RX = re.compile(r'(https?://|wss?://|speechasr|longspeechasr|appKey|appSecret|websocket|WebSocket|setUseYDOnlineASR|SetUseYDOnlineASR|asr|ASR|sign|salt|curtime|deviceId|orderId|langType|sampleRate|rate=|format|voice|encoding|chunk|audio|pcm|PCM|json|token|wstoken|app_key|app_secret|sign_type|cur_time)', re.I)
for key, path in TARGETS:
    try: data = open(path, 'rb').read()
    except Exception as e: print('!! MISSING %s %s' % (key, e)); continue
    print('@@FILE\t%s\t%d\t%s' % (key, len(data), hashlib.sha256(data).hexdigest()))
    seen=set(); n=0
    for m in STR_RE.finditer(data):
        s0 = m.group().decode('ascii', 'replace')
        if not RX.search(s0): continue
        if MANGLED.search(s0): continue
        s = sanitize(s0)
        if s in seen: continue
        if len(s) > 600: s = s[:600] + '...'
        seen.add(s); n += 1
        print('%s\t0x%x\t%s' % (key, m.start(), s))
        if n >= 900: print('%s\tTRUNCATED' % key); break
