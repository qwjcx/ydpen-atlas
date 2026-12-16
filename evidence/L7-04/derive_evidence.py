#!/usr/bin/env python3
# L7-04 derive_evidence.py - derive sanitized Tier 1 evidence files from Tier 0 scan outputs.
# Usage: python3 derive_evidence.py [RAW_DIR]   (RAW_DIR defaults to this script's directory)
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = sys.argv[1] if len(sys.argv) > 1 else HERE

def rd(name):
    with open(os.path.join(RAW, name), encoding='utf-8-sig', errors='replace') as f:
        return [l for l in f.read().splitlines() if l.strip()]

def parse_scan(name):
    out, cur = {}, None
    for l in rd(name):
        if l.startswith('@@SECTION '):
            cur = l[10:].strip(); out[cur] = []; continue
        if cur is not None: out[cur].append(l)
    return out

SCAN = parse_scan('_raw_scan.out')

BUILD = re.compile(r'<BUILD_PATH>[^\s"\']*|/[^\s"\']*(?:Orange_Package|ASROffline2\.0|workspace)[^\s"\']*|/data1/[^\s"\']*')
def redact(s):
    if 'BEGIN OPENSSH' in s: return '<REDACTED-KEYBLOCK>'
    s = BUILD.sub('<BUILD_PATH>', s)
    s = re.sub(r'/(?:home|root)/[^\s"\']*', '<SERVER_PATH>', s)
    s = re.sub(r'\b(?:MEB|MEA|MEC)[0-9A-Za-z]{6,}\b', '<SN>', s)
    s = re.sub(r'ydsecret://[^\s"\']+', 'ydsecret://<REDACTED>', s)
    s = re.sub(r'\b192\.168\.\d{1,3}\.\d{1,3}\b', '<pen-ip>', s)
    def keyval(m):
        k, v = m.group(1), m.group(2)
        if v.lower() == 'dictpen_keyid' or v.startswith('<'): return k + '=' + v
        return k + '=<REDACTED>'
    s = re.sub(r'(?i)\b(key|appkey|appsecret|secretkey|secret)=([A-Za-z0-9@#!$^*+_.\-]{4,})', keyval, s)
    def tok(m):
        t = m.group(0)
        if t.startswith('<') or t in ('dictpen_keyid',): return t
        if re.fullmatch(r'(Sec-WebSocket-[A-Za-z0-9]+|TLSv?[0-9._]+|SSLv[0-9.]+|HTTP/[0-9.]+|SHA[0-9]*|MD5|X509[A-Za-z0-9]*|ISO[0-9]+)', t): return t
        cls = sum([bool(re.search(r'[A-Z]', t)), bool(re.search(r'[a-z]', t)), bool(re.search(r'[0-9]', t)), bool(re.search(r'[@#!$%^&*+]', t))])
        if cls >= 3 and len(t) >= 10: return '<REDACTED-CRED len=%d>' % len(t)
        if re.fullmatch(r'[0-9a-fA-F]{16,64}', t): return '<REDACTED-HEX len=%d>' % len(t)
        return t
    if '://' not in s and '%s' not in s and not ('/' in s and ' ' in s):
        s = re.sub(r'(?<![A-Za-z0-9_])[A-Za-z0-9@#!$^*+_.\-]{10,80}(?![A-Za-z0-9_])', tok, s)
    return s

def parse_ctx(name):
    out = []
    for l in rd(name):
        if l.startswith('@@'): continue
        p = l.split('\t')
        if len(p) >= 3: out.append((p[0], p[1], redact(' '.join(p[2:]))))
    return out

CTX = parse_ctx('_raw_ctx.out') + parse_ctx('_raw_ctx_apps.out')

def scan_recs(section, keys=None):
    out = []
    for l in SCAN.get(section, []):
        p = l.split('\t')
        if len(p) < 3: continue
        if keys and p[0] not in keys: continue
        out.append((p[0], p[1], redact(' '.join(p[2:]))))
    return out

