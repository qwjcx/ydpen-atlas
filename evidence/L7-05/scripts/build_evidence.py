#!/usr/bin/env python3
# Build sanitized Tier-1 evidence files for L7-05 from raw scan outputs.
# usage: build_evidence.py <ROOTFS_X> <WORKDIR> <PUBDIR>
import os, re, sys, json, hashlib, glob
ROOT, WORK, PUB = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(PUB, exist_ok=True)
EXTRA = []
_rf = os.environ.get('REDACT_FILE')
if _rf and os.path.exists(_rf):
    EXTRA = json.load(open(_rf))
RED = [
 (re.compile(r'ydsecret://[^\s\'\"]+'), 'ydsecret://<REDACTED-CRED>'),
 (re.compile(r'zip -qm -rP \S+'), 'zip -qm -rP <REDACTED-CRED>'),
 (re.compile(r'/data1/hardware/[^\s\'\"]*'), '<BUILD_PATH>'),
]
for _lit in EXTRA:
    RED.append((re.compile(re.escape(_lit)), '<REDACTED-CRED len={}>'.format(len(_lit))))
def sanitize(s):
    for rx, rep in RED: s = rx.sub(rep, s)
    return s
def w(name, text):
    open(os.path.join(PUB, name), 'w', encoding='utf-8', newline='\n').write(sanitize(text))
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
# 01 inputs
TARGETS = [
 'oem/YoudaoDictPen/output/libs/libyddal_business_core.so',
 'oem/YoudaoDictPen/output/libs/libyddal_business.so',
 'oem/YoudaoDictPen/output/libs/libyddal_base_core.so',
 'etc/miniapp/jsapis/libjsapi_export_core.so',
 'oem/secondary/etc/miniapp/jsapis/libjsapi_export.so',
 'usr/lib/libydhal_logging.so', 'usr/bin/hal-log', 'usr/lib/libzlog.so.1.2', 'usr/bin/zlog-chk-conf',
 'oem/YoudaoDictPen/output/SoundPlayer', 'oem/YoudaoDictPen/output/SoundRecord', 'oem/YoudaoDictPen/output/ResourceManager',
 'usr/bin/CaptureFrame', 'oem/YoudaoDictPen/output/libs/libYoudaoStitch.so',
 'oem/secondary/etc/miniapp/resources/presetpkgs/8001654057944134.amr',
]
lines = ['# L7-05 inputs (SNAP-2026-12-15 rootfs_x, read-only)', '# path (relative to rootfs_x)\tbytes\tsha256']
for t in TARGETS:
    p = os.path.join(ROOT, t)
    lines.append('{}\t{}\t{}'.format(t, os.path.getsize(p), sha(p)))
w('01_inputs.txt', '\n'.join(lines) + '\n')
# 02 scan hits
d = json.load(open(os.path.join(WORK, 'scan_report.json')))
rows = []
for k, v in sorted(d['hits'].items(), key=lambda kv: -sum(b['n'] for a, b in kv[1]['kw'].items() if a != 'apm')):
    kw = {a: b['n'] for a, b in v['kw'].items() if a != 'apm'}
    if kw: rows.append('{}\t{}\t{}'.format(k, v['size'], json.dumps(kw, ensure_ascii=False)))
w('02_scan_hits.txt', '# keyword scan over rootfs_x (sudo read-only); apm-only hits omitted\n' + '\n'.join(rows) + '\n')
# 03 zlog configs
out = ['# zlog configs under rootfs_x (usr/configs + oem/YoudaoDictPen/output/configs)']
ps = sorted(glob.glob(os.path.join(ROOT, 'usr/configs/zlog*.conf'))) + sorted(glob.glob(os.path.join(ROOT, 'oem/YoudaoDictPen/output/configs/zlog*.conf')))
out.append('# count={}'.format(len(ps)))
for p in ps:
    b = open(p, 'rb').read()
    out.append('##### {} bytes={} sha256={}'.format(os.path.relpath(p, ROOT), len(b), hashlib.sha256(b).hexdigest()))
    out.append(b.decode('utf-8', 'replace').rstrip())
w('03_zlog_configs.txt', '\n'.join(out) + '\n')
# 04 zlog users
pairs = [
 ('usr/bin/hal-log', 'usr/configs/zlog_hal_log_test.conf'),
 ('usr/bin/wifi-manager', 'usr/configs/zlog_wifi_manager.conf'),
 ('usr/bin/input_subsytem_monitor', 'usr/configs/zlog_input_evt_mon.conf'),
 ('usr/bin/ueventmon', 'usr/configs/zlog_uevent_monitor.conf'),
 ('usr/bin/bt-manager', 'usr/configs/zlog_bt_manager.conf'),
 ('usr/lib/libfalcon.so', 'oem/YoudaoDictPen/output/configs/zlog_miniapp.conf'),
 ('oem/YoudaoDictPen/output/libs/libyddal_business_core.so', 'oem/YoudaoDictPen/output/configs/zlog_miniapp.conf'),
 ('oem/YoudaoDictPen/output/ResourceManager', 'oem/YoudaoDictPen/output/configs/zlog_resourcemanager.conf'),
 ('oem/YoudaoDictPen/output/SoundPlayer', 'oem/YoudaoDictPen/output/configs/zlog_soundplayer.conf'),
 ('oem/YoudaoDictPen/output/SoundRecord', 'oem/YoudaoDictPen/output/configs/zlog_soundrecord.conf'),
]
out = ['# binary -> zlog config literal (grep of printable strings; path string as it appears)', 'binary\tconfig']
for b, c in pairs:
    data = open(os.path.join(ROOT, b), 'rb').read()
    ok = c.encode() in data or os.path.basename(c).encode() in data
    out.append('{}\t{}\tpresent={}'.format(b, c, ok))
