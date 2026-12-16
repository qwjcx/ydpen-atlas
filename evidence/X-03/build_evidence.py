#!/usr/bin/env python3
# X-03 build_evidence.py: derive public evidence JSON from inventory + probe outputs
import os,json,re,struct,zlib,base64,collections,datetime
HERE=os.path.dirname(os.path.abspath(__file__))
BASE=os.path.abspath(os.path.join(HERE,'..','..'))
OUT=os.path.join(HERE,'out')
def load(p): return json.load(open(p,encoding='utf-8'))
def main():
    inv=load(os.path.join(BASE,'inventory.json'))
    items=inv['items']
    # ---- static resource index ----
    domains={
      'oem_output':'oem/YoudaoDictPen/output/',
      'oem_miniapp_resources':'oem/secondary/etc/miniapp/resources/',
      'system_locale_tz':'usr/share/zoneinfo/',
    }
    recs=[]
    for it in items:
        p=it['p']; t=it.get('t')
        if p.startswith(domains['oem_output']) or p.startswith(domains['oem_miniapp_resources']) or p.startswith(domains['system_locale_tz']) \
           or p in ('etc/localtime','etc/timezone','usr/share/.font_cache','usr/share/locale','oem/secondary/etc/miniapp/resources/local_packages.json'):
            recs.append(it)
    def grp(p):
        if p.startswith('oem/YoudaoDictPen/output/') and not p.endswith('/'):
            rest=p[len('oem/YoudaoDictPen/output/'):]
            return 'oem_output/'+(rest.split('/')[0] if '/' in rest else '(top)')
        if p.startswith('oem/secondary/etc/miniapp/resources/'): return 'oem_miniapp_resources'
        if p.startswith('usr/share/zoneinfo'): return 'zoneinfo'
        return 'system_other'
    groups={}
    files=[]
    for it in recs:
        if it.get('t')!='f':
            files.append({k:it.get(k) for k in ('p','t','s','to','m')})
            continue
        g=grp(it['p'])
        groups.setdefault(g,{'files':0,'bytes':0})
        groups[g]['files']+=1; groups[g]['bytes']+=it['s']
        files.append({'p':it['p'],'s':it['s'],'sha256':it.get('h'),'mode':it.get('m')})
    # font summary
    fonts=[it for it in items if it['p'].startswith('oem/secondary/etc/miniapp/resources/fonts/') and it.get('t')=='f']
    font_ext=collections.Counter(os.path.splitext(os.path.basename(it['p']))[1] for it in fonts)
    # verify key live hashes vs inventory
    sha_live={'oem/YoudaoDictPen/output/ResourceManager':'0d8643f1b1e729d2bac6a4e19433e2d4679f2d937677923fa708fca5a2a46d25',
              'oem/YoudaoDictPen/output/SoundPlayer':'cbc5fe9fad2cfbcecd6325062a0d70f7b10fc3b01e503bb85f554df790df1140',
              'oem/YoudaoDictPen/output/SoundRecord':'e3761cf97cb94db8f1df071394a5d7c257ad47a0860c5d830ccb62354197f7c6',
              'oem/YoudaoDictPen/output/libs/libyddal_common_resourcemanager.so':'7c4cc15cf2445ce2cbca6f9247b3a41b2a6450e4b2999fa3b06644b7fe2d21cd'}
    invmap={it['p']:it.get('h') for it in items}
    hash_check={p:{'inventory':invmap.get(p),'live':h,'match':invmap.get(p)==h} for p,h in sha_live.items()}
    static_index={
      'root':'rootfs_x (SNAP-2026-12-15)','inventory_totals':{'files':inv['files'],'links':inv['links'],'bytes':inv['bytes']},
      'domains':{k:v for k,v in groups.items()},
      'file_count':len([1 for f in files if 's' in f]),
      'files':files,
      'fonts_summary':{'count':len(fonts),'bytes':sum(it['s'] for it in fonts),'ext':dict(font_ext)},
      'hash_check':hash_check
    }
    json.dump(static_index,open(os.path.join(OUT,'static_resource_index.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    # ---- live uresource manifest summary ----
    rows=[]
    for line in open(os.path.join(OUT,'uresource_manifest.tsv'),encoding='utf-8'):
        line=line.rstrip('\n')
        if not line or line.startswith('#'): continue
        p,s,mt,mode,owner,h=line.split('\t')
        rows.append({'path':p,'size':int(s),'mtime':int(mt),'mode':mode,'owner':owner,'sha256':h})
    def cls(p):
        if '/localdict/' in p: return 'localdict'
        if '/localsound/phonic/' in p: return 'localsound/phonic'
        if '/localsound/' in p: return 'localsound/top'
        return 'other'
    def ext(p):
        return os.path.splitext(os.path.basename(p))[1] or '(none)'
    cats={}
    for r in rows:
        c=cls(r['path']); e=ext(r['path'])
        d=cats.setdefault(c,{'files':0,'bytes':0,'ext':collections.Counter()})
        d['files']+=1; d['bytes']+=r['size']; d['ext'][e]+=1
    for c in cats: cats[c]['ext']=dict(cats[c]['ext'])
    mt=collections.Counter(datetime.datetime.utcfromtimestamp(r['mtime']).strftime('%Y-%m-%d') for r in rows)
    def sha_sort(k): return sorted(rows,key=lambda r:-r['size'])[:k]
    summary={
      'scope':'live read-only probe /userdisk/uresource (outside SNAP-2026-12-15)','probe_utc':'2026-12-16T09:08:34Z..09:11:36Z',
      'files':len(rows),'bytes':sum(r['size'] for r in rows),'unique_sha256':len(set(r['sha256'] for r in rows)),
      'categories':cats,'modes':dict(collections.Counter(r['mode'] for r in rows)),'owners':dict(collections.Counter(r['owner'] for r in rows)),
      'mtime_dates':dict(sorted(mt.items())),
      'top_files':[{'path':r['path'],'size':r['size'],'sha256':r['sha256']} for r in sha_sort(10)],
      'mp3_counts':{'phonic':sum(1 for r in rows if '/phonic/' in r['path'] and r['path'].endswith('.mp3')),
                    'top_level':sum(1 for r in rows if cls(r['path'])=='localsound/top' and r['path'].endswith('.mp3'))},
      'manifest_file':'uresource_manifest.tsv'
    }
    json.dump(summary,open(os.path.join(OUT,'uresource_summary.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    # ---- voice dat headers from headers_live.txt ----
    txt=open(os.path.join(OUT,'headers_live.txt'),encoding='utf-8').read()
    section=txt.split('== headers: voice dat (first 160B) ==')[1].split('== headers: mp3 samples ==')[0]
    vd=[]
    for m in re.finditer(r'-- (\S+)\n([0-9a-f]+)',section):
        fn,hx=m.group(1),m.group(2)
        d=bytes.fromhex(hx)
        magic,=struct.unpack_from('<Q',d,0); did,=struct.unpack_from('<Q',d,8); nl=d[16]; nm=d[17:17+nl].decode('utf-8','replace'); q=17+nl
        flag,=struct.unpack_from('<Q',d,q); D,=struct.unpack_from('<Q',d,q+8); u,=struct.unpack_from('<I',d,q+16); cl,=struct.unpack_from('<I',d,q+20); cfg=d[q+24:q+24+cl].decode('ascii','replace')
        m2=re.match(r'index1Size=(\d+)&configInfo=\$configInfo\$_([0-9]+)',cfg)
        sz=next((r['size'] for r in rows if r['path'].endswith('/'+fn)),None)
        vd.append({'file':fn,'size':sz,'magic':magic,'dict_id':did,'name':nm,'flag':hex(flag),'D':D,'u32_51200':u,'cfg_len':cl,'index1Size':int(m2.group(1)) if m2 else None,'cfg_ms':int(m2.group(2)) if m2 else None})
    json.dump({'source':'live /userdisk/uresource/localsound/*.dat first 160B','count':len(vd),'files':vd},open(os.path.join(OUT,'voice_dat_headers.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    # ---- fonts.xml consistency & local_packages.json ----
    fx_path=os.path.join(OUT,'fonts.xml')
    fx=open(fx_path,encoding='utf-8').read()
    fams=re.findall(r'<family(?: name="([^"]*)")?>',fx)
    refs=re.findall(r'<font[^>]*>([^<]+)</font>',fx)
    font_files=[os.path.basename(it['p']) for it in fonts]
    missing=[r for r in sorted(set(refs)) if r not in font_files]
    unreferenced=[f for f in sorted(font_files) if f not in set(refs) and os.path.splitext(f)[1] in ('.ttf','.otf')]
    static_index['fonts_xml']={'sha256':__import__('hashlib').sha256(open(fx_path,'rb').read()).hexdigest(),'families':len(fams),'named_families':len([x for x in fams if x]),'font_refs':len(refs),'missing_files':missing,'unreferenced_font_files':unreferenced}
    lp=load(os.path.join(OUT,'local_packages.json'))
    pk=[p for p in lp['PackageList']]
    pres=set(os.path.basename(it['p']) for it in items if it['p'].startswith('oem/secondary/etc/miniapp/resources/presetpkgs/') and it.get('t')=='f')
    paths=[os.path.basename(p['Path']) for p in pk]
    static_index['local_packages']={'version':lp.get('version'),'packages':len(pk),'categories':dict(collections.Counter(p['Category'] for p in pk)),'system_app':sum(1 for p in pk if p.get('SystemApp')),'important':sum(1 for p in pk if p.get('Important')),'path_not_in_presetpkgs':[x for x in paths if x not in pres],'presetpkgs_not_listed':sorted(pres-set(paths))}
    json.dump(static_index,open(os.path.join(OUT,'static_resource_index.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    late=[{'path':r['path'],'mtime':datetime.datetime.utcfromtimestamp(r['mtime']).strftime('%Y-%m-%d %H:%M:%S'),'size':r['size']} for r in rows if r['mtime']>1767225600]
    summary['files_mtime_after_2026_01_01']=late
    json.dump(summary,open(os.path.join(OUT,'uresource_summary.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print('fonts_xml',static_index['fonts_xml'])
    print('local_packages',static_index['local_packages'])
    print('late',len(late))
    # detail breakdowns
    voice=[r for r in rows if cls(r['path'])=='localsound/top' and r['path'].endswith('.dat')]
    top_mp3=[r for r in rows if cls(r['path'])=='localsound/top' and r['path'].endswith('.mp3')]
    ui_mp3=[r for r in top_mp3 if not os.path.basename(r['path']).startswith('test')]
    test_mp3=[r for r in top_mp3 if os.path.basename(r['path']).startswith('test')]
    pcm=[r for r in rows if r['path'].endswith('.pcm')]
    tjson=[r for r in rows if r['path'].endswith('test.json')]
    summary['detail']={'voice_dat':{'files':len(voice),'bytes':sum(r['size'] for r in voice)},
      'top_ui_mp3':{'files':len(ui_mp3),'bytes':sum(r['size'] for r in ui_mp3),'names':[os.path.basename(r['path']) for r in ui_mp3]},
      'test_mp3':{'files':len(test_mp3),'bytes':sum(r['size'] for r in test_mp3),'names':[os.path.basename(r['path']) for r in test_mp3]},
      'pcm':{'files':len(pcm),'bytes':sum(r['size'] for r in pcm)},'test_json':{'files':len(tjson),'bytes':sum(r['size'] for r in tjson)}}
    hc=collections.Counter(r['sha256'] for r in rows)
    dups={h:[r['path'] for r in rows if r['sha256']==h] for h,n in hc.items() if n>1}
    summary['duplicate_hash_groups']=dups
    local=[r for r in rows if cls(r['path'])=='localdict']
    ld_dat=[r for r in local if r['path'].endswith('.dat')]
    summary['localdict']={'files':len(local),'bytes':sum(r['size'] for r in local),'dat':len(ld_dat),'dat_patch':sum(1 for r in ld_dat if 'patch' in os.path.basename(r['path'])),'verify':sum(1 for r in local if r['path'].endswith('.verify'))}
    json.dump(summary,open(os.path.join(OUT,'uresource_summary.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print('detail',json.dumps(summary['detail'])[:500])
    print('dups',json.dumps({k[:10]:[os.path.basename(x) for x in v] for k,v in dups.items()}))
    print('localdict',summary['localdict'])
    print('static files',static_index['file_count'],'groups',json.dumps({k:v['files'] for k,v in groups.items()}))
    print('fonts',len(fonts),sum(it['s'] for it in fonts),dict(font_ext))
    print('hash_check',json.dumps(hash_check))
    print('live',len(rows),sum(r['size'] for r in rows))
    print('voice dat',len(vd),'unique ids',len(set(v['dict_id'] for v in vd)))
    for v in vd: print(' ',v['file'],v['size'],v['dict_id'],v['name'],v['D'],v['index1Size'],v['cfg_ms'])

def voice_samples():
    p=os.path.join(OUT,'voice_soundeffect_hex.txt')
    if not os.path.exists(p): return
    lines=open(p,encoding='utf-8').read().splitlines()
    d=bytes.fromhex(''.join(lines[1:]))
    nl=d[16]; q=17+nl; cl=struct.unpack_from('<I',d,q+20)[0]; q=q+24+cl
    n1,=struct.unpack_from('<I',d,q); q+=4
    j=d.find(b'\x09',q); q=j+1
    i2off,cnt,i2len,doff,dlen=struct.unpack_from('<5I',d,q); q+=20
    def dec(b):
        x=bytearray(b)
        for i in range(len(x)): x[i]^=((i*7)%0x8897)&0xff
        return zlib.decompress(bytes(x))
    i2=dec(d[i2off:i2off+i2len]); da=dec(d[doff:doff+dlen])
    pos=0; recs=[]
    while pos<len(da):
        b=da[pos]; pos+=1
        if b<0x40: ln=b
        elif b<0x80: ln=((b&0x3f)<<8)|da[pos]; pos+=1
        else: ln=((b&0x3f)<<16)|(da[pos]<<8)|da[pos+1]; pos+=2
        recs.append(da[pos:pos+ln]); pos+=ln
    ok=(pos==len(da))
    out={'file':'dictpen-soundeffect-dict-voiceV2.dat','size':len(d),'n1':n1,'blocks':[{'i2off':i2off,'count':cnt,'i2len':i2len,'doff':doff,'dlen':dlen}],
         'i2_text':i2[:80].decode('utf-8','replace'),'data_decompressed_len':len(da),'records':len(recs),'records_consumed_exact':ok}
    r0=recs[0].decode('utf-8','replace'); r1=recs[1]
    out['record0']=r0
    out['record1_len']=len(r1)
    raw=base64.b64decode(r1)
    out['record1_base64_decoded_len']=len(raw)
    if raw[:4]==b'RIFF':
        riff_size,=struct.unpack_from('<I',raw,4); wave=raw[8:12].decode(); pos=12; chunks=[]; hdr={}
        while pos+8<=len(raw):
            cid=raw[pos:pos+4].decode('latin1'); csz,=struct.unpack_from('<I',raw,pos+4)
            chunks.append([cid,csz])
            if cid=='fmt ' and csz>=16:
                af,ch,sr,br,ba,bits=struct.unpack_from('<HHIIHH',raw,pos+8)
                hdr['audio_format']=af; hdr['channels']=ch; hdr['sample_rate']=sr; hdr['byte_rate']=br; hdr['block_align']=ba; hdr['bits_per_sample']=bits
            pos+=8+csz+(csz&1)
        out['wav_header']={'riff_size':riff_size,'wave':wave,'chunks':chunks[:8],**hdr}
    json.dump(out,open(os.path.join(OUT,'voice_dat_samples.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print('samples',json.dumps(out,ensure_ascii=False)[:600])
if __name__=='__main__':
    main()
    voice_samples()