def ctx_recs(keys, lo, hi, contains=None):
    out = []
    for k, off, s in CTX:
        if k not in keys: continue
        try: o = int(off, 16)
        except Exception: continue
        if not (lo <= o <= hi): continue
        if contains and not re.search(contains, s, re.I): continue
        out.append((k, off, s))
    return out

def dedupe(rows):
    seen, out = set(), []
    for r in rows:
        if r[2] in seen: continue
        seen.add(r[2]); out.append(r)
    return out

def fmt(r): return '[%s] %s | %s' % (r[0], r[1], r[2])

def write_file(name, title, lines, generic_header=True):
    with open(os.path.join(HERE, name), 'w', encoding='utf-8', newline='\n') as f:
        if generic_header:
            f.write('# L7-04 evidence - ' + title + '\n')
            f.write('# source: SNAP-2026-12-15 rootfs_x (read-only SSH) / preset .amr members read in memory\n')
            f.write('# lines: [input-key] 0xoffset | sanitized printable string (offset = file offset or .amr member offset)\n')
            f.write('#\n')
        for l in lines: f.write(l + '\n')

# ---------- 01 inputs ----------
meta = SCAN.get('meta', [])
lines = ['input key\tpath (relative to rootfs_x)\tbytes\tsha256\tn_strings>=4']
for m in meta:
    p = m.split('\t')
    if len(p) >= 5: lines.append('\t'.join(p[:5]))
mainkeys = set(m.split('\t')[0] for m in meta if len(m.split('\t')) >= 5)
for l in rd('_raw_scan_asr.out'):
    if l.startswith('@@FILE\t'):
        p = l.split('\t')
        if len(p) >= 4:
            lab = '(supplemental scan; repeat of main target)' if p[1] in mainkeys else '(supplemental scan; new target)'
            lines.append('%s\t%s\t%s\t%s\t-' % (p[1], lab, p[2], p[3]))
lines += ['', 'tooling: server python3.12 + pyelftools 0.33 + capstone 5.0.7; raw scans kept in Tier 0 vault, not in evidence/.',
          'note: check_ota_version and check_ota_space are shell scripts; ota_mgr/ota_download/update_engine are stripped ELFs.',
          'note: app_* targets are zip members (libs/arm64-orange/libbusiness_*.so) read from preset .amr; offsets refer to the member.']
write_file('01_inputs.txt', 'input inventory (27 ELF/zip members + 3 supplemental targets)', lines)

# ---------- 02 endpoints ----------
want_url = re.compile(r'^(?:https?|wss?)://.*(?:youdao\.com|adups\.(?:cn|com)|aliyuncs\.com)|^(?:ws|wss)://$|^wss?://127\.0\.0\.1', re.I)
urls = []
for sec in ('urls',):
    for k, off, s in scan_recs(sec):
        if 'w3.org' in s or 'xmlsoap' in s or 'plutinosoft' in s or 'microsoft' in s or 'xbox' in s or 'purl.org' in s or '163.com' in s or 'curl.haxx' in s or 'openssl.org' in s or 'xml' in s.lower():
            continue
        if want_url.search(s): urls.append((k, off, s))
urls = dedupe(urls)
path_re = re.compile(r'^/?(?:teacherp/|zhiyun/|hardware/|device/|front/|fanyi/|mobile/network/|ws/|stream_[a-z]+|device_socket)[A-Za-z0-9_./%{}\-]*')
paths = []
allrecs = []
for sec in SCAN:
    if sec in ('meta', 'symbols'): continue
    allrecs += scan_recs(sec)
allrecs += CTX
for k, off, s in allrecs:
    if len(s) > 110 or ' ' in s or s.startswith('<'): continue
    if path_re.match(s) and not s.startswith('//') and '://' not in s:
        paths.append((k, off, s))
paths = dedupe(paths)
write_file('02_endpoints.txt', 'endpoints (URLs + API paths)', ['== URLs =='] + [fmt(r) for r in urls] + ['', '== API paths =='] + [fmt(r) for r in paths])