out.append('# configs with no direct referencing binary found: zlog_dictpen.conf, zlog_service.conf, zlog_player.conf, zlog_recorder.conf, zlog_sysconfig_manager.conf, zlog_hal_bluetooth.conf')
w('04_zlog_users.txt', '\n'.join(out) + '\n')
# 05-09 strings
for src, dst in [('libyddal_base_core_logrep.txt','05_strings_base_core_logspy.txt'),('libyddal_business_core_logrep.txt','06_strings_business_core_logmanager.txt'),('libyddal_business_logrep.txt','07_strings_business_uploadapplog.txt'),('libjsapi_export_core_logrep.txt','08_strings_jsapi_export_core_logmanager.txt'),('libydhal_logging.txt','09a_strings_hal_logging.txt'),('hal_log.txt','09b_strings_hal_log.txt')]:
    w(dst, open(os.path.join(WORK, 'out', src)).read())
# 10-13 disasm filtered
def sections(path, keep):
    txt = open(path).read().split('\n'); out = []; on = False
    for ln in txt:
        if ln.startswith('===== '):
            on = bool(keep(ln))
        if on: out.append(ln)
    return out
w('10_disasm_logmanager_initlogspy.txt', '\n'.join(sections(os.path.join(WORK,'out','disasm_libyddal_business_core.txt'), lambda l: ('YLogManagerModule' in l or 'initLogSpy' in l or 'YStartupModulePrivate10initLogSpy' in l or 'YStartupModulePrivate26initLogSpyForLearningTrack' in l or 'YUploadFileManager' in l) and '_ZNSt' not in l and '_ZNKSt' not in l and '_ZTV' not in l)) + '\n')
def keep_spy(l):
    nm = l.split()[-1]
    return ('YLogSpy' in nm or 'ILogSpy' in nm) and not nm.startswith('_ZNSt') and not nm.startswith('_ZNKSt') and not nm.startswith('_ZTV')
w('11_disasm_logspy_engine.txt', '\n'.join(sections(os.path.join(WORK,'out','disasm_libyddal_base_core_logspy.txt'), keep_spy)) + '\n')
def keep_uapload(l):
    nm = l.split()[-1]
    return 'YUploadAppLogModule' in nm and not nm.startswith('_ZNSt') and not nm.startswith('_ZNKSt') and not nm.startswith('_ZTV') and not nm.startswith('_ZZNSt')
w('12_disasm_uploadapplog.txt', '\n'.join(sections(os.path.join(WORK,'out','disasm_uploadapplog.txt'), keep_uapload)) + '\n')
def keep_ctei(l):
    nm = l.split()[-1]
    return 'YCteiReporter' in nm and not nm.startswith('_ZNSt') and not nm.startswith('_ZNKSt') and not nm.startswith('_ZTV')
w('13_disasm_ctei.txt', '\n'.join(sections(os.path.join(WORK,'out','disasm_ctei.txt'), keep_ctei)) + '\n')
# 14 syms merged
out = []
for f in ['syms_business_core.tsv','syms_base_core.tsv','syms_business.tsv','syms_jsapi_export_core.tsv','syms_jsapi_export_secondary.tsv']:
    out.append(open(os.path.join(WORK, 'out', f)).read().rstrip())
w('14_syms_log_report.tsv', '\n'.join(out) + '\n')
# 17 applog paths
out = ['# syslog.conf', open(os.path.join(ROOT, 'etc/syslog.conf')).read().rstrip(), '', '# run* stdout/stderr redirect lines -> /userdata/applog/*']
for p in sorted(glob.glob(os.path.join(ROOT, 'usr/bin/run*'))):
    try: b = open(p, 'rb').read()
    except OSError: continue
    if b'\x00' in b[:200]: continue
    for ln in b.decode('utf-8', 'replace').splitlines():
        if ('applog' in ln or 'LOG_FILE' in ln or 'corefile' in ln) and len(ln) < 300:
            out.append('{}: {}'.format(os.path.relpath(p, ROOT), ln.strip()))
w('17_applog_paths.txt', '\n'.join(out) + '\n')
# 18 url scan (youdao/adups only)
out = []
for ln in open(os.path.join(WORK, 'report_urls_raw.txt'), encoding='utf-8', errors='replace'):
    if ('youdao' in ln or 'adups' in ln or 'tydevice' in ln or 'tydm' in ln) and 'unicode.org' not in ln: out.append(ln.rstrip())
w('18_urls_scan.txt', '\n'.join(out) + '\n')
print('built', len(os.listdir(PUB)))