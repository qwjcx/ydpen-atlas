#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ELF64 summary for the two app-local .so files of the preset amr (raw pkg, Tier 0, not shipped).
Input : RAW (default: ../../../vault_evidence_raw/L5-29/raw/pkg, relative to this script)
Output: elf_report.json, so_strings.txt, so_endpoints.json
Redaction: build paths (absolute source paths, RPATH/RUNPATH values) dropped; hardcoded credential-like
tokens are replaced by <redacted-token len=N> and never printed. No key material stored.
"""
import os, json, struct, hashlib, re

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get('RAW') or os.path.normpath(os.path.join(HERE, '..', '..', '..', 'vault_evidence_raw', 'L5-29', 'raw', 'pkg'))
LIBDIR = os.path.join(RAW, 'libs', 'arm64-orange')

def u16(d,o): return struct.unpack_from('<H', d, o)[0]
def u32(d,o): return struct.unpack_from('<I', d, o)[0]
def u64(d,o): return struct.unpack_from('<Q', d, o)[0]

def parse_elf(path):
    d = open(path,'rb').read()
    assert d[:4] == b'\x7fELF' and d[4] == 2 and d[5] == 1
    e_type, e_machine = u16(d,16), u16(d,18)
    e_flags, ehsize, phentsize, phnum, shentsize, shnum, shstrndx = struct.unpack_from('<IHHHHHH', d, 48)
    e_shoff = u64(d, 40)
    secs = []
    for i in range(shnum):
        o = e_shoff + i*shentsize
        name, typ = u32(d,o), u32(d,o+4)
        flags, addr, off, size = u64(d,o+8), u64(d,o+16), u64(d,o+24), u64(d,o+32)
        link, info, align, entsize = u32(d,o+40), u32(d,o+44), u64(d,o+48), u64(d,o+56)
        secs.append(dict(name=name,type=typ,flags=flags,addr=addr,off=off,size=size,link=link,info=info,align=align,entsize=entsize))
    shstr = secs[shstrndx]
    def cstr(base, off):
        end = d.index(b'\x00', base+off)
        return d[base+off:end].decode('utf-8','replace')
    for s in secs: s['name_s'] = cstr(shstr['off'], s['name'])
    byname = {s['name_s']: s for s in secs}
    dyn = []
    ds = byname.get('.dynamic')
    if ds:
        for o in range(ds['off'], ds['off']+ds['size'], 16):
            dyn.append(struct.unpack_from('<qQ', d, o))
    drs = byname.get('.dynstr'); strs_off = drs['off'] if drs else None
    def dstr(off): return cstr(strs_off, off)
    needed = [dstr(v) for t,v in dyn if t==1]
    soname = [dstr(v) for t,v in dyn if t==14]
    runpath = [dstr(v) for t,v in dyn if t==29]
    rpath = [dstr(v) for t,v in dyn if t==15]
    syms = []
    dsym = byname.get('.dynsym')
    if dsym:
        for i in range(dsym['size']//24):
            o = dsym['off'] + i*24
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', d, o)
            if st_name == 0: continue
            syms.append(dict(name=dstr(st_name), info=st_info, shndx=st_shndx, size=st_size))
    exports = [s for s in syms if s['shndx'] != 0 and (s['info']>>4) in (1,2,10)]
    imports = [s for s in syms if s['shndx'] == 0]
    return dict(file=os.path.basename(path), size=len(d), sha256=hashlib.sha256(d).hexdigest(), md5=hashlib.md5(d).hexdigest(),
        e_type=e_type, e_machine=e_machine, e_flags=e_flags,
        sections=[s['name_s'] for s in secs],
        dt_needed=needed, dt_soname=soname, rpath_present=bool(rpath), dt_runpath=[('<build-path-redacted>' if x else x) for x in runpath],
        dynsym_total=len(syms),
        exports_defined=len(set(s['name'] for s in exports)), imports_undef=len(set(s['name'] for s in imports)),
        export_names=sorted(set(s['name'] for s in exports)),
        import_names=sorted(set(s['name'] for s in imports)),
        symtab_present='.symtab' in byname), d

JSAPI_METHODS = ['loadData','loadHistories','setArticleLevel','parsingResultData','submitArticleData','clearHistories','startOnlineOcr','wipeData','enableHandwritten','disableHandwritten','submitCameraContent']
JSAPI_SIGNALS = ['loadHistoriesFinish','scoreInstructionsFinshed','grammarProblemsFinshed','wordsRecommendedFinshed','rawEssayFinshed','parseDataAllFinshed','submitArticleFinished','submitArticleFailed','onlineOCRFinished','onlineOCRFailed']

def scrub(s):
    if re.search(r'^/(home|root|opt|build|tmp|mnt|data\d)/', s) or '/workspace/' in s: return None
    m = re.search(r'\b(key|keyid|secret|secretkey|token|password|passwd|authorization|bearer)\s*[=:]\s*([^\s;]+)', s, re.I)
    if m:
        s = s.replace(m.group(2), '***')
    if re.fullmatch(r'[A-Za-z0-9+/=_-]{10,}', s) and re.search(r'[a-z]', s) and re.search(r'[A-Z]', s) and re.search(r'\d', s) and not s.startswith(('lib','GLIBC','CXXABI','GCC','_Z')):
        if sum(1 for c in s if c.isdigit()) >= 2 and sum(1 for c in s if c.isupper()) >= 2 and sum(1 for c in s if c.islower()) >= 3:
            return '<redacted-token len=%d>' % len(s)
    return s

def strings(d, minlen=3):
    return [m.group().decode('ascii','replace') for m in re.finditer(rb'[\x20-\x7e]{%d,}' % minlen, d)]

def sanitize_lines(lines):
    out=[]; seen=set()
    for s in lines:
        if len(s) > 240: continue
        if scrub(s) is None: continue
        x = scrub(s)
        if x in seen: continue
        seen.add(x); out.append(x)
    return out

BIZ_KEEP = re.compile(r'(writeserver|writingai|write-server|youdao|ydstitch|article|essay|history|score|grammar|word|sentence|advice|feedback|submit|upload|bindHistory|uniqueKey|originalUserId|userId|ocrPicId|imageBase64|ocrType|writeModel|writeType|stLevel|needTypo|needSave|needCache|CacheMode|needSynonyms|keyid|keyfrom|appVersion|product=|client=|imei=|version=|title|text=|request|server back|deleteOcr|photo|rlogs|quantity|query|action|pinyin|pinYin|error|failed|Failed|speak|http|result|config|historys\.config|Youdao_dict_pen|jpg|clearHistories|loadData|loadHistories|submitArticle|startOnlineOcr|parsingResultData|submitCameraContent|setArticleLevel|enableHandwritten|disableHandwritten|wipeData|parseData|sentsFeedback|isContainGrammarError|errorPosInfos|rawSent|sentId|synInfo|content|clickabled|wordsSlices|grammarCount|grammarArray|wordCount|wordsRecommendedArray|sentCount|rawEssay|fullScore|totalScore|essayAdvice|majorScore|grammarAdvice|topicAdvice|wordAdvice|structureAdvice|essayFeedback|wordNum|code|reason|requestId|time|data|index|type|quantity)$', re.I)
NOISE = re.compile(r'^(invalid |cannot |excessive |type must|parse error|parse_error|string literal|number literal|true literal|false literal|null literal|<parse error>|<uninitialized>|end of input|unknown token|unexpected |; |\[[^a-z]|vector::|iterator|out_of_range|bad |number of |null$|true$|false$|<discarded>|object key|object separator|number overflow|"bytes"|"subtype"|\{"bytes"|\]|\}|null\}|basic_string|std::|NSt|St[0-9]|ZN|CXXABI|GLIBC|GCC:|_ITM|__|ld-linux|\.rela|\.DATA|\.DATA|\.gnu|\.hash|\.text$|\.fini|\.init|\.rodata|\.dynamic|\.got|\.comment|\.eh_frame|\.gcc_except|\.shstrtab|\.dynsym|\.dynstr|\.plt|\.array)')

def readable_biz(lines):
    out=[]
    for s in lines:
        if len(s) < 2 or len(s) > 160: continue
        if s.startswith('_Z') or '.so' in s or s.startswith('GLIBC') or s.startswith('CXXABI') or s.startswith('GCC:') or re.match(r'^/(data\d|workspace)/', s): continue
        if s in ('_edata', '.data', '.bss', '__bss_start', '_end', '__end'): continue
        if NOISE.match(s): continue
        if not BIZ_KEEP.search(s): continue
        out.append(s)
    return sanitize_lines(out)

def main():
    libs = sorted(os.path.join(LIBDIR, n) for n in os.listdir(LIBDIR) if n.endswith('.so'))
    report = {}; lines_out = []; endpoints = {}
    for p in libs:
        rep, d = parse_elf(p); name = rep['file']
        ss = strings(d, 3)
        classes = {}
        for n in rep['export_names']:
            if n.startswith('_ZN7YDALAPI'):
                rest = n[len('_ZN7YDALAPI'):]; parts = []
                while rest and rest[0].isdigit():
                    m = re.match(r'(\d+)', rest); ln = int(m.group(1)); rest = rest[len(m.group(1)):]
                    parts.append(rest[:ln]); rest = rest[ln:]
                if not parts: continue
                if len(parts) == 2 and parts[0] == 'Internal':
                    cls = 'Internal::' + parts[1]; meth = ''
                elif len(parts) >= 2:
                    cls = '::'.join(parts[:-1]); meth = parts[-1]
                elif re.match(r'^(C[12]|D[012])', rest):
                    cls = parts[0]; meth = rest.split('E')[0]
                else:
                    cls = parts[0]; meth = ''
                classes.setdefault(cls, set()).add(meth)
            elif n.startswith('_ZN14JSArticleProxy'):
                rest = n[len('_ZN14JSArticleProxy'):]
                m = re.match(r'(\d+)', rest)
                if m:
                    ln = int(m.group(1)); meth = rest[len(m.group(1)):len(m.group(1))+ln]
                else:
                    meth = rest.split('E')[0]
                classes.setdefault('JSArticleProxy', set()).add(meth)
        rep['app_classes'] = {k: sorted(v) for k,v in sorted(classes.items())}
        if 'jsapi' in name:
            rep['jsapi_class'] = 'Article'
            rep['jsapi_module'] = 'article' if 'article' in ss else None
            rep['jsapi_methods'] = [m for m in JSAPI_METHODS if m in ss]
            rep['jsapi_signals'] = [m for m in JSAPI_SIGNALS if m in ss]
            rep['jsapi_errors'] = [s for s in ['article level must be int!','uniqueKey should be string','article should be string','parse json error:'] if s in ss]
            rep['jsapi_registration_imports'] = sorted(set(x for x in rep['import_names'] if x.startswith(('JS_','custom_init','registerCModule','jquick_'))))
        else:
            rep['jsapi_class'] = None; rep['jsapi_module'] = None
            rep['jsapi_methods'] = []; rep['jsapi_signals'] = []
            rep['jsapi_errors'] = []; rep['jsapi_registration_imports'] = []
        secrets = []
        for s in ss:
            if s.startswith('key=') and len(s) > 8: secrets.append({'kind':'key= form','value_len': len(s)-4})
            elif re.fullmatch(r'[A-Za-z0-9]{16,40}', s) and not re.match(r'^N[A-Za-z0-9_]+E$', s) and sum(c.isdigit() for c in s)>=2 and sum(c.isupper() for c in s)>=2 and sum(c.islower() for c in s)>=3:
                secrets.append({'kind':'standalone high-entropy','value_len': len(s)})
        rep['credential_like_tokens'] = secrets
        report[name] = rep
        cleaned = readable_biz(ss)
        lines_out.append('===== %s =====' % name)
        if 'jsapi' in name:
            keep = set(['article','Article','custom_init_jsapis','registerCModuleLoader','JS_NewCModule','JS_AddModuleExport','JS_NewAtom','JS_SetPropertyStr','JS_SetModuleExport','JS_ThrowTypeError','JS_ToCStringLen2','JS_NewStringLen','OnGCCollect','JSArticleProxy'] + JSAPI_METHODS + JSAPI_SIGNALS + rep['jsapi_errors'])
            cleaned = sanitize_lines([s for s in ss if s in keep])
            lines_out.append('-- JSProxy module registration / class / method / signal / error strings (sanitized) --')
        lines_out.extend(cleaned)
        hosts = sorted(set(s.strip() for s in ss if re.match(r'^https?://[A-Za-z0-9.\-]+$', s.strip()) and 'w3.org' not in s))
        paths = sorted(set(s for s in ss if re.match(r'^/[A-Za-z0-9_\-]+(/[A-Za-z0-9_\-]+)+$', s) and scrub(s) is not None))
        KNOWN = ('product','appVersion','client','imei','keyid','keyfrom','version','title','text','writeModel','writeType','stLevel','userId','needTypo','needSave','isNeedCache','isActionCacheMode','needSynonyms','ocrPicId','imageBase64','ocrType','originalUserId','uniqueKeys','key','action','type','quantity','query')
        params = sorted(set(scrub(s) for s in ss if re.match(r'^[a-zA-Z][A-Za-z0-9]*=[^\s]{1,40}$', s) and scrub(s) is not None and s.split('=')[0] in KNOWN))
        keys_only = sorted(set(k for s in ss for k in re.findall(r'([a-zA-Z][A-Za-z0-9]{2,30})=', s) if len(s)<200))
        endpoints[name] = {'hosts': hosts, 'paths': [x for x in paths if 'writeserver' in x or 'writing' in x], 'kv_params': params, 'kv_keys': keys_only}
    json.dump(report, open(os.path.join(HERE,'elf_report.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(endpoints, open(os.path.join(HERE,'so_endpoints.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
    open(os.path.join(HERE,'so_strings.txt'),'w',encoding='utf-8').write('\n'.join(lines_out)+'\n')
    for n,r in report.items():
        print(n, r['size'], 'exports', r['exports_defined'], 'classes', {k:len(v) for k,v in r['app_classes'].items()}, 'methods', len(r['jsapi_methods']), 'signals', len(r['jsapi_signals']), 'creds', len(r['credential_like_tokens']))
        print('  host/paths:', endpoints[n]['hosts'], endpoints[n]['paths'])

if __name__ == '__main__':
    main()
