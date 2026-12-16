#!/usr/bin/env python3
# L7-04 protocol scanner (Tier 1). Read-only against the unpacked snapshot tree.
# Emits sanitized printable strings and dynamic symbols; never writes to the target.
import sys, os, re, io, zipfile, hashlib
from collections import OrderedDict

ROOT = os.environ['ROOTFS_X']
PRESET = ROOT + '/oem/secondary/etc/miniapp/resources/presetpkgs'
LIBS = ROOT + '/oem/YoudaoDictPen/output/libs'

TARGETS = [
  ('ddal_business_core', 'file', LIBS + '/libyddal_business_core.so'),
  ('ddal_business', 'file', LIBS + '/libyddal_business.so'),
  ('ddal_base', 'file', LIBS + '/libyddal_base.so'),
  ('ddal_base_core', 'file', LIBS + '/libyddal_base_core.so'),
  ('ddal_base_ipc', 'file', LIBS + '/libyddal_base_ipc.so'),
  ('ddal_common_soundrecord', 'file', LIBS + '/libyddal_common_soundrecord.so'),
  ('ddal_common_soundplayer', 'file', LIBS + '/libyddal_common_soundplayer.so'),
  ('ddal_common_resourcemanager', 'file', LIBS + '/libyddal_common_resourcemanager.so'),
  ('export_core', 'file', ROOT + '/etc/miniapp/jsapis/libjsapi_export_core.so'),
  ('export_secondary', 'file', ROOT + '/oem/secondary/etc/miniapp/jsapis/libjsapi_export.so'),
  ('ota_mgr', 'file', ROOT + '/usr/bin/ota_mgr'),
  ('ota_download', 'file', ROOT + '/usr/bin/ota_download'),
  ('update_engine', 'file', ROOT + '/usr/bin/update_engine'),
  ('check_ota_version', 'file', ROOT + '/usr/bin/check_ota_version'),
  ('check_ota_space', 'file', ROOT + '/usr/bin/check_ota_space'),
  ('ydhal_ota', 'file', ROOT + '/usr/lib/libydhal_ota.so'),
  ('libdmgr', 'file', ROOT + '/usr/lib/libdmgr.so.1'),
  ('ydubus_sender', 'file', ROOT + '/usr/lib/libydubus_sender.so'),
  ('ydubus_center', 'file', ROOT + '/usr/lib/libydubus_center.so'),
  ('app_hiecho', 'zip', PRESET + '/8001712908385557.amr', 'libs/arm64-orange/libbusiness_hiecho.so'),
  ('app_littlep', 'zip', PRESET + '/8001707294117702.amr', 'libs/arm64-orange/libbusiness_littlep.so'),
  ('app_parentcontrol', 'zip', PRESET + '/8001671616562847.amr', 'libs/arm64-orange/libbusiness_parentcontrol.so'),
  ('app_universal_scan', 'zip', PRESET + '/8001684209830578.amr', 'libs/arm64-orange/libbusiness_universal_scan.so'),
  ('app_photograph_reading', 'zip', PRESET + '/8001735023580768.amr', 'libs/arm64-orange/libbusiness_photograph_reading.so'),
  ('app_ai_camera', 'zip', PRESET + '/8001699004677776.amr', 'libs/arm64-orange/libbusiness_ai_camera.so'),
  ('app_record', 'zip', PRESET + '/8001670668055425.amr', 'libs/arm64-orange/libbusiness_record.so'),
  ('app_appstore', 'zip', PRESET + '/8001657592345846.amr', 'libs/arm64-orange/libbusiness_appstore.so'),
]

STR_RE = re.compile(rb'[\x20-\x7e]{4,}')

