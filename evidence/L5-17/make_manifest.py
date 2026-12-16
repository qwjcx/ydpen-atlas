#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_manifest.py — 生成 evidence/L5-17/manifest.json（E-<sha256[:12]> 内容寻址）。
用法: python make_manifest.py <evidence_dir>
"""
import os, hashlib, json, sys

d = sys.argv[1]
desc = {
 'stats.json': ('replay', '汇总计数与哈希：59 文件/11 js.bin/2436 atom/27 宽字符/11 节点 19 边/2 so ELF 计数'),
 'app_audit.txt': ('replay', 'manifest 8 键、props、cert 57 条对账（55/55 一致，2 条 .so 安装期改名）、全部文件 sha256、44 张 png 清单'),
 'app_audit.py': ('replay', 'manifest/cert/文件清单对账脚本'),
 'atom_tables.json': ('replay', '11 个 js.bin 的 QuickJS atom 表（2436 atom，宽字符 27，已脱敏检查）'),
 'atom_tables.py': ('replay', 'QuickJS atom 表解析脚本（不反编译对象区）'),
 'depgraph.json': ('replay', 'JS 模块依赖图：11 节点 / 19 条 require 边 / 6 根 / 13 条未解析串'),
 'depgraph.py': ('replay', '依赖图重建脚本'),
 'elf_report.json': ('replay', '2 个已安装 .so 的 ELF64 解析：节/section/DT_NEEDED/SONAME/RUNPATH/dynsym 计数/JSEntranceExamSprintProxy 22 成员分类/YDALAPI 成员/QuickJS 导入'),
 'elf_dump.py': ('replay', '纯标准库 ELF64 解析脚本'),
 'so_strings_evidence.txt': ('replay', '.rodata 脱敏摘录：3 端点+2 主机+1 CDN、5 USE_* 开关、5 表 SQL、路径、错误串；凭据形态串只记长度/字符集'),
 'strings_extract.py': ('replay', '.so .rodata 字符串抽取与脱敏脚本'),
 'jsapi_usage.txt': ('replay', 'JS 侧 JSAPI 词法使用面：模块字面量、唯一驼峰成员、原始下界、框架 atom'),
 'jsapi_usage.py': ('replay', 'JSAPI 词法命中脚本（词表来自 L4-01/L4-02/L5-00 证据）'),
 'matrix.txt': ('replay', '钩子矩阵、per-module scopeId/.vue、27 条宽字符 UI 串、图片引用 44/44、原生桥方法矩阵、跨应用 atom'),
 'matrix.py': ('replay', '钩子/资源/native 桥矩阵脚本'),
 'finalize.py': ('replay', 'stats.json 汇总脚本'),
 'device_probe.txt': ('recorded', '笔上只读探针：安装树 15 项、libs/images/data 计数、md5、data 文件 1925 个、6 个 unzip 目录、DB 5 表 schema、miniapp 进程'),
 'device_probe.sh': ('replay', '笔上只读探针脚本（ssh stdin 执行；不含主机地址）'),
 'snapshot_probe.txt': ('recorded', '服务器快照侧只读探测：39 个预设 .amr（2+37）无本 appid；PackageList 3 文件 0 命中'),
 'README.md': ('replay', '证据说明、方法、复现命令、限制、脱敏与原料口径'),
 'make_manifest.py': ('replay', '本清单生成脚本'),
}
order = ['stats.json', 'app_audit.txt', 'app_audit.py', 'atom_tables.json', 'atom_tables.py',
         'depgraph.json', 'depgraph.py', 'elf_report.json', 'elf_dump.py', 'so_strings_evidence.txt',
         'strings_extract.py', 'jsapi_usage.txt', 'jsapi_usage.py', 'matrix.txt', 'matrix.py', 'finalize.py',
         'device_probe.txt', 'device_probe.sh', 'snapshot_probe.txt', 'README.md', 'make_manifest.py']
files = sorted(f for f in os.listdir(d) if f != 'manifest.json')
files = [f for f in order if f in files] + [f for f in files if f not in order]
entries = []
for i, f in enumerate(files, 1):
    b = open(os.path.join(d, f), 'rb').read()
    h = hashlib.sha256(b).hexdigest()
    mode, ds = desc.get(f, ('replay', '复现/生成脚本'))
    entries.append({'alias': 'L5-17#%d' % i, 'eid': 'E-' + h[:12], 'file': f, 'bytes': len(b),
                    'sha256': h, 'tier': 'Tier 1', 'mode': mode, 'desc': ds})
m = {'bucket': 'L5-17', 'title': '53中高考', 'rubric': 'A', 'snapshot': 'SNAP-2026-12-15',
     'generated': '2026-12-16',
     'source': {'installed_dir': '/userdisk/secondary/miniapp/data/mini_app/pkg/8001689142645268/a（只读）',
                'amr': None,
                'note': 'rootfs_x 39 个预设 .amr 无此 appid（仅设备已安装，dump-only）；原料为已安装树只读导出'},
     'redaction': ['疑似凭据/口令形态字面量只登记长度/字符集，不抄值',
                   '已剔除构建机绝对路径与本机绝对路径',
                   '无完整设备 SN/用户标识/密钥；未读取用户数据内容',
                   '设备路径仅保留 /userdisk 公开结构路径'],
     'entries': entries}
json.dump(m, open(os.path.join(d, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for e in entries:
    print(e['alias'], e['eid'], e['file'], e['bytes'])
print('entries', len(entries))
