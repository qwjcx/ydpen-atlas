# -*- coding: utf-8 -*-
import os, json, re, hashlib, collections, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
RA = os.path.join(HERE, 'raw', 'a')
sys.path.insert(0, HERE)
from elf_scan import scan

def md5(p):
    return hashlib.md5(open(p,'rb').read()).hexdigest()
def sha(p):
    return hashlib.sha256(open(p,'rb').read()).hexdigest()

atoms = json.load(open(os.path.join(HERE, 'atom_tables.json'), encoding='utf-8'))
mods = atoms

# ---------- file inventory ----------
files = []
for dp, dn, fn in os.walk(RA):
    for f in fn:
        p = os.path.join(dp, f)
        rel = os.path.relpath(p, RA).replace('\\', '/')
        files.append((rel, os.path.getsize(p), hashlib.sha256(open(p,'rb').read()).hexdigest()))
files.sort()
ext = collections.Counter(os.path.splitext(r)[1] for r,_,_ in files)
jsbin = [x for x in files if x[0].endswith('.js.bin')]

# ---------- manifest / cert ----------
m = json.load(open(os.path.join(RA,'manifest.json'), encoding='utf-8'))
cert = m.get('cert', {})
dmap = {r: (s, h) for r,s,h in files}
cert_missing = [k for k in cert if k not in dmap]
cert_ok = 0; cert_bad = []
for k,v in cert.items():
    if k in dmap:
        _, s, h = [x for x in files if x[0]==k][0]
        ok = (s == v['size'] and md5(os.path.join(RA,k)) == v['md5'])
        cert_ok += 1 if ok else 0
        if not ok: cert_bad.append(k)
cert_ext = collections.Counter(os.path.splitext(k)[1] for k in cert)
not_in_cert = [r for r,_,_ in files if r not in cert]

audit = []
audit.append('# L5-01 缃戞槗浜戦煶涔?installed tree audit (redacted)')
audit.append('appName=%s version=%s appid=%s icon=%s' % (m['appName'], m['version'], m['appid'], m.get('icon')))
audit.append('quickjs=%s meta=%s' % (json.dumps(m.get('quickjs'),ensure_ascii=False), json.dumps(m.get('meta'),ensure_ascii=False)))
audit.append('manifest top keys: %s' % ', '.join(m.keys()))
audit.append('props: %s' % json.dumps(m.get('props'), ensure_ascii=False))
audit.append('files total=%d bytes=%d' % (len(files), sum(s for _,s,_ in files)))
audit.append('ext counts: %s' % json.dumps(dict(ext)))
audit.append('js.bin count=%d bytes=%d' % (len(jsbin), sum(s for _,s,_ in jsbin)))
audit.append('images: images/*=%d assets/*.png=%d app_icon.png=%s' % (
    sum(1 for r,_,_ in files if r.startswith('images/')),
    sum(1 for r,_,_ in files if r.startswith('assets/') and r.endswith('.png')),
    'yes' if 'app_icon.png' in dmap else 'no'))
audit.append('cert entries=%d size_sum=%d ext=%s' % (len(cert), sum(v['size'] for v in cert.values()), json.dumps(dict(cert_ext))))
audit.append('cert_match_on_disk=%d cert_mismatch=%d cert_missing_on_disk=%s' % (cert_ok, len(cert_bad), cert_missing))
audit.append('disk files not in cert (%d): %s' % (len(not_in_cert), not_in_cert))
audit.append('so entries:')
for k,v in cert.items():
    if k.endswith('.so'): audit.append('  cert: %s size=%d md5=%s' % (k, v['size'], v['md5']))
for r,s,h in files:
    if r.endswith('.so'): audit.append('  disk: %s size=%d sha256=%s md5=%s' % (r, s, h[:16], md5(os.path.join(RA,r))))
open(os.path.join(HERE,'app_audit.txt'),'w',encoding='utf-8').write('\n'.join(audit)+'\n')