# ---------- 03 http common params + signing ----------
b = []
b.append('== YHttpCommonParams string pool (libyddal_business_core.so) ==')
b += [fmt(r) for r in ctx_recs({'ddal_business_core'}, 0x1546a0, 0x154830)]
b.append('')
b.append('== UniversalScan GetCommonParams block (libbusiness_universal_scan.so) ==')
b += [fmt(r) for r in ctx_recs({'app_universal_scan'}, 0x31c00, 0x31d80)]
b.append('')
b.append('== sign/query templates (scan hits) ==')
rx_t = re.compile(r'(mysticTime|signParams|pointParam|keyid|salt=|sign=|keyfrom|mystic|from=%s)', re.I)
b += [fmt(r) for r in dedupe(scan_recs('http') + scan_recs('urls')) if '%s' in r[2] and rx_t.search(r[2])]
b.append('')
b.append('== httpBridge parameter pool (libjsapi_export_core.so 0xef8c0-0xefb40) ==')
b += [fmt(r) for r in ctx_recs({'export_core'}, 0xef8c0, 0xefb40)]
b.append('')
b.append('== app-level sign literals ==')
sel = ctx_recs({'app_parentcontrol'}, 0x3e510, 0x3e545) + ctx_recs({'app_parentcontrol'}, 0x3e660, 0x3e668)
sel += ctx_recs({'app_appstore'}, 0x32117, 0x321a0)
sel += ctx_recs({'app_hiecho','app_littlep'}, 0x3f4c0, 0x3f4f6) + ctx_recs({'app_littlep'}, 0xc2650, 0xc2680)
b += [fmt(r) for r in dedupe(sel)]
b.append('')
b.append('== header / auth-related strings ==')
hdr = re.compile(r'^(User-Agent|Content-Type:?|Content-type|Accept|Accept-Language|Accept-Ranges|Authorization|Cookie|osAppVersion|dictpen_keyid|appKey|appSecret|appId)$')
b += [fmt(r) for r in dedupe(scan_recs('http')) if hdr.match(r[2])]
b.append('')
b.append('== classify/text endpoint context (libyddal_business.so) ==')
b += [fmt(r) for r in ctx_recs({'ddal_business'}, 0x187824, 0x187880)]
write_file('03_http_common_sign.txt', 'HTTP common parameters, headers and signing templates', b)

# ---------- 04 sse ----------
b = ['== SSE strings (all scan hits) =='] + [fmt(r) for r in scan_recs('sse')]
b += ['', '== littlep SSE parse block =='] + [fmt(r) for r in ctx_recs({'app_littlep'}, 0xc2b2e, 0xc3030)]
b += ['', '== littlep event names / dirs =='] + [fmt(r) for r in ctx_recs({'app_littlep'}, 0xbff19, 0xbff73)]
b += ['', '== hiecho SSE block =='] + [fmt(r) for r in ctx_recs({'app_hiecho'}, 0x3f405, 0x3f730)]
write_file('04_sse.txt', 'SSE handshake fields, event names, payload keys', b)

# ---------- 05 websocket ----------
b = ['== WebSocket base / transport strings (scan hits) =='] + [fmt(r) for r in scan_recs('ws')]
b += ['', '== parentcontrol heartbeat + message fields =='] + [fmt(r) for r in ctx_recs({'app_parentcontrol'}, 0x3d650, 0x3d690)]
b += [fmt(r) for r in ctx_recs({'app_parentcontrol'}, 0x40500, 0x407a0)]
b += [fmt(r) for r in ctx_recs({'app_parentcontrol'}, 0x409a0, 0x40b60)]
b += ['', '== universal_scan scanner WS block =='] + [fmt(r) for r in ctx_recs({'app_universal_scan'}, 0x34e20, 0x35395)]
write_file('05_websocket.txt', 'WebSocket handshake, device_socket, scanner WS message fields', b)

