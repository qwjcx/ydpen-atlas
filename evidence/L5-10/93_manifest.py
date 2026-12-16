#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""93_manifest.py <evidence_dir> — 生成 manifest.json（alias L5-10#n / eid E-sha256[:12] / bytes / sha256 / tier / mode / desc）。"""
import os, sys, json, hashlib
d = os.path.abspath(sys.argv[1])
meta = [
 ('01_stats.json', 'replay', '包级统计 + manifest/cert 复算（ZIP 7 成员、解包 411,084 B、cert 6/6 一致）'),
 ('02_atoms.json', 'replay', '4 个 *.js.bin 的 QuickJS atom 表（345 atom、0 宽字符 atom）'),
 ('03_elf.json', 'replay', '两枚 .so 的 ELF64 解析（dynsym/导出/导入/NEEDED/JS*Proxy 类；RPATH/RUNPATH 已脱敏）'),
 ('04_strings.json', 'replay', '脱敏字符串分类：4 个 API 主机 + ASR 参数名 + 日志模板；构建路径替换、凭据值不落盘'),
 ('05_depgraph.json', 'replay', '依赖图两口径：W5 原口径 0 边/4 根；扩展口径 1 边/3 根（app.js.bin → services/record-service.js.bin）'),
 ('06_jsapi.json', 'replay', 'JSAPI 4 类 78 成员项（8 生命周期项 + 70 API 项）+ JS atom 共现（37 个唯一方法名）+ 业务层导出按类聚合'),
 ('07_pages_lifecycle.json', 'replay', '2 条页面路由、模块/生命周期钩子、UI 字面量、服务模块 175 atom 全表与 action/event 候选'),
 ('08_installed_compare.json', 'recorded', '预设包 vs 笔上已安装态：4 个 js.bin md5 全同、manifest 逐字节同、2 个 .so 字节/哈希不同但导出符号与 JSAPI 一致'),
 ('09_device_probe.txt', 'recorded', '笔只读探针 1：安装树 7 文件/大小/md5/sha256、data 空、pid 222 maps（主机名已替换）'),
 ('10_installed_manifest_probe.txt', 'recorded', '笔只读探针 2：已安装 manifest.json 内容（1,280 B，与预设逐字节一致）'),
 ('11_runtime_maps_probe.txt', 'recorded', '笔只读探针 3：miniapp pid 222 已加载 app 级 .so 22 枚（10 business + 12 jsapi，跨 12 app；含录音服务两枚）'),
 ('11_inbound_scan.json', 'replay', '39 个预设 .amr 反查：36 含 appid 字面量、15 含 record-service 字面量（含自身 → 14 个外部 app）'),
]
scripts = [
 ('01_stats.py', 'script: 包级统计 + manifest/cert 复算'),
 ('02_atoms.py', 'script: QuickJS atom 表解析'),
 ('03_elf.py', 'script: ELF64 dynsym/NEEDED/JS*Proxy 解析（路径脱敏）'),
 ('04_strings.py', 'script: 脱敏字符串/端点/参数名提取'),
 ('05_depgraph.py', 'script: 依赖图两口径重建'),
 ('06_jsapi.py', 'script: JSAPI 类表 + JS atom 共现 + 业务导出分组'),
 ('07_pages_lifecycle.py', 'script: 页面/钩子/UI/服务 atom 提取'),
 ('08_installed_compare.py', 'script: 预设 vs 已安装对照'),
 ('09_device_probe.sh', 'script: 笔只读探针 1'),
 ('10_installed_manifest_probe.sh', 'script: 笔只读探针 2'),
 ('11_runtime_maps_probe.sh', 'script: 笔只读探针 3'),
 ('11_inbound_scan.py', 'script: 39 预设 amr 反查'),
 ('93_manifest.py', 'script: 生成本 manifest'),
 ('README.md', '复现与脱敏说明'),
]
entries = []; n = 0
for name, mode, desc in meta + [(n_, 'replay', d_) for n_, d_ in scripts]:
    b = open(os.path.join(d, name), 'rb').read(); h = hashlib.sha256(b).hexdigest(); n += 1
    entries.append({'alias': 'L5-10#%d' % n, 'eid': 'E-' + h[:12], 'file': name, 'bytes': len(b), 'sha256': h, 'tier': 'Tier 1', 'mode': mode, 'desc': desc})
m = {'bucket': 'L5-10', 'title': '录音服务', 'rubric': 'A', 'snapshot': 'SNAP-2026-12-15', 'generated': '2026-12-15',
     'source': {'amr': 'oem/secondary/etc/miniapp/resources/presetpkgs/8001670668055425.amr', 'appid': '8001670668055425', 'amr_bytes': 127150,
                'amr_sha256': '7079c0630a18416299509a6467d6898844d1ae9b8c45c8ac18f18c01c1d14675',
                'tier0_note': '原始 .amr、笔上 .so 与临时解包树属 Tier 0 固件内容，公开仓库不收录'},
     'redaction': ['不含完整 SN / 主机名替换为 <pen-host>', '不含设备 IP', '不含本机绝对路径与构建路径（RPATH/RUNPATH→<redacted-build-path>，日志路径→<build-path>）',
                   '凭据仅记键名/形态，不抄值', '仅静态包内容与只读探针（清单/哈希/maps 路径），无用户内容'],
     'entries': entries}
json.dump(m, open(os.path.join(d, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries', len(entries))
for e in entries: print(e['alias'], e['eid'], e['file'], e['bytes'])
