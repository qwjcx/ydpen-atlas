#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_manifest.py — 生成 evidence/L5-22/manifest.json（E 编号 = sha256[:12]）。
路径全部相对本脚本目录（__dirname）；不写盘符绝对路径。
"""
import os, json, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

ORDER = [
 ('zip_inspect.py', 'ZIP 容器审计脚本（argv: .amr 路径；stdout -> zip_audit.txt）'),
 ('zip_audit.txt', 'ZIP 容器审计输出：839 成员/0 重复/全 deflate/2026-04-22/无 zip64/扩展名计数'),
 ('analyze_app.py', '静态解剖主脚本（argv: 解包目录；输出写到 __dirname）'),
 ('app_audit.txt', 'manifest/cert/目录计数对账：cert 837/837 一致；两 .so hash；manifest hash'),
 ('stats.json', '汇总数字：115 js.bin / 27,736 atom / 566 宽 atom(382 去重) / 768 边 / 32 页 / 钩子计数'),
 ('atom_tables.json', '115 个 js.bin 的 QuickJS atom 表（27,736 atom；24+ hex 与 20+ 混合字母数字已掩码）'),
 ('depgraph.json', 'require 依赖图：115 节点 / 768 去重边 / 0 悬空 / 37 根 / 45 出度 0'),
 ('pages.json', 'app.js.bin pages 表 32 项与入口 js.bin（全部存在）'),
 ('ui_strings.json', '宽 atom（UTF-16）UI 串 566 条 / 382 去重，按模块'),
 ('img_audit.json', 'images/assets 静态引用审计：696 图（663 被引/33 未引）、24 资源、0 缺文件'),
 ('kw_matrix.txt', '关键词 ↔ 模块命中矩阵（$falcon/$service_proxy/navTo/钩子等）'),
 ('hooks.py', '钩子矩阵脚本（读 atom_tables.json，写 hook_matrix.json）'),
 ('hook_matrix.json', '生命周期钩子：模块级计数 + 32 页面入口逐页钩子'),
 ('elf_scan.py', 'ELF64 纯标准库解析脚本（argv: 解包目录；写 elf_report.json）'),
 ('elf_report.json', '两个 .so：ELF 头/SONAME/NEEDED/导出导入/JSNewTextbookProxy 73 成员/业务类方法（RPATH 值不导出）'),
 ('so_strings.py', '原生库可读串与端点抽取脚本（argv: 解包目录）'),
 ('so_strings.txt', '.so 可读串摘录（剔除构建路径行；keyid 值掩码）'),
 ('so_endpoints.json', '端点/路径抽取：prod/test 域名、20 条 front/* 路径、用户态存储路径、JS 侧路径'),
 ('device_probe.sh', '设备只读探针脚本（ssh stdin；只读 ls/find/head/md5sum/stat）'),
 ('device_probe.txt', '设备探针摘录：安装态 manifest md5 与预设一致；libs 改名；data 目录计数（无用户内容）'),
 ('README.md', '方法、文件清单、复现命令、脱敏与限制'),
 ('make_manifest.py', '生成本 manifest（E = sha256[:12]）'),
]

entries = []
alias_n = 0
for fn, desc in ORDER:
    p = os.path.join(HERE, fn)
    if not os.path.isfile(p):
        print('MISSING', fn)
        continue
    alias_n += 1
    h = sha256(p)
    entries.append({
        'alias': 'L5-22#%d' % alias_n,
        'eid': 'E-' + h[:12],
        'file': fn,
        'bytes': os.path.getsize(p),
        'sha256': h,
        'tier': 'Tier 1',
        'mode': 'replay',
        'desc': desc,
    })

doc = {
 'bucket': 'L5-22',
 'title': '新课标学习',
 'rubric': 'A',
 'snapshot': 'SNAP-2026-12-15',
 'generated': '2026-12-15',
 'source': {
    'appid': '8001732611320145',
    'app_name': '新课标学习',
    'version': '2.8.10',
    'preset_amr': 'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001732611320145.amr',
    'amr_sha256': 'de6a34e6556e4190882920644ac9e5d0cfb0494185e99ef53931b77acf41988a',
    'amr_bytes': 11758561,
    'unpacked_dir_hint': 'rootfs_x 预设包（临时工作目录解包，未复制进公开仓库）',
    'device_installed': '/userdisk/secondary/miniapp/data/mini_app/pkg/8001732611320145/b/ (v2.8.10, readonly probe)'
 },
 'redaction': [
    'JS atom：24+ hex / 20+ 混合字母数字掩码为前 2 字符 + ****',
    '.so：不导出含构建路径的行；RPATH/RUNPATH 值不导出（仅段数）',
    '设备探针：只读；数据目录只记目录名/计数，<book-key> 哈希目录不导出；无凭据值/无本机绝对路径/无内网 IP',
    'every manifest path is relative to this directory (__dirname)'
 ],
 'entries': entries,
}
json.dump(doc, open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries=%d -> manifest.json' % len(entries))
for e in entries:
    print(e['alias'], e['eid'], e['file'], e['bytes'])