# ---------- 06 tts/asr ----------
b = ['== ddal_business YStreamTTS / message fields =='] + [fmt(r) for r in ctx_recs({'ddal_business'}, 0x187c18, 0x187e80)]
b += [fmt(r) for r in ctx_recs({'ddal_business'}, 0x18824e, 0x188650)] + [fmt(r) for r in ctx_recs({'ddal_business'}, 0x189805, 0x189829)]
b += ['', '== app tts hits (scan) =='] + [fmt(r) for r in dedupe(scan_recs('tts_asr', {'export_secondary','app_photograph_reading','app_littlep','app_hiecho','app_universal_scan','app_record'})) if not re.search(r'(speak version|YDPX|reexp|^$)', r[2])]
b += ['', '== photograph-reading /ws/tts fields =='] + [fmt(r) for r in ctx_recs({'app_photograph_reading'}, 0x2d6ea, 0x2e930) if re.search(r'(tts|voice|payload|audio|ws|websocket|timeout|error|json|connect|ttsSource|voiceName|voiceEncoding)', r[2], re.I)]
b += ['', '== app_record /asrapi block =='] + [fmt(r) for r in ctx_recs({'app_record'}, 0x26bc0, 0x26d80)]
b += ['', '== ddal_common_soundrecord speech parameter block =='] + [fmt(r) for r in ctx_recs({'ddal_common_soundrecord'}, 0x14c00, 0x151e2)]
asr = []
for l in rd('_raw_scan_asr.out'):
    p = l.split('\t')
    if len(p) < 3: continue
    k, off, s = p[0], p[1], redact(' '.join(p[2:]))
    if k == 'SoundRecord' and re.search(r'(wss://|speechasr|longspeechasr|appKey|appSecret|sign|salt|curtime|langType|format|rate|channel|asrAudio|asr_result|asr\.result|sendDialogId|sendWavHead|sendAudio|sendText|startSpeech|stopSpeech|setUseYD|setSpeech|onAsr|onConnected|onError|onDisconnected|breakStream|xunfei|XunFei|Genie|SeflWkp|Local|setParam|setSpeechInfo|onTextMessageReceived)', s, re.I):
        asr.append((k, off, s))
    if k == 'libyasr2' and re.search(r'(stream_shortasropenapi|appKey|salt|curtime|signType|sign=|version=v1|channel=1|format=wav|rate=16000|langType|websocket|WaitASREnd|asr\.result|audio\.end|picosha2|asr_result)', s, re.I):
        asr.append((k, off, s))
b += ['', '== SoundRecord + libyasr2 online ASR strings =='] + [fmt(r) for r in dedupe(asr)]
b += ['', '== small snippets: ddal_business_core ASR interface symbol names are in 10_symbols.txt ==']
write_file('06_tts_asr.txt', 'TTS and ASR protocol strings (WS/HTTP/handshake/payload fields)', b)

# ---------- 07 ota ----------
b = ['== ota/update binaries (scan hits) ==']
okeys = {'ota_mgr','update_engine','ota_download','check_ota_version','check_ota_space','ydhal_ota'}
for r in dedupe(scan_recs('ota', okeys)):
    if len(r[2]) <= 230: b.append(fmt(r))
b += ['', '== libdmgr ADUPS endpoints / log lines ==']
for r in dedupe(scan_recs('ota', {'libdmgr'})):
    if re.search(r'(adups|fota|ota/open|keepAlive|checkVersion|reportDown|reportUpgrade)', r[2], re.I) and len(r[2]) <= 230:
        b.append(fmt(r))
b += ['', '== ota_mgr control payload keys =='] + [fmt(r) for r in ctx_recs({'ota_mgr'}, 0x8f00, 0x90d0)]
b += ['', '== ota_download payload keys / update_engine calls =='] + [fmt(r) for r in ctx_recs({'ota_download'}, 0x15560, 0x15a60)]
b += ['', '== update_engine misc/partition CLI =='] + [fmt(r) for r in ctx_recs({'update_engine'}, 0x12960, 0x12c40)] + [fmt(r) for r in ctx_recs({'update_engine'}, 0x132b0, 0x13460)]
write_file('07_ota.txt', 'OTA protocol strings: dmgr endpoints, ota_mgr/ota_download, update_engine misc', b)

