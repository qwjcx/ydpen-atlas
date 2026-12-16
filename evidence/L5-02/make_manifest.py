import os,hashlib,json
d=os.path.dirname(os.path.abspath(__file__))
desc={
 'atom_tables.json':('replay','18 个 js.bin（17 根 + services/mediaPlayerService）的 QuickJS atom 表：6779 atom / 137 宽字符 atom'),
 'depgraph.json':('replay','JS 模块依赖图：18 节点 / 23 条 ./X.js 与 ../X.js 相对 require 边，roots 7'),
 'elf_report.json':('replay','两个 .so 的 ELF64 全量解析：头/section/DT_NEEDED(67,66)/dynsym 全表/JS 类方法(113+3)/导入；构建路径已剔除'),
 'app_audit.txt':('replay','amr 成员/扩展名/ZIP 元数据/cert 387 条 size+md5 对账输出'),
 'stats.json':('replay','汇总计数与 sha256：amr、manifest、.so、模块/atom/边数'),
 'kw_matrix.txt':('replay','关键词→模块矩阵（生命周期/native/导航/主题/appid）'),
 'ui_strings.json':('replay','5 个模块的宽字符 atom（中文 UI 词条，137 条）'),
 'vue_scope_imgs.json':('replay','每模块 .vue 源文件（78 唯一）、data-v scopeId（77）、images 引用（108）'),
 'img_audit.json':('replay','资源对账：盘上媒体 367，字面引用 108（按 basename 命中），主题目录前缀动态引用未计入'),
 'so_strings_scan.txt':('replay','两个 .so 的 URL/路径扫描（已脱敏构建路径）：2 个域名、9 个 /cloud 或 /database 路径'),
 'so_strings_filtered.txt':('replay','两个 .so 中 mediaplayer/subtitle/AI/精讲/字幕/resume 等关键词字符串摘录'),
 'device_probe.txt':('recorded','笔只读 SSH 探针：安装路径、388 文件、映射、日志摘录（已掩码）'),
 'installed_vs_snapshot.txt':('recorded','快照包 2.8.10 vs 已安装 2.8.11：cert 5 项差异、atom 差 1 条、ELF 摘要相同'),
 'README.md':('replay','证据说明、方法、复现命令、限制与脱敏'),
 'atom_table.py':('replay','QuickJS atom 表解析脚本（纯标准库）'),
 'depgraph.py':('replay','相对 require 依赖图脚本'),
 'elf_dump.py':('replay','ELF64 解析脚本（纯标准库）'),
 'app_audit.py':('replay','manifest/cert 对账脚本'),
 'kw_matrix.py':('replay','关键词→模块矩阵脚本'),
 'resource_audit.py':('replay','.vue/scopeId/images 抽取与资源对账脚本'),
 'build_evidence.py':('replay','ui_strings/so_strings/stats 生成脚本'),
 'make_manifest.py':('replay','本 manifest 生成脚本（sha256 → E id）'),
}
order=['atom_tables.json','depgraph.json','elf_report.json','app_audit.txt','stats.json','kw_matrix.txt','ui_strings.json','vue_scope_imgs.json','img_audit.json','so_strings_scan.txt','so_strings_filtered.txt','device_probe.txt','installed_vs_snapshot.txt','README.md','atom_table.py','depgraph.py','elf_dump.py','app_audit.py','kw_matrix.py','resource_audit.py','build_evidence.py','make_manifest.py']
files=sorted(f for f in os.listdir(d) if os.path.isfile(os.path.join(d,f)) and f!='manifest.json')
files=[f for f in order if f in files]+[f for f in files if f not in order]
print('unlisted files:', [f for f in files if f not in desc])
entries=[]
for i,f in enumerate(files,1):
    b=open(os.path.join(d,f),'rb').read()
    h=hashlib.sha256(b).hexdigest()
    mode,ds=desc.get(f,('replay','复现脚本/派生输出'))
    entries.append({'alias':'L5-02#%d'%i,'eid':'E-'+h[:12],'file':f,'bytes':len(b),'sha256':h,'tier':'Tier 1','mode':mode,'desc':ds})
m={'bucket':'L5-02','title':'播放器','rubric':'A','snapshot':'SNAP-2026-12-15','appid':'8001650599023931','version':'2.8.10',
   'source':{'rootfs_rel':'oem/secondary/etc/miniapp/resources/presetpkgs/8001650599023931.amr','amr_sha256':'60714955d70a648b404863243a19e69936a187bf321c59c27c6d08d6ee60c697','amr_bytes':9480123},
   'redaction':['.so 中形态疑似密钥的 16 字符常量不抄录','已剔除构建机绝对路径与本机绝对路径','无完整 SN、无完整密钥、无内网 IP 地址','日志主机名已掩码'],
   'entries':entries}
json.dump(m, open(os.path.join(d,'manifest.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries',len(entries))
for e in entries: print(e['alias'],e['eid'],e['file'],e['bytes'])
