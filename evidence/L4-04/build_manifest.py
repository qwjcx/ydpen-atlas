#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build manifest.json for evidence/L4-04 (content-addressed E-<sha256[:12]>).
Usage: python build_manifest.py <evidence_dir>"""
import sys, os, json, hashlib

DESC = {
  'README.md': '证据包说明：复现命令、文件用途、关键结论、局限',
  'analyze_jq.py': '主分析器：ELF/dynsym/字符串引用/BL 目标（capstone 5.0.7）',
  'trace_registry.py': '注册链追踪：register_jq_jsapi→wrapper→JS_NewCModule→cmod_init→jq::*_init',
  'trace_registration.py': '逐 init 的 JS 注册事件流（atom + Set/SetAccessor/_SetPromise）',
  'find_callers.py': 'BL/B 调用者扫描脚本',
  'xref_scan.py': 'ADRP/ADR+ADD 函数指针引用扫描脚本',
  'build_tables.py': '生成模块表/成员表/安全边界表/复算报告',
  'build_manifest.py': '生成本清单',
  'probe_loadqjsmodule.py': '服务器只读复现脚本：libjsapi_proxy falcon::loadQJSModule 反汇编',
  'server_probe_notes.md': '服务器只读探测摘录（脱敏）',
  'jq_symbols.tsv': 'jq 命名空间 270 定义符号 + storage 局部体合成项',
  'jq_elf_meta.json': 'libfalcon ELF 摘要（sha256/size/jq 符号数/关键节）',
  'jq_string_refs.json': '94 个 jq 函数的字符串引用',
  'jq_inline_strings.json': 'MOVZ/MOVK 内联字符串（启发式）',
  'jq_calls.json': 'jq 函数 BL 目标（地址+最近符号）',
  'plt_map.json': 'PLT 桩→导入符号名映射（7067 条）',
  'jq_callers.json': '关键目标地址的直接 BL/B 调用者扫描结果（含 jq init 0 命中）',
  'jq_xrefs.json': '关键目标地址的 ADRP+ADD 引用扫描结果',
  'jq_thunk_xrefs.json': '13 个 wrapper 的 ADRP+ADD 引用（均仅 register_jq_jsapi 自身）',
  'jq_registry_chain.json': '13 条模块注册链地址表',
  'jq_registration_events.json': '逐 init 的 JS 注册事件流',
  'jq_modules.tsv': '13 模块总表：导出入 shape/init/注册链/成员数/L3-01 对账',
  'jq_members.tsv': '成员级明细：JS 名/类型/注册 API/C++ 符号/地址',
  'jq_security_boundaries.tsv': '能力与安全边界（沙箱调用、任意路径/命令/socket 等）',
  'jq_verify_report.json': '复算与 L3-01 69 项对账报告、Proposal',
}

def main():
    d = sys.argv[1]
    entries = []
    for f in sorted(os.listdir(d)):
        if f == 'manifest.json' or f.startswith('.'): continue
        p = os.path.join(d, f)
        if not os.path.isfile(p): continue
        b = open(p, 'rb').read()
        h = hashlib.sha256(b).hexdigest()
        entries.append({
            'id': 'E-' + h[:12], 'sha256': h, 'path': f, 'bytes': len(b),
            'description': DESC.get(f, 'jq 模块证据'), 'tier': 'Tier 1', 'replay': f.endswith('.py'),
        })
    man = {
        'bucket': 'L4-04',
        'title': 'jq模块（rubric B）',
        'snapshot': 'SNAP-2026-12-15',
        'source': {
            'name': 'libfalcon.so', 'device_path': '/usr/lib/libfalcon.so', 'local_ref': 'libs/libfalcon.so',
            'sha256': '96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5', 'bytes': 10559696,
            'in_repo': False, 'note': '第三方固件库，公开仓库不收录二进制本体',
        },
        'toolchain': {'python': '3.14.6', 'capstone': '5.0.7'},
        'upstream': ['evidence/L3-01/manifest.json', 'evidence/L3-01/dynsym_named.tsv', 'evidence/L3-01/jsapi_table.json'],
        'entries': entries,
    }
    json.dump(man, open(os.path.join(d, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('entries', len(entries))

if __name__ == '__main__':
    main()