# ---------- 08 ubus + shm ----------
b = ['== libydubus_sender yd_* topics ==']
sender = [r for r in scan_recs('ubus_shm', {'ydubus_sender'}) if r[2].startswith('yd_')]
b += ['count=%d' % len(sender)] + [fmt(r) for r in sender]
b += ['', '== libydubus_center receive topics ==']
c = [r for r in scan_recs('ubus_shm', {'ydubus_center'}) if r[2].startswith('uevent.')]
b += ['count=%d' % len(c)] + [fmt(r) for r in c]
b += ['', '== ydubus_sender command templates ==']
b += [fmt(r) for r in scan_recs('ubus_shm', {'ydubus_sender'}) if 'ubus send' in r[2] or 'cmd len' in r[2]]
b += ['', '== libyddal_base_ipc YShm / YShmSync / YShmAsync / YUbusCenter ==']
b += [fmt(r) for r in ctx_recs({'ddal_base_ipc'}, 0x57780, 0x57f00)]
b += ['', '== consumer mapping lines (ddal_base_ipc observers) ==']
b += [fmt(r) for r in ctx_recs({'ddal_base_ipc'}, 0x57cc3, 0x57f30)]
b += ['', '== SoundRecord/SoundPlayer shared-memory names and MsgType ==']
for k, off, s in scan_recs('ubus_shm', {'ddal_common_soundrecord','ddal_common_soundplayer'}):
    if re.search(r'(shm|Shm|MsgType|sem|SoundRecord2Miniapp|Miniapp2SoundRecord|writeShm|WriteShmTask)', s):
        b.append('[%s] %s | %s' % (k, off, s))
for k, off, s in ctx_recs({'ddal_common_soundrecord'}, 0x1519e, 0x151e2):
    b.append('[%s] %s | %s' % (k, off, s))
for k, off, s in ctx_recs({'ddal_common_soundplayer'}, 0xf1e8, 0xf240):
    b.append('[%s] %s | %s' % (k, off, s))
b += ['', '== ota_mgr shared memory paths ==']
for k, off, s in ctx_recs({'ota_mgr'}, 0x8b70, 0x8bc0):
    b.append('[%s] %s | %s' % (k, off, s))
b += [fmt(r) for r in scan_recs('ubus_shm', {'ota_mgr'}) if re.search(r'(shm|yd_ota|sem)', r[2])]
write_file('08_ubus_shm.txt', 'ubus topics/messages and shared-memory/semaphore protocol strings', b)

# ---------- 09 disasm signs ----------
keep_call = re.compile(r'(createUuid|getSecsSinceEpoch|truncate|insert|append|sha256|md5Hex|MD5|getTimestampWithMilliseconds|getHardwarePushSign|getDeviceProductionInfo|getSNInfo|getDeviceSKUInfo|YSystemInfoModule|split|introsort|insertion_sort|emplace|PairC|PairD|AddERK|__sprintf_chk|reserve|substr|replace_aux)')
out = []
for l in rd('_raw_disasm_signs.out'):
    if l.startswith('TARGET') or l.startswith('FUNC'):
        out.append(l); continue
    m = re.match(r'\s+(0x[0-9a-f]+)\s+(\w+)\s+(.*)$', l)
    if not m: continue
    addr, kind, txt = m.groups()
    if kind == 'lit':
        out.append('  %s lit  %s' % (addr, redact(txt)))
    elif kind == 'call':
        if re.search(r'__stack_chk_fail|_Unwind_Resume|string.*(_M_dispose|_M_construct|C1EOS|D1Ev|D2Ev)', txt): continue
        if '_Rb_tree' in txt and 'emplace' in txt: nm = 'std::map::emplace'
        elif 'basic_string' in txt and 'insert' in txt: nm = 'std::string::insert'
        elif 'basic_string' in txt and 'append' in txt: nm = 'std::string::append'
        elif 'basic_string' in txt and 'substr' in txt: nm = 'std::string::substr'
        elif 'basic_string' in txt and 'reserve' in txt: nm = 'std::string::reserve'
        elif 'basic_string' in txt and 'replace_aux' in txt: nm = 'std::string::replace_aux'
        elif 'cpr' in txt and 'split' in txt: nm = 'cpr::util::split'
        elif 'cpr' in txt and 'Pair' in txt: nm = 'cpr::Pair'
        elif 'cpr' in txt and 'Add' in txt: nm = 'cpr::CurlContainer::Add'
        elif 'CurlHolder' in txt or 'GetContent' in txt: nm = 'cpr::payload->content'
        elif 'introsort' in txt or 'insertion_sort' in txt or 'unguarded_linear_insert' in txt: nm = 'std::sort'
        else:
            short = txt.strip()
            if len(short) > 90: short = short[:90] + '...'
            nm = short
        out.append('  %s call %s' % (addr, nm))
