#!/usr/bin/env python3
"""L5-36 native-lib report builder.
Usage: python build_native_reports.py <stage_dir> <unpacked_dir> <out_dir>
Inputs in stage_dir: elf_jsapi.json, elf_business.json, m_jsapi.txt, d_jsapi.txt,
m_business.txt, d_business.txt, str_jsapi.json, str_business.json.
Outputs in out_dir: elf_report.json, jsapi_verify_table.json, so_strings_filtered.txt,
so_endpoint_context.json, device_vs_preset.json.
All outputs are redacted: build/RPATH paths dropped, credential-like tokens masked.
"""
import sys, os, json, re, collections, hashlib

STAGE, UNPACKED, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
def rd(p):
    return open(p, encoding='utf-8').read()
def lines(p): return [x.rstrip('\n') for x in rd(p).split('\n') if x.strip() != '']

def load_elf_and_demangle(tag):
    e = json.load(open(os.path.join(STAGE, 'elf_%s.json' % tag), encoding='utf-8'))
    ml = lines(os.path.join(STAGE, 'm_%s.txt' % tag))
    dl = lines(os.path.join(STAGE, 'd_%s.txt' % tag))
    if len(ml) == len(dl):
        e['demangle_map'] = dict(zip(ml, dl))
    else:
        e['demangle_map'] = {m: m for m in ml}
        e['demangle_count_mismatch'] = [len(ml), len(dl)]
    return e

J = load_elf_and_demangle('jsapi')
B = load_elf_and_demangle('business')

def groups(e, prefixes):
    mp = e['demangle_map']
    out = {}
    for pre in prefixes:
        names = sorted({mp.get(x, x) for x in e['defined_global_func'] + e['defined_other'] if mp.get(x, x).startswith(pre)})
        out[pre] = names
    return out

def class_summary(e):
    mp = e['demangle_map']
    c = collections.Counter()
    for x in e['defined_other'] + e['defined_global_func']:
        d = mp.get(x, x)
        if d.endswith(')') and '::' in d:
            head = d.split('(', 1)[0]
            parts = head.split('::')
            pre = '::'.join(parts[:-1]) if len(parts) > 1 else head
            c[pre] += 1
        elif d.startswith('typeinfo for ') or d.startswith('vtable for '):
            c['[RTTI/vtable] ' + d.split(' for ')[-1]] += 1
        else:
            c['[other]'] += 1
    return dict(c.most_common())

def compact_lib(e, pkg_path):
    mp = e['demangle_map']
    return {
        'file': e['file'], 'path_in_pkg': pkg_path, 'bytes': e['bytes'], 'sha256': e['sha256'], 'md5': e['md5'],
        'elf': e['elf'], 'soname': e['soname'], 'needed_count': len(e['needed']), 'needed': e['needed'],
        'sections': e['sections'], 'phdr_types': e['phdr_types'],
        'dynsym_total': e['dynsym_total'], 'dynsym_defined': e['dynsym_defined'], 'dynsym_undef': e['dynsym_undef'],
        'defined_by_bind_type': e['defined_count_by_bind_type'],
        'defined_global_func_demangled': sorted({mp.get(x, x) for x in e['defined_global_func']}),
        'defined_other_demangled': sorted({mp.get(x, x) for x in e['defined_other']}),
        'undefined_names': e['undef'],
    }

