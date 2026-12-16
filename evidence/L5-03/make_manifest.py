#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_manifest.py — 生成 evidence/L5-03/manifest.json（E-<sha256[:12]>）。
用法: python make_manifest.py <evidence_dir>
"""
import os, hashlib, json, sys
d = sys.argv[1]
desc = {
 'atom_tables.json': ('replay', '90 个 js.bin 的 QuickJS atom 表（已脱敏；14007 atom，含 281 宽字符 atom）'),
 'depgraph.json': ('replay', 'JS 模块依赖图：90 节点 / 383 条 require 边 / 33 条共享 UI 外部串'),
 'elf_report.json': ('replay', '4 个 .so 的 ELF64 解析（amr 包内 2 + 笔上已安装 2）：dynsym/JS API/NEEDED（RPATH 已脱敏）'),
 'app_audit.txt': ('replay', 'manifest/cert/文件清单与 size+md5 对账输出'),
 'cert_so_check.txt': ('replay', 'manifest cert 中 .so 条目与包内文件对账'),
 'so_strings_evidence.txt': ('replay', '.so 端点/DB schema/路径/标志位/凭据形态（已脱敏）'),
 'ui_strings.json': ('replay', '44 个模块的宽字符 atom（中文 UI 词条，281 条）'),
 'img_audit.json': ('replay', 'png 引用与盘上文件对账（images 138 全引用；assets 50 中 6 字面引用）'),
 'constants.json': ('replay', 'Constant 表 87 对 (appid, name) 解析结果'),
 'stats.json': ('replay', '汇总计数与 sha256/md5'),
 'kw_matrix.txt': ('replay', 'atom 关键词→模块矩阵'),
 'hooks_matrix.txt': ('replay', '生命周期/框架钩子→模块矩阵'),
 'native_methods_matrix.txt': ('replay', '原生 API 方法名→JS 模块矩阵（桥调用点）'),
 'events_matrix.txt': ('replay', 'rlogs/埋点事件 atom→模块'),
 'vue_stats.txt': ('replay', '.vue 源文件、data-v scopeId、钩子计数'),
 'device_libs_compare.txt': ('replay', 'amr 包内 .so 与设备已安装 .so 的节级/符号级对比'),
 'compare_installed_libs.py': ('replay', 'amr .so 与安装树 .so 的对比脚本'),
 'device_probe.txt': ('recorded', '笔上只读探针：安装树计数/md5/libs 大小/数据目录/DB 表名/进程'),
 'snapshot_probe.txt': ('recorded', '服务器快照侧只读探测：presetpkgs 计数与 amr sha256'),
 'README.md': ('replay', '证据说明、方法、复现命令、限制、脱敏与副作用'),
}
order = ['atom_tables.json','depgraph.json','elf_report.json','app_audit.txt','cert_so_check.txt','so_strings_evidence.txt',
         'ui_strings.json','img_audit.json','constants.json','stats.json','kw_matrix.txt','hooks_matrix.txt',
         'native_methods_matrix.txt','events_matrix.txt','vue_stats.txt','device_libs_compare.txt','device_probe.txt',
         'snapshot_probe.txt','README.md']
files = sorted(f for f in os.listdir(d) if f != 'manifest.json')
files = [f for f in order if f in files] + [f for f in files if f not in order]
entries = []
for i, f in enumerate(files, 1):
    b = open(os.path.join(d, f), 'rb').read()
    h = hashlib.sha256(b).hexdigest()
    mode, ds = desc.get(f, ('replay', '复现/生成脚本'))
    entries.append({'alias': 'L5-03#%d' % i, 'eid': 'E-' + h[:12], 'file': f, 'bytes': len(b), 'sha256': h,
                    'tier': 'Tier 1', 'mode': mode, 'desc': ds})
m = {'bucket': 'L5-03', 'title': '背单词', 'rubric': 'A', 'snapshot': 'SNAP-2026-12-15', 'generated': '2026-12-15',
     'source': {'unpacked_dir': 'evidence/L5-03/（派生证据；原始 .amr 属 Tier 0，不在公开库）',
                'appid': '8001654057944134',
                'amr': 'oem/secondary/etc/miniapp/resources/presetpkgs/8001654057944134.amr',
                'amr_sha256': '56d4b235f7ae173c87f71eda5ed014a22b3180a3a9df6838910771e0416c0366'},
     'redaction': ['凭据类长字母数字串仅登记长度/字符集', 'URL 中固定 sn 占位字面量替换为 <sn-literal>',
                   '已剔除构建机绝对路径与本机绝对路径', '无完整设备 SN/用户标识'],
     'entries': entries}
json.dump(m, open(os.path.join(d, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for e in entries: print(e['alias'], e['eid'], e['file'])
print('entries', len(entries))
