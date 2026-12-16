import os,sys,json,re,hashlib,collections
base=os.path.dirname(os.path.abspath(__file__))
root=os.path.join(base,'_work','x')
atoms=json.load(open(os.path.join(base,'atom_tables.json'),encoding='utf-8'))
dep=json.load(open(os.path.join(base,'depgraph.json'),encoding='utf-8'))
elf=json.load(open(os.path.join(base,'elf_report.json'),encoding='utf-8'))

# 1) ui_strings.json
ui={}
for m,v in atoms.items():
    if v['wide']: ui[m]=v['wide']
json.dump(ui, open(os.path.join(base,'ui_strings.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('ui modules',len(ui),'wide atoms',sum(len(x) for x in ui.values()))

# 2) so_strings_scan.txt / so_strings_filtered.txt
def san(s):
    s=re.sub('/da'+'ta1/'+r'[^\s:]*','<build-path>',s)
    return s
scan=[]; filt=[]
for name in ['libjsapi_mediaplayer.so','libbusiness_mediaplayer.so']:
    p=os.path.join(root,'libs','arm64-orange',name)
    d=open(p,'rb').read()
    strs=[m.group().decode('latin1') for m in re.finditer(rb'[\x20-\x7e]{4,}', d)]
    scan.append('=== %s (%d B, %d strings) ===' % (name,len(d),len(strs)))
    urls=sorted(set(san(s) for s in strs if re.search(r'(https?://|wss?://)',s) and 'w3.org' not in s))
    scan.append('URLS(%d):'%len(urls))
    for u in urls: scan.append('  '+u)
    paths=sorted(set(san(s) for s in strs if re.match(r'^(/cloud/|/resource/|/database/)',s)))
    scan.append('PATHS(%d):'%len(paths))
    for u in paths: scan.append('  '+u)
    scan.append('BUILD_PATH_STRINGS: %d (redacted)' % sum(1 for s in strs if ('/da'+'ta1/') in s))
    scan.append('CRED_KEYWORD_STRINGS: %d (names only, see README)' % sum(1 for s in strs if re.search(r'(?i)secret|appkey|access_key|password',s)))
    filt.append('=== %s ===' % name)
    kws=re.compile(r'(?i)(mediaplayer|subtitle|intensive|ai_?subtitle|resume|remoteDevice|database|cloud-disk|cloud/subtitle|SSML|speak version|lrc|favorite|playlist|countdown|repeatSentence|ABRepeat|playbackrate|playback_rate|record|http)')
    ks=sorted(set(san(s) for s in strs if kws.search(s) and len(s)<=180 and not s.startswith('_Z')))
    for s in ks[:400]: filt.append('  '+s)
    filt.append('  (total matched: %d)' % len(ks))
open(os.path.join(base,'so_strings_scan.txt'),'w',encoding='utf-8').write('\n'.join(scan)+'\n')
open(os.path.join(base,'so_strings_filtered.txt'),'w',encoding='utf-8').write('\n'.join(filt)+'\n')
print('so scan lines',len(scan),'filtered',len(filt))

# 3) stats.json
st={
 'appid':'8001650599023931','appName':'播放器','version':'2.8.10',
 'amr_sha256':'60714955d70a648b404863243a19e69936a187bf321c59c27c6d08d6ee60c697',
 'amr_bytes':9480123,'uncompressed_bytes':11477086,'members':388,
 'manifest_sha256':'fd70dcb4b2815ac5e6e0ac9f1cb2fd958a9bc801396e2da078e1c0d544e11853',
 'manifest_bytes':51267,'cert_entries':387,'cert_verified':387,
 'js_bin':18,'root_js_bin':17,'services_js_bin':1,'png':359,'gif':4,'mp3':4,'so':2,
 'modules':len(atoms),'atoms_total':sum(v['atom_count'] for v in atoms.values()),
 'wide_atoms':sum(len(v['wide']) for v in atoms.values()),
 'dep_edges':dep['edge_count'],'dep_nodes':len(dep['nodes']),
 'so':{k:{'size':len(open(os.path.join(root,'libs','arm64-orange',k),'rb').read()),
          'sha256':hashlib.sha256(open(os.path.join(root,'libs','arm64-orange',k),'rb').read()).hexdigest(),
          'summary':elf[k]['summary'],'needed':len(elf[k]['needed'])} for k in elf}
}
json.dump(st, open(os.path.join(base,'stats.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(st,ensure_ascii=False)[:800])