# ---------- ELF report ----------
def cls_methods(r):
    def toks(n):
        i=0; out=[]
        s=n[3:]
        while i < len(s) and s[i].isdigit():
            j=i
            while j < len(s) and s[j].isdigit(): j+=1
            k=int(s[i:j]); out.append(s[j:j+k]); i=j+k
        return out
    res = collections.defaultdict(list)
    for sym in r['defined_syms']:
        n = sym['name']
        if n.startswith('_ZN'):
            t = toks(n)
            if len(t) > 1 and t[0].startswith('JS') and t[0].endswith('Proxy'):
                res[t[0]].append({'name': t[1], 'symbol': n, 'value': sym['value'], 'size': sym['size'], 'type': sym['typ']})
    for k in res: res[k].sort(key=lambda x: x['name'])
    return res

elf = {}
for lib in ['libjsapi_cloudmusic_601418936.so','libbusiness_cloudmusic_601418936.so']:
    p = os.path.join(RA,'libs',lib)
    r = scan(p)
    cm = cls_methods(r)
    dirs = None
    dirs = []
    for sec in r['sections']:
        if sec['name'] in ('.text','.rodata','.data','.dynsym','.dynstr','.rela.dyn','.rela.plt'):
            dirs.append(sec)
    elf[lib] = {
      'file': lib, 'size': r['size'], 'sha256': r['sha256'], 'md5': r['md5'],
      'elf': r['hdr'], 'soname': r['dyn'].get('SONAME'), 'runpath': r['dyn'].get('RUNPATH'),
      'needed_count': len(r['dyn'].get('NEEDED',[])), 'needed': r['dyn'].get('NEEDED',[]),
      'sections_of_interest': dirs,
      'dynsym_total': r['dynsym_total'], 'defined': r['defined'], 'undefined': r['undef'],
      'defined_types': dict(collections.Counter(s['typ'] for s in r['defined_syms'])),
      'defined_syms': [{'name': s['name'], 'value': s['value'], 'size': s['size'], 'typ': s['typ'], 'bind': s['bind']} for s in r['defined_syms']],
      'undef_syms': [s['name'] for s in r['undef_syms']],
      'js_proxy_classes': {k: v for k,v in cm.items()},
    }
    print(lib, 'classes', {k: len(v) for k,v in cm.items()})
