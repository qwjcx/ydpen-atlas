#!/usr/bin/env python3
# X-03 make_manifest.py: build evidence/X-03/manifest.json (EID = sha256[:12])
import os,json,hashlib,datetime
HERE=os.path.dirname(os.path.abspath(__file__))
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
FILES=[
 ('out/uresource_manifest.tsv','recorded','/userdisk/uresource 288 文件全量清单（路径/字节/mtime/权限/属主/sha256）','live'),
 ('out/uresource_summary.json','recorded','uresource 分类/字节/扩展名/时间分布/去重哈希/明细拆分','derived'),
 ('out/static_resource_index.json','recorded','rootfs_x 资源域 316 项（305 文件+11 软链）清单与哈希、fonts/local_packages 对账、live 哈希核对','derived'),
 ('out/voice_dat_headers.json','recorded','19 个语音 .dat 头 160 B 解析（magic/id/名称/flag/D/cfg）','derived'),
 ('out/voice_dat_samples.json','recorded','语音 dat 解码样例（patch 空记录；soundeffect base64 RIFF/WAVE 头与长度前缀）','derived'),
 ('out/headers_live.txt','recorded','设备只读探针输出：头/df/MP3/PCM/统计/进程/zoneinfo','live'),
 ('out/server_detail.txt','recorded','rootfs_x 只读：ResourceManager 串、加载者串、run* 包装器、目录计数、locale/tz（已剔除构建路径）','live'),
 ('out/server_fonts.txt','recorded','fonts.xml 全文、LICENSE/OFL 头、local_packages 统计','live'),
 ('out/fonts.xml','recorded','字体索引原字节（6,459 B）','static'),
 ('out/local_packages.json','recorded','预设包索引原字节（8,594 B，33 条）','static'),
 ('out/voice_small_hex.txt','recorded','collins/multiPhone 两个小 voice patch 全量十六进制（260/254 B）','live'),
 ('probe_00_survey.sh','replay','设备只读：mounts/uresource 顶层/计数/扩展名','live'),
 ('probe_01_layout.sh','replay','设备只读：uresource 子目录统计、localsound 列表、/oem 布局、时区','live'),
 ('probe_02_manifest.sh','replay','设备只读：/userdisk/uresource 全量 sha256 清单','live'),
 ('probe_03_headers.sh','replay','设备只读：voice dat 头/MP3/PCM/localdict 头/test.json 统计/进程/zoneinfo','live'),
 ('probe_04_logs.sh','replay','设备只读：ResourceManager/SoundPlayer/SoundRecord 日志（SN/MAC 掩码）','live'),
 ('probe_05_small_voice.sh','replay','设备只读：两个小 voice patch 全量十六进制','live'),
 ('probe_06_soundeffect_hex.sh','replay','设备只读：soundeffect 语音 dat 全量十六进制（输出不落盘）','live'),
 ('probe_07_paths.sh','replay','设备只读：/uresource 存在性、mount、miniapp 进程','live'),
 ('probe_08_uresource_root.sh','replay','设备只读：/uresource 空目录与 JSAPI 库存在性','live'),
 ('probe_server_00_refs.sh','replay','服务器只读：资源串/ResourceManager 串/字体计数/local_packages 头','server'),
 ('probe_server_01_detail.sh','replay','服务器只读：ResourceManager/加载者串/run* 包装器/init/目录计数/locale-tz','server'),
 ('probe_server_02_elf.sh','replay','服务器只读：readelf NEEDED/动态符号计数、字体列表','server'),
 ('probe_server_03_fonts.sh','replay','服务器只读：fonts.xml、license、local_packages 统计、font_cache','server'),
 ('probe_server_04_loaders.sh','replay','服务器只读：libfalcon 对 local_packages/fonts 的加载串','server'),
 ('probe_server_05_libfalcon.sh','replay','服务器只读：libfalcon 字体/启动串提取','server'),
 ('probe_server_06_jsapi.sh','replay','服务器只读：JSAPI 导出库 Resource/Sound 相关串','server'),
 ('build_evidence.py','replay','inventory + 探针输出 → #2–#5（__file__ 相对路径）','derived'),
 ('make_manifest.py','replay','生成本 manifest（E 编号 = sha256[:12]）','derived'),
 ('README.md','replay','证据包说明：口径、复现、脱敏、限制','doc'),
 ('out/live_extra.txt','recorded','设备只读补充：/userdisk/.cache 缺失、/uresource 空目录非挂载点、/userdisk/resource 缺失、localtime/timezone/zoneinfo','live'),
 ('probe_09_extra.sh','replay','设备只读补充探针：cache/uresource 挂载/localtime-zoneinfo','live'),
 ('out/logs_live.txt','recorded','设备只读日志摘录（已整行剔除 SN/MAC 行）：ResourceManager 启动/状态/退出、SoundPlayer/SoundRecord 头','live'),
 ('out/server_loaders.txt','recorded','libfalcon 字体与 local_packages 加载串','server'),
 ('out/server_jsapi.txt','recorded','JSAPI Resource/Sound 代理与 NEEDED 串','server'),
]
entries=[]
for i,(rel,mode,desc,kind) in enumerate(FILES,1):
    p=os.path.join(HERE,rel)
    h=sha(p); sz=os.path.getsize(p)
    entries.append({'alias':f'X-03#{i}','eid':'E-'+h[:12],'file':rel,'bytes':sz,'sha256':h,'tier':'Tier 1','mode':mode,'desc':desc})
m={'bucket':'X-03','title':'资源与本地化','rubric':'D','snapshot':'SNAP-2026-12-15','generated':datetime.date.today().isoformat(),
   'source':{'scope':'资源面与本地化：/userdisk/uresource（localdict+localsound）、/oem 资源域（模型/字体/小程序预设包/音频服务二进制）、系统时区与 locale、ResourceManager 更新链',
             'static':'inventory.json（rootfs_x，SNAP-2026-12-15）+ 服务器 rootfs_x 只读 strings/readelf/grep',
             'probe':'设备只读 SSH 2026-12-16T09:08:34Z..09:11:36Z（/userdisk 与 /oem live）+ 服务器只读探针',
             'snapshot_note':'/userdisk 与 /userdata 不在 system_a 快照内；资源清单为 live 记录，格式/静态树为快照基线','raw_vault':'none（本桶公开只读探针，无私有原始件）'}, 
   'redaction':['不收录 ResourceManager.log 原文（含设备 SN/MAC）；日志仅在设备端过滤读取，卡片只写状态机与结论行',
                'test.json 只给字节/条数/键统计，不发布原文、译文与词级时间戳；test*.mp3 不播放、不转写',
                '不写本机绝对路径/构建路径/内网 IP/完整 SN/密钥；构建路径行在 server_detail.txt 中已剔除',
                '脚本以 __file__/__dirname 定位，设备/服务器探针均只读'],
   'entries':entries}
json.dump(m,open(os.path.join(HERE,'manifest.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('entries',len(entries)); print('\n'.join(e['alias']+' '+e['eid']+' '+e['file'] for e in entries))