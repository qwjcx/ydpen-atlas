import os, json, hashlib
base = os.path.dirname(os.path.abspath(__file__))
def sha(p):
    h = hashlib.sha256()
    with open(p,'rb') as f:
        for c in iter(lambda: f.read(1<<20), b''): h.update(c)
    return h.hexdigest()
desc = {
 'README.md': '证据包说明：工具链、文件清单、复算命令、口径与脱敏',
 'scan_libs.py': '目录盘点脚本：lstat/哈希/SONAME/NEEDED/dynsym 摘要',
 'libs_identify.json': 'output/libs 49 项目录项的识别摘要 JSON',
 'analyze_engines.py': '8 引擎 ELF/dynsym/分组/关键 API/字符串提取脚本',
 'engines_elf_meta.json': '8 引擎 ELF 元数据、dynsym 计数、分组、关键 API（脱敏）',
 'extract_public_api.py': '从 dynsym TSV 生成人工口径 public_api.tsv',
 'public_api.tsv': '8 引擎公开入口表（185 行：地址/大小/修饰名/去修饰名）',
 'sanitize_strings.py': '字符串摘录脱敏脚本（删除构建机路径等行）',
 'sanitize_meta.py': '元数据 sample_key_strings 脱敏脚本',
 'probe_strings.py': '候选库识别用字符串抽样脚本（只读）',
 'build_summary.py': '生成 engine_summary.json 的本地汇总脚本',
 'engine_summary.json': '卡内数字的可复算汇总（目录/8 库/符号总计）',
 'revdeps_scan.py': '全树 ELF DT_NEEDED 扫描与反依赖脚本',
 'rootfs_elf_needed.tsv': '全树 1,068 个 ELF 的 soname 与 DT_NEEDED 全表',
 'revdeps_summary.json': '8 引擎 NEEDED 消费者与字符串提及汇总',
 'same_basename_copies.tsv': '全树同名引擎库副本表（仅表头=无副本）',
 'symbol_users_scan.py': '全树 ELF UND 符号 ∩ 引擎导出符号扫描脚本',
 'symbol_users_summary.json': '8 引擎符号级消费者汇总（含非 NEEDED）',
 'live_libs.sh': '设备只读 /proc/*/maps 映射脚本（8 引擎）',
 'live_libs_maps.txt': '设备只读采样输出：3 进程映射 8 引擎（主机名隐藏）',
 'live_related.sh': '设备只读旁证映射脚本（Stitch/rknnrt/opencc）',
 'live_related_maps.txt': '设备只读旁证输出（miniapp 映射 libYoudaoStitch 等）',
}
entries = []
for fn in sorted(os.listdir(base)):
    if fn == 'manifest.json': continue
    p = os.path.join(base, fn)
    if not os.path.isfile(p): continue
    h = sha(p); size = os.path.getsize(p)
    if fn in desc: d = desc[fn]
    elif fn.startswith('dynsym_'): d = '引擎 .dynsym 有名符号全表（%s）' % fn[7:-4]
    elif fn.startswith('exports_grouped_'): d = '引擎已定义符号分组表（%s）' % fn[16:-4]
    elif fn.startswith('strings_model_'): d = '模型/数据关键词字符串摘录（%s，已脱敏）' % fn[14:-4]
    elif fn.startswith('strings_ver_'): d = '版本/错误/标识关键词字符串摘录（%s，已脱敏）' % fn[12:-4]
    elif fn.startswith('revdeps_imports_'): d = 'NEEDED 消费者实际导入符号交集（%s）' % fn[16:-4]
    elif fn.startswith('revdeps_'): d = 'DT_NEEDED 反向依赖表（%s）' % fn[8:-4]
    elif fn.startswith('symbol_users_'): d = '全树 ELF UND∩导出的符号级消费者表（%s）' % fn[13:-4]
    else: d = '证据文件'
    entries.append({'id': 'E-' + h[:12], 'sha256': h, 'path': fn, 'bytes': size, 'description': d, 'tier': 'Tier 1', 'replay': not fn.startswith('live_')})
mf = {
 'bucket': 'L3-04',
 'title': '引擎库(8) · libyocr/libytts/libyasr2/libmini-nmt/libqwen2translate/libmini-llm/libvhumanoffline/libfuzzy_search',
 'snapshot': 'SNAP-2026-12-15',
 'source_dir': 'oem/YoudaoDictPen/output/libs (rootfs_x extracted tree)',
 'toolchain': {'server_python': '3.12.3', 'pyelftools': '0.33', 'demangler': 'c++filt (binutils)', 'local_python': '3.14'},
 'redaction': '二进制不入库；字符串摘录删除构建机绝对路径/用户名/地址；设备映射隐藏主机名',
 'entry_count': len(entries),
 'entries': entries,
}
json.dump(mf, open(os.path.join(base,'manifest.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries', len(entries))
for e in entries: print(e['id'], e['path'], e['bytes'])