elf_report = {
    'snapshot': 'SNAP-2026-12-15', 'appid': '8080282888534774', 'appName': '验证引导',
    'tooling': ['python3 3.12 (custom ELF64 LE parser analyze_elf.py)', 'binutils c++filt (GCC c++filt via ssh stdin)'],
    'libs': [
        compact_lib(J, 'libs/arm64-orange/libjsapi_verify.so'),
        compact_lib(B, 'libs/arm64-orange/libbusiness_verify.so'),
    ],
    'groups_jsapi': groups(J, ['JSVerifyProxy::', 'JQSignal<int>::', 'JQSignal<bool>::', 'YVerifyManager']),
    'groups_business': groups(B, ['YDALAPI::YVerifyManager::', 'YDALAPI::YVerifyManagerPrivate::', 'YDALAPI::YSystemInfoModule::',
                                  'YDALAPI::YSettingManagerModule::', 'YDALAPI::YEnvironment::', 'YDALAPI::YHttpManager::',
                                  'YDALAPI::YHttpCommonParams::', 'YDALAPI::YOCRManager::']),
    'class_summary_jsapi': class_summary(J),
    'class_summary_business': class_summary(B),
}
json.dump(elf_report, open(os.path.join(OUT, 'elf_report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- native JSAPI table ----------
table = {
    'snapshot': 'SNAP-2026-12-15',
    'appid': '8080282888534774',
    'confidence': '静态符号与字符串证据；方法名/签名来自 dynsym 与 .rodata，未反编译、未运行',
    'module_registration': {
        'module_name_atom': 'verify',
        'default_export_atom': 'default',
        'init_log': 'verify_module_init setObjectCreator cppObj:%x ',
        'init_functions': ['custom_init_jsapis', 'registerCModuleLoader', '_verify_proxys (GLOBAL OBJECT)', '_verify_mutex (GLOBAL OBJECT)'],
        'js_globals_state': ['_verify_proxys', '_verify_mutex'],
    },
    'jsapi_class': {
        'class': 'JSVerifyProxy',
        'base': 'JQBaseObject',
        'defined_dynsym_members': ['JSVerifyProxy::startVerify(JQFunctionCallbackInfo&)', 'JSVerifyProxy::startMockVerify(JQFunctionCallbackInfo&)',
                                   'JSVerifyProxy::unloginPageBackButtonClicked(JQFunctionCallbackInfo&)', 'JSVerifyProxy::setVerifyState(int)',
                                   'JSVerifyProxy::initObserver()', 'JSVerifyProxy::OnGCCollect()', 'JSVerifyProxy::~JSVerifyProxy()'],
        'signal': 'verifyStateChanged (atom; JQSignal<int> / _OnSignalMagic<int> in dynsym)',
        'js_methods_exposed': ['startVerify', 'startMockVerify', 'unloginPageBackButtonClicked'],
        'internal_state_methods': ['setVerifyState(int)', 'initObserver()'],
    },
    'business_classes': {
        'YDALAPI::YVerifyManager': ['startVerify()', 'startMockVerify()', 'addJsapiNums()', 'removeJsapiNums()', 'getJsapiCount() const'],
        'YDALAPI::YVerifyManagerPrivate': ['startVerify()', 'checkResponse(cpr::Response const&, rapidjson::GenericDocument&)', 'getVerifyResult(rapidjson::GenericDocument&)', 'licenseVerified()'],
        'YDALAPI::YSystemInfoModule': ['Instance()', 'getMacInfo()', 'getUUIDInfo()', 'getSNInfo()', 'saveLicense(std::string const&, std::string const&)', 'verifyLicense(std::string const&)'],
        'YDALAPI::YSettingManagerModule': ['Instance()', 'isVerified() const', 'licenseFilePath() const'],
        'YDALAPI::YEnvironment': ['usingTestUrl(std::string const&)', 'enabledMockLoginState()'],
        'YDALAPI::YHttpManager': ['Instance()', 'asyncGet(callback, url, cpr::Parameters, HttpPriority, int, cpr::Cookies)'],
        'YDALAPI::YHttpCommonParams': ['getCommonParams(cpr::Parameters&)'],
        'YDALAPI::YOCRManager': ['Instance()', 'removeScanImgs()'],
    },
    'endpoints': [
        {'url': 'https://fanyidan.youdao.com/fanyidanapi/activation/v2/verify', 'role_inferred': '生产激活校验端点', 'lib': 'libbusiness_verify.so', 'confidence': 'URL 字符串【确证】; 生产角色【推断】'},
        {'url': 'https://fanyiegg-test.youdao.com/fanyidanapi/activation/v2/verify', 'role_inferred': '测试激活校验端点（对应 YEnvironment::usingTestUrl）', 'lib': 'libbusiness_verify.so', 'confidence': 'URL 字符串【确证】; 角色【推断】'},
    ],
    'fields_atoms_business': ['uuid', 'data', 'license', 'getVerifyResult', 'licenseSaved', 'YVerifyManager', 'checkResponse', 'r.text', 'r.url', 'r.status_code', 'r.error.message'],
    'request_error_logs': ['request error', 'request result parse error, text:'],
    'license_side_effects': {
        'js_atoms': ['/data/cfg/license', '/userdata/cfg/license', 'fileExists', 'writeToFile', 'open', 'closeBootLogo'],
        'native_methods': ['YSettingManagerModule::isVerified()', 'YSettingManagerModule::licenseFilePath()', 'YVerifyManagerPrivate::licenseVerified()', 'YSystemInfoModule::saveLicense()', 'YSystemInfoModule::verifyLicense()'],
    },
    'runtime_signals_triggering': ['powerButtonLongPress', 'onHomeStart', 'internetConnectChanged', 'isLoginChanged', 'wifiConnectedOperateResult', 'systemEnvCustomPresetAppInstalled'],
    'unknowns': ['请求体/响应体字段级 schema 与签名算法未反编译、未抓包', 'cpr HTTP 头/参数键与 YHttpCommonParams 具体内容未见字符串', 'getVerifyResult 返回码表未逐项映射到 VerifyState'],
}
json.dump(table, open(os.path.join(OUT, 'jsapi_verify_table.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- strings (redacted) ----------
def mask_secret(s):
    if re.match(r'^[0-9a-fA-F]{24,}$', s) or re.match(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])[A-Za-z0-9/+]{20,}={0,2}$', s):
        return s[:2] + '****'
    return s

KEEP_SUB = ['verify', 'Verify', 'license', 'License', 'JSVerifyProxy', 'YVerifyManager', 'YSettingManager', 'YSystemInfoModule',
            'YHttpManager', 'YEnvironment', 'getVerifyResult', 'licenseSaved', 'licenseVerified', 'checkResponse', 'request error',
            'request result parse error', 'r.text', 'r.url', 'r.status_code', 'r.error', 'cpObj', 'uuid', 'pinYinPos', 'pinyinWithNum',
            'fanyidan', 'fanyiegg', 'verifyStateChanged', 'startVerify', 'startMockVerify', 'unloginPageBackButtonClicked', 'setVerifyState',
            'addJsapiNums', 'removeJsapiNums', 'getJsapiCount', 'getSNInfo', 'getMacInfo', 'getUUIDInfo', 'saveLicense', 'verifyLicense',
            'usingTestUrl', 'enabledMockLoginState', 'removeScanImgs', 'asyncGet', 'getCommonParams', 'default']
SECTION_NAMES = {'.shstrtab', '.gnu.hash', '.dynsym', '.dynstr', '.gnu.version', '.gnu.version_r', '.rela.dyn', '.rela.plt', '.init', '.text', '.fini', '.rodata', '.eh_frame_hdr', '.eh_frame', '.gcc_except_table', '.init_array', '.fini_array', '.data.rel.ro', '.dynamic', '.got', '.data', '.bss', '.comment'}
outl = []
outl.append('# L5-36 native library strings (Tier 1, redacted)')
outl.append('# scope: application strings only; mangled symbols listed in elf_report.json (demangled)')
outl.append('# redaction: build-root/RPATH path dropped; credential-like tokens masked; compiler/section strings omitted')
for tag, label in [('jsapi', 'libjsapi_verify.so'), ('business', 'libbusiness_verify.so')]:
    d = json.load(open(os.path.join(STAGE, 'str_%s.json' % tag), encoding='utf-8'))
    outl.append('')
    outl.append('[%s] raw_strings=%d bytes=%d' % (label, d['count'], d['bytes']))
    build_hits = 0; ssml = 0; pinyin = 0; kept = []
    for x in d['strings']:
        s = x['s']
        if re.match(r'^/data[0-9]+/[^\\s]*/workspace', s):
            build_hits += 1; continue
        if s.startswith('_Z') or s in SECTION_NAMES or s.startswith('GCC:') or s.startswith('GLIBC_') or s.startswith('GLIBCXX_') or s.startswith('CXXABI_') or s.startswith('GCC_'):
            continue
        if s.startswith('<speak'):
            ssml += 1; kept.append('%d  [SSML template] %s' % (x['off'], mask_secret(s))); continue
        if ' ai an ang ao ba bai ban bang' in s:
            pinyin += 1; kept.append('%d  [CJK pinyin syllable table, one string, %d bytes, omitted]' % (x['off'], len(s))); continue
        if len(s) < 4: continue
        if re.search(r'(^N[0-9]|^St[0-9]|^\*?Z[A-Za-z]|Weak_result_type|_Sp_counted|Function_handler)', s): continue
        if any(k in s for k in KEEP_SUB):
            kept.append('%d  %s' % (x['off'], mask_secret(s)))
    outl.append('build_path_or_rpath_strings_dropped=%d ssml_templates=%d pinyin_tables=%d' % (build_hits, ssml, pinyin))
    outl += kept
open(os.path.join(OUT, 'so_strings_filtered.txt'), 'w', encoding='utf-8').write('\n'.join(outl) + '\n')

# ---------- endpoint/context probe ----------
def printable_runs(blob):
    runs = []
    cur = []
    for ch in blob:
        if 32 <= ch < 127:
            cur.append(chr(ch))
        else:
            if len(cur) >= 4: runs.append(''.join(cur))
            cur = []
    if len(cur) >= 4: runs.append(''.join(cur))
    return runs
def redact_text(s):
    s = re.sub(r'/data[0-9]+/[^\s]*/workspace[^\s]*', '<build-path-redacted>', s)
    for tok in s.split(' '):
        t = tok.strip()
        if mask_secret(t) != t:
            s = s.replace(t, mask_secret(t))
    return s
ctx_out = {'snapshot': 'SNAP-2026-12-15', 'note': 'printable string context around endpoint/atom offsets; build paths redacted', 'libs': {}}
for tag, label, pats in [
    ('jsapi', 'libjsapi_verify.so', ['verify', 'startVerify', 'startMockVerify', 'unloginPageBackButtonClicked', 'verifyStateChanged', 'verify_module_init']),
    ('business', 'libbusiness_verify.so', ['https://fanyiegg-test.youdao.com/fanyidanapi/activation/v2/verify', 'https://fanyidan.youdao.com/fanyidanapi/activation/v2/verify', 'licenseSaved', 'getVerifyResult'])]:
    b = open(os.path.join(UNPACKED, 'libs', 'arm64-orange', label), 'rb').read()
    lst = []
    for pat in pats:
        idx = b.find(pat.encode())
        if idx < 0:
            lst.append({'pattern': pat, 'found': False}); continue
        lo = max(0, idx - 700); hi = min(len(b), idx + len(pat) + 700)
        runs = [redact_text(r)[:200] for r in printable_runs(b[lo:hi])]
        seen = []; 
        for r in runs:
            if r not in seen: seen.append(r)
        lst.append({'pattern': pat, 'found': True, 'offset': idx, 'window': [lo, hi],
                    'context_strings': seen[:80]})
    ctx_out['libs'][label] = lst
json.dump(ctx_out, open(os.path.join(OUT, 'so_endpoint_context.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print('OK elf_report=%d bytes strings_lines=%d ctx=%d' % (os.path.getsize(os.path.join(OUT, 'elf_report.json')), len(outl), len(json.dumps(ctx_out))))
