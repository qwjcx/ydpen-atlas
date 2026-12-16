#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_manifest.py - generate evidence/L5-16/manifest.json (E-<sha256[:12]> + L5-16#n aliases).
Use: python make_manifest.py <evidence_dir>"""
import os, hashlib, json, sys
d = sys.argv[1]
desc = {
 'atom_tables.json': ('replay', '12 个 js.bin 的 QuickJS atom 表（3499 atom，45 宽字符）'),
 'depgraph.json': ('replay', 'JS 模块依赖图：12 节点 / 22 条 require 边 / 18 条未解析（17 个共享 commons .vue + 1 个 ./ 残片）'),
 'elf_report.json': ('replay', '4 个 .so 的 ELF64 解析（amr 2 + 设备已安装 2）：section/dynsym/NEEDED/JS 类方法（构建路径不入档）'),
 'app_audit.txt': ('replay', 'manifest/cert(43 条)/成员清单与 size+md5 对账输出'),
 'so_strings_evidence.txt': ('replay', '.rodata 字符串摘录：端点/路径/模板/凭据形态（已脱敏；凭据只留长度+指纹）'),
 'img_audit.json': ('replay', 'images/ 29 个图片文件与 JS 字面引用对账'),
 'constants.json': ('replay', 'Constant 模块 87 对 (appid, name)'),
 'stats.json': ('replay', '汇总计数与 sha256/md5'),
 'hooks_matrix.txt': ('replay', '生命周期/框架钩子 atom → 模块矩阵'),
 'vue_stats.txt': ('replay', '.vue 源串、data-v scopeId、render/staticRenderFns 模块'),
 'native_methods_matrix.txt': ('replay', '原生 API 方法名 atom → JS 模块矩阵（桥调用点）'),
 'events_matrix.txt': ('replay', 'rlogs/埋点与回调 atom → 模块'),
 'device_libs_compare.txt': ('replay', 'amr .so 与笔上已安装 .so 的节级/符号级对比'),
 'device_probe.txt': ('recorded', '笔上只读探针：安装树(b)/md5/libs 大小/jsapi_dump/data 目录/进程'),
 'snapshot_probe.txt': ('recorded', '服务器解包树只读观测：presetpkgs 计数、amr sha256、local_packages.json 条目'),
 'README.md': ('replay', '证据说明、复现命令、脱敏与限制'),
}
order = ['atom_tables.json','depgraph.json','elf_report.json','app_audit.txt','so_strings_evidence.txt','img_audit.json','constants.json','stats.json','hooks_matrix.txt','vue_stats.txt','native_methods_matrix.txt','events_matrix.txt','device_libs_compare.txt','device_probe.txt','snapshot_probe.txt','README.md']
files = sorted(f for f in os.listdir(d) if f != 'manifest.json')
files = [f for f in order if f in files] + [f for f in files if f not in order]
entries = []
for i, f in enumerate(files, 1):
    b = open(os.path.join(d, f), 'rb').read()
    h = hashlib.sha256(b).hexdigest()
    mode, ds = desc.get(f, ('replay', '复现/生成脚本'))
    entries.append({'alias': 'L5-16#%d' % i, 'eid': 'E-' + h[:12], 'file': f, 'bytes': len(b), 'sha256': h,
                    'tier': 'Tier 1', 'mode': mode, 'desc': ds})
m = {'bucket': 'L5-16', 'title': '查词问答', 'rubric': 'A', 'snapshot': 'SNAP-2026-12-15', 'generated': '2026-12-15',
     'source': {'unpacked_dir': 'evidence/L5-16/（派生证据；原始 .amr 属 Tier 0，不在公开库）',
                'appid': '8001684209830578',
                'amr': 'oem/secondary/etc/miniapp/resources/presetpkgs/8001684209830578.amr',
                'amr_sha256': 'c1b78bd77f9c0a41fce441520f24bbbfadcea095846438e4510bc8ae25d329f9'},
     'redaction': ['构建机路径/源文件绝对路径替换为 <build-path-redacted>',
                   '.so 凭据形态串只登记长度/字符类/加盐指纹',
                   '无完整设备 SN、无用户内容、无私钥/证书、无内网 IP',
                   'RPATH/RUNPATH 只记条数'],
     'entries': entries}
json.dump(m, open(os.path.join(d, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for e in entries: print(e['alias'], e['eid'], e['file'])
print('entries', len(entries))