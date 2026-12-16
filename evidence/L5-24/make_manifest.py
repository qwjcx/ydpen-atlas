import os,hashlib,json,sys
d=sys.argv[1]
desc={
 'atom_tables.json':('replay','39 个 js.bin 的 QuickJS atom 表（已脱敏；6965 atom，含 109 宽字符 atom）'),
 'depgraph.json':('replay','JS 模块依赖图：39 节点 / 147 条 ./X.js 边'),
 'elf_report.json':('replay','两个 .so 的 ELF64 全量解析：ELF 头/section/DT_NEEDED/dynsym 全表/JS 类方法/导入'),
 'app_audit.txt':('replay','manifest/cert/文件清单与 size+md5 对账输出'),
 'so_cert_check.txt':('replay','cert 中 2 条 .so 与盘上 libs/*.so 的 size/md5 对比'),
 'so_strings_scan.txt':('replay','strings_scan.py 对两个 .so 的域名/URL/疑似凭据（已掩码）输出'),
 'so_strings_filtered.txt':('replay','两个 .so 中与 photograph/tts/jsapi/url 相关字符串（已去构建路径）'),
 'vue_scope_imgs.json':('replay','每模块 .vue 源文件、data-v scopeId、images 引用'),
 'img_audit.json':('replay','125 张 png 引用与盘上文件对账'),
 'ui_strings.json':('replay','16 个模块的宽字符 atom（中文 UI 词条，109 条）'),
 'kw_matrix.txt':('replay','atom 精确匹配的关键词→模块矩阵（生命周期/native/导航/主题）'),
 'stats.json':('replay','汇总计数与 sha256/md5'),
 'device_probe.txt':('recorded','设备只读 SSH 探针：包计数、md5、进程/映射、日志与数据目录'),
 'README.md':('replay','证据说明、方法、复现命令、关键结论、限制'),
 'app_audit.py':('replay','manifest/cert 对账脚本'),
 'atom_table.py':('replay','QuickJS atom 表解析脚本'),
 'scrub_atoms.py':('replay','atom 表凭据脱敏脚本'),
 'depgraph.py':('replay','依赖图脚本'),
 'atoms_kw.py':('replay','atom 关键词矩阵脚本'),
 'elf_dump.py':('replay','ELF64 解析脚本（纯标准库）'),
 'vue_scope_imgs.py':('replay','.vue/scopeId/images 抽取脚本'),
 'img_audit.py':('replay','图片引用对账脚本'),
 'so_cert_check.py':('replay','cert .so 对账脚本'),
 'so_strings_filter.py':('replay','.so 关键词字符串抽取脚本'),
 'kw_matrix.py':('replay','早期 ascii-run 版关键词矩阵脚本（已被 atoms_kw.py 取代，保留以对照）'),
 'stats.py':('replay','汇总统计脚本'),
 'finalize_data.py':('replay','elf_report 路径规范化 + ui_strings 生成脚本'),
 'sanitize_txt.py':('replay','文本编码归一与禁用路径剔除脚本'),
}
order=['atom_tables.json','depgraph.json','elf_report.json','app_audit.txt','so_cert_check.txt','so_strings_scan.txt','so_strings_filtered.txt','vue_scope_imgs.json','img_audit.json','ui_strings.json','kw_matrix.txt','stats.json','device_probe.txt','README.md']
files=sorted(f for f in os.listdir(d) if f!='manifest.json')
files=[f for f in order if f in files]+[f for f in files if f not in order]
entries=[]
for i,f in enumerate(files,1):
    b=open(os.path.join(d,f),'rb').read()
    h=hashlib.sha256(b).hexdigest()
    mode,ds=desc.get(f,('replay','复现脚本/派生输出'))
    entries.append({'alias':'L5-24#%d'%i,'eid':'E-'+h[:12],'file':f,'bytes':len(b),'sha256':h,'tier':'Tier 1','mode':mode,'desc':ds})
m={'bucket':'L5-24','title':'拍照朗读','rubric':'A','snapshot':'SNAP-2026-12-15','generated':'2026-12-15',
 'source':{'unpacked_dir':'evidence/pilot/8001735023580768/','appid':'8001735023580768','tar':'evidence/pilot/atlas_sample/A_L5-24_app_8001735023580768.tar'},
 'redaction':['凭据值仅留前 2 位 + ****','已剔除 /data1 构建路径与本机绝对路径','无完整设备 SN'],
 'entries':entries}
json.dump(m, open(os.path.join(d,'manifest.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries',len(entries))
for e in entries: print(e['alias'],e['eid'],e['file'],e['bytes'])