json.dump(elf, open(os.path.join(HERE,'elf_report.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=0)

# ---------- strings filtered (redacted) ----------
def decode_strings(path):
    d = open(path,'rb').read()
    return [m.group().decode('ascii','replace') for m in re.finditer(rb'[\x20-\x7e]{4,}', d)]

def scrub(s):
    if ('/data1/' + 'hardware') in s or '/workspace/' in s: return None
    if re.search('MEB' + r'0\d+', s): return None
    return s

so_out = {}
for lib in ['libbusiness_cloudmusic_601418936.so','libjsapi_cloudmusic_601418936.so']:
    ss = [x for x in (scrub(s) for s in decode_strings(os.path.join(RA,'libs',lib))) if x]
    urls = sorted(set(s for s in ss if re.search(r'https?://', s)))
    paths = sorted(set(s for s in ss if s.startswith('/') and len(s) > 3 and ' ' not in s))
    apis = sorted(set(s for s in ss if s.startswith('/music/')))
    ws = sorted(set(s for s in ss if 'websocket' in s or 'ws json' in s))
    keys = sorted(set(s for s in ss if re.search(r'deviceSn|imei|keyid|signature|^sign$|^key=$|appVersion', s)))
    so_out[lib] = {'urls': urls, 'api_paths': apis, 'userdisk_paths': [s for s in paths if s.startswith('/userdisk')], 'ws_strings': ws, 'protocol_keys': keys}
json.dump(so_out, open(os.path.join(HERE,'so_endpoints.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('endpoints saved; apis', len(so_out['libbusiness_cloudmusic_601418936.so']['api_paths']))

# ---------- kw matrix ----------
kw = ['$falcon','$service_proxy','falcon://','Page(','Page','App','onLaunch','onLoad','onShow','onHide','onUnload','onNewOptions','beforeVueInstantiate','pageShowing','pageHidden','created','mounted','beforeDestroy','render','staticRenderFns','__file','_scopeId',
      'getMusicManager','getPersonalManager','getPodCastManager','getControlManager','getMediaPlayerManager','getGlobalManager','getLogManager','getWifiManager','getSystemInfoManager','getUserCenterManager','getCloudMusicMediaList',
      'music','personal','podcast','control','logmanager','wifi','systemInfo','cloudMusicMediaList',
      'MediaPlayerService','mediaPlayerService','parentcontrol-service','userCenter','mediaPlayerListProvider',
      'http','httpBridge','getHttpBridgeManager','$jump','navTo','redirectPage','loadRootPage','setRootComponent','finishApp','$isLogin','getLoginStatus','queryQrcode','pollCheckLoginStatus',
      'cleanUp','downloadFile','getCloudMusicDailyRecommend','searchSongsByKeyword','getCloudMusicMediaLrc','getCloudMusicPlayLink','vip','isY03Theme','themeName']
mat = []
atom_sets = {k: set(v['atoms']) for k,v in atoms.items()}
for term in kw:
    hit = sorted(k for k,s in atom_sets.items() if term in s)
    mat.append('%-30s %3d  %s' % (term, len(hit), ', '.join(h.replace('.js.bin','') for h in hit[:12]) + (' ...' if len(hit)>12 else '')))
open(os.path.join(HERE,'kw_matrix.txt'),'w',encoding='utf-8').write('\n'.join(mat)+'\n')

# ---------- stats ----------
dep = json.load(open(os.path.join(HERE,'depgraph.json'), encoding='utf-8'))
stats = {
 'files': len(files), 'bytes': sum(s for _,s,_ in files),
 'ext': dict(ext), 'js_bin': len(jsbin), 'js_bin_bytes': sum(s for _,s,_ in jsbin),
 'png': ext.get('.png',0), 'so': ext.get('.so',0),
 'atoms_total': sum(v['atom_count'] for v in mods.values()),
 'atoms_distinct_union': len(set().union(*[set(v['atoms']) for v in mods.values()])),
 'wide_total': sum(len(v['wide']) for v in mods.values()),
 'wide_modules': sum(1 for v in mods.values() if v['wide']),
 'dep_nodes': dep['nodes'], 'dep_edges': dep['edges'], 'dep_roots': len(dep['roots']),
 'cert_entries': len(cert), 'cert_ok': cert_ok, 'cert_missing': len(cert_missing), 'cert_ext': dict(cert_ext),
 'cert_size_sum': sum(v['size'] for v in cert.values()),
 'lib_jsapi': {'size': elf['libjsapi_cloudmusic_601418936.so']['size'], 'sha256': elf['libjsapi_cloudmusic_601418936.so']['sha256'],
               'dynsym': elf['libjsapi_cloudmusic_601418936.so']['dynsym_total'], 'defined': elf['libjsapi_cloudmusic_601418936.so']['defined'], 'undef': elf['libjsapi_cloudmusic_601418936.so']['undefined'],
               'needed': elf['libjsapi_cloudmusic_601418936.so']['needed_count'],
               'js_classes': {k: len(v) for k,v in elf['libjsapi_cloudmusic_601418936.so']['js_proxy_classes'].items()}},
 'lib_business': {'size': elf['libbusiness_cloudmusic_601418936.so']['size'], 'sha256': elf['libbusiness_cloudmusic_601418936.so']['sha256'],
               'dynsym': elf['libbusiness_cloudmusic_601418936.so']['dynsym_total'], 'defined': elf['libbusiness_cloudmusic_601418936.so']['defined'], 'undef': elf['libbusiness_cloudmusic_601418936.so']['undefined'],
               'needed': elf['libbusiness_cloudmusic_601418936.so']['needed_count']},
 'api_paths': len(so_out['libbusiness_cloudmusic_601418936.so']['api_paths']),
 'base_urls': so_out['libbusiness_cloudmusic_601418936.so']['urls'],
}
json.dump(stats, open(os.path.join(HERE,'stats.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps({k:v for k,v in stats.items() if k not in ('base_urls',)}, ensure_ascii=False)[:2000])