def sanitize(s):
    s = s.replace('/data1/hardware', '<BUILD_PATH>')
    s = re.sub(r'/data1/[^\s"\']*', '<BUILD_PATH>', s)
    s = re.sub(r'\bMEB[0-9A-Za-z]{6,}\b', '<SN>', s)
    s = re.sub(r'ydsecret://[^\s"\']+', 'ydsecret://<REDACTED>', s)
    s = re.sub(r'\b192\.168\.\d{1,3}\.\d{1,3}\b', '<pen-ip>', s)
    s = re.sub(r'(?i)((?:appsecret|secretkey|appkey|secret|keyid|key)["\']?\s*[:=]\s*["\']?)([A-Za-z0-9@#!$^*+_.\-]{6,})', r'\1<REDACTED>', s)
    s = re.sub(r'(?i)([?&](?:sign|key|token|secret|app_key|app_secret|appkey|appsecret)=)([^&\s"\']{6,})', r'\1<REDACTED>', s)
    if re.fullmatch(r'[A-Za-z0-9@#!$%^&*+_\-]{16,80}', s):
        if re.search(r'[A-Z]', s) and re.search(r'[a-z]', s) and re.search(r'[0-9]', s):
            return '<REDACTED-CRED len=%d>' % len(s)
        if re.fullmatch(r'[0-9a-fA-F]{16,64}', s):
            return '<REDACTED-HEX len=%d>' % len(s)
    return s

def load_targets():
    out = OrderedDict()
    for t in TARGETS:
        key, kind, path = t[0], t[1], t[2]
        try:
            if kind == 'file':
                data = open(path, 'rb').read()
                rel = os.path.relpath(path, ROOT)
            else:
                z = zipfile.ZipFile(path)
                data = z.read(t[3])
                rel = os.path.relpath(path, ROOT) + '!' + t[3]
        except Exception as e:
            print('!! MISSING %s: %s' % (key, e), file=sys.stderr)
            continue
        out[key] = dict(data=data, rel=rel, sha=hashlib.sha256(data).hexdigest(), size=len(data))
    return out

MANGLED = re.compile(r'(_Z|__future_base|_Sp_counted|_Bind|_Weak_result|basic_string|std::|NSt|St[0-9]|ZN|GCC:|clang version)')

def strings_of(data):
    for m in STR_RE.finditer(data):
        yield m.start(), m.group().decode('ascii', 'replace')

def section_meta(T):
    print('@@SECTION meta')
    for k, v in T.items():
        n = sum(1 for _ in STR_RE.finditer(v['data']))
        print('%s\t%s\t%d\t%s\t%d' % (k, v['rel'], v['size'], v['sha'], n))

def section_symbols(T):
    from elftools.elf.elffile import ELFFile
    pat = re.compile(r'(?i)(sign|sse|websocket|streamtts|tts|asr|speech|shm|sem|ota|misc|ubus|commonparam|http|ignore|heart|device_socket|wstoken|scanner)')
    print('@@SECTION symbols')
    for k, v in T.items():
        if not v['data'][:4] == b'\x7fELF': continue
        try:
            elf = ELFFile(io.BytesIO(v['data']))
            symtab = elf.get_section_by_name('.dynsym')
        except Exception:
            continue
        if symtab is None: continue
        seen = set()
        for sym in symtab.iter_symbols():
            name = sym.name
            if not name or name in seen: continue
            if not pat.search(name): continue
            seen.add(name)
            if len(seen) > 600: break
            print('%s\t%s' % (k, sanitize(name)))

