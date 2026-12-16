import os, hashlib, json
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
desc={
'01_inventory.tsv':'101 个文件的相对路径/字节/sha256（相对 output/tts/）',
'01_inventory_summary.txt':'类别计数与字节、音色分组小计、重复 sha256 组',
'02_rknn_specs.json':'30 个 .rknn 的张量规格（名称/形状/dtype/layout/is_output）、quant 字段、编译器版本、sha256',
'03_conf_json.txt':'conf.json（8,647 B）全文与 sha256',
'04_formats_and_headers.txt':'头部 hexdump、mecab/matrix/char.bin 字段、文本行数、样例、格式解释',
'05_npz_structure.json':'6 个 npz 共 230 个 npy 成员的名称/形状/descr/fortran/字节',
'06_cipher_tables.txt':'tts.bin 与 patch.txt.bin 的 XOR 0x41 解码（含 tts.bin 实测 sha256）',
'07_ytts_strings.txt':'libytts.so 配置键/模型名/rknn API/端点字符串（构建路径已去除）',
'08_live_probe.txt':'笔上只读探针输出：tts.bin、/proc/343 maps/fd、conf.json sha、目录计数、pkg 列表',
'09_scan_raw.json':'全量扫描原始 JSON（101 文件哈希、rknn attrs、npz、头部、文本首部）',
'README.md':'证据包说明、复现命令、口径与限制',
}
sdesc={
'rem_scan.py':'服务器只读扫描：101 文件 sha256、rknn attrs 解析、npz/npy 头、文本首部',
'rem_headers.sh':'服务器只读：关键文件头 hexdump、矩阵维度、文本行数、字符表',
'rem_ytts_strings.sh':'libytts.so 路径/配置/模型名字符串过滤',
'rem_ytts_strings2.sh':'libytts.so 后端/rknn/dat 字符串过滤',
'rem_ytts_strings3.sh':'libytts.so 配置键与端点字符串过滤',
'rem_patch_decode.py':'patch.txt.bin XOR 0x41 解码',
'live_probe1.sh':'笔上只读：tts.bin 候选、目录、pkg、进程、libytts 映射',
'live_probe2.sh':'笔上只读：tts.bin 十六进制、/proc/343 fd/maps、conf.json sha',
'ttsbin_decode.py':'tts.bin XOR 0x41 解码（本地）',
'build_evidence.py':'由扫描中间产物生成 01-09 证据文件（本地）',
'make_manifest.py':'生成本 manifest',
'rem_probe_rknn.py':'单个 voc rknn attrs 布局探针（服务器只读）',
}
items=[]
def add(rel, description):
    p=os.path.join(base, rel)
    b=open(p,'rb').read()
    h=hashlib.sha256(b).hexdigest()
    items.append({'id':'E-'+h[:12],'sha256':h,'size_bytes':len(b),'path':'evidence/L6-04/'+rel.replace(os.sep,'/'),'description':description,'replay':'recorded'})
for n in sorted(os.listdir(base)):
    p=os.path.join(base,n)
    if os.path.isfile(p) and n not in ('manifest.json',) and n not in desc: print('UNLISTED', n)
for n in sorted(desc): add(n, desc[n])
for n in sorted(os.listdir(os.path.join(base,'scripts'))):
    if n=='make_manifest.py': continue
    add('scripts/'+n, sdesc.get(n, 'collection script ('+n+')'))
# make_manifest itself (hash of file as written before manifest) 
add('scripts/make_manifest.py', sdesc['make_manifest.py'])
m={'bucket':'L6-04','title':'TTS 模型与数据（libytts / Fontsyd）','snapshot':'SNAP-2026-12-15','generated_at':'2026-12-16','tier':'Tier 1 公开脱敏摘录','note':'只读静态采集（服务器 rootfs_x 解包树 + 笔上只读核对）；不含模型权重、原始固件、密钥、完整 SN、内网 IP 或构建绝对路径。','capture_method':'read-only ssh（python3/hashlib/od/strings/zipfile/ast 解析）+ inventory.json 基线','items':items}
open(os.path.join(base,'manifest.json'),'w',encoding='utf-8',newline='\n').write(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
print('items', len(items))