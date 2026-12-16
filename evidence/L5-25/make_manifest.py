#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_manifest.py - 为 evidence/L5-25 产物生成 manifest.json（E-<sha256[:12]>，含字节数与描述）。
用法: python3 make_manifest.py   （在 evidence/L5-25 目录内/外均可，路径以 __file__ 定位）"""
import os, json, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = [
    ('amr_analysis.json', 'replay', '8001736586947101.amr 只读解剖：ZIP/manifest/cert/5 个 js.bin 的 atom 表与宽 atom/依赖图/页面/304 图片引用对账/资产/关键词/端点/脱敏计数'),
    ('summary.json', 'replay', '静态解剖汇总：manifest/cert/js/依赖图/图片/资产/ELF 摘要/设备对比/关键词计数'),
    ('audit.txt', 'replay', '关键数字对账文本：哈希、ZIP、cert、js.bin、.so、设备安装对比'),
    ('depgraph.txt', 'replay', 'JS 依赖图：5 节点 / 2 条 require 边（index 与 useGuidePage 各指向 BackButton）、入度与根'),
    ('kw_matrix.txt', 'replay', 'atom 精确匹配关键词矩阵（生命周期/框架/桥/bluetooth/httpbridge/UI 字段）'),
    ('sensitive_scan.txt', 'replay', '敏感字面量扫描计数：疑似凭据 1 条已 [REDACTED]、IPv4/email/私钥/长 hex atom 均 0'),
    ('elf_report.json', 'replay', '包内 2 个 .so 的 ELF64 解析：dynsym/导出/导入/DT_NEEDED/JS*Proxy 类成员（RPATH 原值不输出，仅记段数）'),
    ('so_strings.json', 'replay', '2 个 .so 过滤后的可打印字符串（构建路径串只计数不落值）'),
    ('installed_compare.json', 'replay', '设备只读探针 md5 清单 vs 预设 cert：312/314 同路径一致、2 个 .so 改名换路径、关键文件 sha256 相等'),
    ('pen_probe.txt', 'recorded', '2026-12-16 设备只读探针原始输出：安装树计数/哈希/libs/jsapi_dump/进程 maps/日志位置'),
    ('README.md', 'replay', '证据包说明：来源、文件索引、复现步骤、方法口径、脱敏与限制'),
    ('analyze_amr.py', 'replay', 'ZIP + JS atom 表解析、依赖图、图片/资产、关键词、端点、脱敏脚本（默认读 __file__ 上溯的私有 vault，或 L525_AMR）'),
    ('elf_scan.py', 'replay', '纯标准库 ELF64 解析脚本（直接读 .amr zip 内 .so，不落盘）'),
    ('so_strings.py', 'replay', '.so 可打印字符串筛选脚本（排除符号/库名/构建路径/长串）'),
    ('verify_installed.py', 'replay', '解析 pen_probe.txt 的 md5 清单并与预设 cert 对账（含关键文件 sha256 对比）'),
    ('summarize.py', 'replay', '生成 summary.json/audit.txt/depgraph.txt/kw_matrix.txt/sensitive_scan.txt 的汇总脚本'),
    ('make_manifest.py', 'replay', '本脚本：计算产物 sha256 并生成 manifest.json'),
    ('pen_probe.sh', 'recorded', '设备只读探针脚本：经 ssh stdin 在笔上执行，输出安装树计数/哈希/libs/jsapi_dump/maps；不写设备'),
]
entries = []
for i, (fn, mode, desc) in enumerate(FILES, 1):
    p = os.path.join(HERE, fn)
    b = open(p, 'rb').read()
    h = hashlib.sha256(b).hexdigest()
    entries.append({'alias': 'L5-25#%d' % i, 'eid': 'E-' + h[:12], 'file': fn, 'bytes': len(b), 'sha256': h,
                    'tier': 'Tier 1', 'mode': mode, 'desc': desc})
a = json.load(open(os.path.join(HERE, 'amr_analysis.json'), encoding='utf-8'))
manifest = {
    'bucket': 'L5-25',
    'title': 'YoudaoOpenEar',
    'rubric': 'A',
    'snapshot': 'SNAP-2026-12-15',
    'generated': '2026-12-16',
    'source': {'appid': '8001736586947101', 'amr': a['amr']['repo_path'], 'amr_bytes': a['amr']['bytes'],
               'amr_sha256': a['amr']['sha256'],
               'installed_tree_device': '/userdisk/secondary/miniapp/data/mini_app/pkg/8001736586947101/a'},
    'redaction': ['无完整 SN/凭据值/内网 IP/本机绝对路径/构建路径',
                  'atom 疑似凭据字面量整体替换为 [REDACTED]（index.js.bin 1 处），原值与前缀不入公开证据',
                  '.so 的构建路径字符串只计数不落值（每库 2 条）',
                  '设备探针只读，仅文件清单/大小/哈希/进程 maps 命中数；data/ 为空目录'],
    'entries': entries,
}
json.dump(manifest, open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('manifest entries', len(entries))
for e in entries:
    print(e['alias'], e['eid'], e['file'], e['bytes'])