GROUPS = OrderedDict([
 ('urls', (None, re.compile(r'(https?://|wss?://|ws/scanner|device_socket|/ws/tts)', re.I))),
 ('http', (['ddal_business_core','ddal_business','ddal_base','ddal_base_core','export_core','export_secondary','app_hiecho','app_littlep','app_parentcontrol','app_universal_scan','app_photograph_reading','app_ai_camera','app_record','app_appstore'], re.compile(r'(mysticTime|signParams|pointParam|keyid|dictpen_keyid|sign_type|signType|curtime|cur_time|salt|appKey|appSecret|secretKey|keyId|appId|osAppVersion|deviceSn|deviceSku|deviceId|Content-Type|Content-type|Accept|Authorization|User-Agent|Cookie|httpBridge|YHttpCommonParams|CommonParams|sign=|&sign|keyfrom|imei|enterpoint|pubkey)', re.I))),
 ('sse', (None, re.compile(r'(text/event-stream|EventSource|\[DONE\]|dictpen_show_text|dictpen_receive_done|tts_sentence|tts_base64|tts_file_path|reasoningText|understandText|sse_failure|event:begin|event:message|event:end|event:error|parseAppendSSEData|asyncSSE|YHttpSSE|httpSSE|sseTmpData|splitTransformData|requestData ===|SseTask|sseError|sseCode)', re.I))),
 ('ws', (None, re.compile(r'(WebSocket|websocket|ws handshake|onTextMessageReceived|onBinaryMessageReceived|heart_beat|heartbeat|device_socket|wstoken|auth\.success|app_key=|sign_type|cur_time|device_sku|device_name=|ws/scanner|ws/tts|wss://|ws://|YAWebSocket|YWebSocket|websocketpp|onConnected|onDisconnected|sendLoginMsg|sendTextMsg|MsgContent|asio_for_ws)', re.I))),
 ('tts_asr', (['app_record','export_secondary','export_core','app_littlep','app_hiecho','app_universal_scan','app_photograph_reading','app_ai_camera','ddal_business','ddal_business_core','ddal_base','app_appstore','ddal_common_soundplayer','ddal_common_soundrecord'], re.compile(r'(asrapi|speechasr|tts|asr|zhiyun|ssml|streamt|speech|sentence|voice|prosody|pcm|audio|wav|mp3|rate=16000|channel|format=|langType|appKey|appSecret|signType|salt|curtime)', re.I))),
 ('ota', (['ota_mgr','ota_download','update_engine','check_ota_version','check_ota_space','ydhal_ota','libdmgr','ddal_business_core','ddal_business','app_appstore'], re.compile(r'(ota|update_engine|misc|boot_a|boot_b|slot|payload|uboot|upgrade|version|download|verify|md5|sha256|error|retry|timeout|json|yd_ota|control|status|progress|ab_|factory|wipe)', re.I))),
 ('errors', (['ddal_business_core','ddal_business','ddal_base','ddal_base_core','export_core','export_secondary','app_hiecho','app_littlep','app_parentcontrol','app_universal_scan','app_photograph_reading','app_ai_camera','app_record','app_appstore','ota_mgr','ota_download','update_engine'], re.compile(r'(error|err_|fail|invalid|missing|timeout|retry|denied|expired|not found|not support|unsupported|abort|refuse|errorcode|errcode|errorCode|errCode|errmsg|status_code|http_code|retCode|ret_code|sse_failure)', re.I))),
 ('ubus_shm', (['ydubus_sender','ydubus_center','ddal_base_ipc','ddal_common_soundrecord','ddal_common_soundplayer','ota_mgr','ddal_base','export_secondary','app_parentcontrol'], re.compile(r'(yd_[a-z0-9_]+\.[a-z0-9_.]+|uevent\.[a-z0-9_.]+|ubus|shm|sem_|semaphore|MsgType|YShm|writeShm|readShm|SoundRecord2Miniapp|Miniapp2SoundRecord|/userdata/shm|/dev/shm|ShareRing)', re.I))),
])

def section_group(T, name, keys, rx, maxper=1500, nomangle=True):
    print('@@SECTION %s' % name)
    for k, v in T.items():
        if keys is not None and k not in keys: continue
        seen = set()
        n = 0
        for off, s in strings_of(v['data']):
            if not rx.search(s): continue
            if nomangle and MANGLED.search(s): continue
            ss = sanitize(s)
            if ss in seen: continue
            seen.add(ss)
            print('%s\t0x%x\t%s' % (k, off, ss))
            n += 1
            if n >= maxper:
                print('%s\tTRUNCATED at %d' % (k, maxper))
                break

def main():
    want = set(sys.argv[1:])
    T = load_targets()
    def on(n): return (not want) or (n in want)
    if on('meta'): section_meta(T)
    if on('symbols'): section_symbols(T)
    for name, (keys, rx) in GROUPS.items():
        if on(name): section_group(T, name, keys, rx)
    return 0

if __name__ == '__main__':
    sys.exit(main())