write_file('09_disasm_signs.txt', 'AArch64 disassembly summary of signing functions (capstone 5.0.7)', out)

# ---------- 10 symbols ----------
symrows = []
for l in SCAN.get('symbols', []):
    p = l.split('\t')
    if len(p) < 2: continue
    symrows.append((p[0], p[1]))
rules = {
 'ddal_business': r'ZhiyunSign|YStreamTTS',
 'ddal_business_core': r'YHttpCommonParams|YRecordCenter.*(setUseYDOnlineASR|startSpeech|startSpeechAsrTrans|startSpeechXunfei|sendSpeechTextData)|YSoundRecordInterface.*(setUseYDOnlineASR|startSpeech|startSpeechAsrTrans|startSpeechXunfei|sendSpeechTextData)|YSpeechAsrManager',
 'ddal_base': r'YWebSocket',
 'ddal_base_ipc': r'YShm|YUbusSender|YUbusCenter',
 'export_secondary': r'JSStreamTTSProxy|StreamTTS',
 'app_parentcontrol': r'PayloadSignParams|getHardwarePushSign|YAWebSocketEngine',
 'app_universal_scan': r'YUniversalScanWebsocket',
 'app_littlep': r'parseAppendSSEData|YHttpSSE',
 'app_hiecho': r'YHttpSSE',
 'ddal_common_soundplayer': r'WriteShmTask|writeMsg',
 'ddal_common_soundrecord': r'writeShm|writeMsg',
 'ota_mgr': r'ota_|dmgr_|OTA|ydubus',
 'ota_download': r'ota_|dmgr_|OTA|ydubus',
 'update_engine': r'misc|update_version|ota',
 'ydhal_ota': r'^ota_',
}
b = []
for k, rx in rules.items():
    m = [s for (kk, s) in symrows if kk == k and re.search(rx, s)]
    m = list(dict.fromkeys(m))
    b.append('== %s (%d) ==' % (k, len(m)))
    b += ['[%s] %s' % (k, s) for s in m[:180]]
write_file('10_symbols.txt', 'protocol-relevant dynamic symbol names', b)

# ---------- 11 errors ----------
b = []
ekeys = ['ddal_business_core','ddal_business','ddal_base','export_core','export_secondary','app_hiecho','app_littlep','app_parentcontrol','app_universal_scan','app_photograph_reading','app_record','app_appstore','ota_mgr','ota_download','update_engine']
erx = re.compile(r'(sse_failure|errorcode|errcode|errmsg|errorCode|errorMsg|result\.|status_code|httpRet|retCode|timeout|denied|expired|invalid|fail|error|code=|otp|ota_)', re.I)
noise = re.compile(r'(__stack_chk_fail|NPT_|TLS_|NSt|St[0-9]|_Z|basic_string|precondition|Precondition)')
for k in ekeys:
    m = [r for r in dedupe(scan_recs('errors', {k})) if erx.search(r[2]) and not noise.search(r[2]) and len(r[2]) <= 200]
    b.append('== %s (%d) ==' % (k, len(m)))
    b += [fmt(r) for r in m[:60]]
    b.append('')
write_file('11_error_branches.txt', 'error fields and error-branch strings (protocol-relevant subset)', b)

print('derived files:', sorted(f for f in os.listdir(HERE) if re.match(r'^[0-9]{2}_.*[.]txt$', f)))
