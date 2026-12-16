#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build manifest.json for evidence/L4-05 (content-addressed ids E-<sha256[:12]>)."""
import os, sys, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = [
 ('README.md', '证据包说明（复现命令、产物、关键摘录、限制）', 'replay'),
 ('summary.json', '机器可读结论汇总（地址/计数/调用边/页面栈偏移/URL 方案）', 'replay'),
 ('demangle_sigs.py', '反修饰 22 个路由相关符号并简写 std 类型（itanium_demangler）', 'replay'),
 ('demangled_signatures.txt', '22 个路由相关符号的简化签名（startApp/launchPage/createApp/createPage/ParseFalconSchema 等）', 'replay'),
 ('list_routing_symbols.py', '由 dynsym 抽取 8 个路由核心类直接成员函数（短方法名）的脚本', 'replay'),
 ('routing_class_symbols.tsv', '178 行路由核心类导出符号表（class/addr/size/method/mangled）', 'replay'),
 ('extract_framework_strings.py', '提取三个 framework js.bin 的可打印 ASCII 串并记录哈希', 'replay'),
 ('framework_bins.json', '三个 js.bin 的字节数/sha256/可打印串数（二进制不入库）', 'replay'),
 ('js-framework.min.bin.strings.txt', 'js-framework.min.bin 的可打印 ASCII 串（888 条）', 'replay'),
 ('jsfm-nvue.js.bin.strings.txt', 'jsfm-nvue.js.bin 的可打印 ASCII 串（1100 条）', 'replay'),
 ('jsfm-service.js.bin.strings.txt', 'jsfm-service.js.bin 的可打印 ASCII 串（89 条）', 'replay'),
 ('count_classes.py', '按 L3-01 同规则统计 falcon 路由相关类的已定义 .dynsym 符号', 'replay'),
 ('class_counts.json', '路由相关类符号计数（FalconApp 67 / FalconStack 33 / FalconPage 31 等）', 'replay'),
 ('scan_uri_refs.py', 'ADRP 扫描：定位引用路由 rodata 串的 .text 地址与所属函数', 'replay'),
 ('uri_refs.txt', 'falcon://、arg0 报错串、launchMode/launchMultiPage/MultiPage、backpressed、__NAVIGATOR 名字的引用点', 'replay'),
 ('dis_routing.py', 'Capstone 反汇编摘录生成脚本（URI 处理器/navTo thunk/launchPage/栈访问器/popPage/handleBackPress）', 'replay'),
 ('dis_routing.txt', '反汇编摘录输出（PLT 解析到符号名）', 'replay'),
 ('dis_navigator.py', 'JSNavigator::init 与 5 个 __NAVIGATOR wrapper 的 BL/字符串摘要脚本', 'replay'),
 ('navigator_wrappers.txt', 'navigator wrapper 摘要输出', 'replay'),
 ('dump_callgraph.py', '选定函数 BL 目标（.dynsym + .rela.plt）与字符串引用提取脚本', 'replay'),
 ('callgraph_spec.json', 'dump_callgraph.py 的输入函数清单（45 项）', 'replay'),
 ('callgraph_routing.txt', '45 个路由/生命周期函数的 BL 目标与字符串引用', 'replay'),
 ('find_callers.py', '反向边扫描脚本（BL 目标经 PLT 名匹配）', 'replay'),
 ('callers_spec.json', 'find_callers.py 输入的去向符号清单', 'replay'),
 ('callers_routing.txt', '反向边结果（谁调用 startApp/launchPage/createApp/createPage/popPage/closePage/handleBackPress）', 'replay'),
 ('build_manifest.py', '生成本 manifest.json', 'replay'),
]
entries = []
for i, (fn, desc, mode) in enumerate(ORDER, 1):
    p = os.path.join(HERE, fn)
    if not os.path.isfile(p): print('MISSING', fn); continue
    b = open(p, 'rb').read()
    sha = hashlib.sha256(b).hexdigest()
    entries.append({'alias': 'L4-05#%d' % i, 'id': 'E-' + sha[:12], 'file': fn, 'bytes': len(b), 'sha256': sha, 'tier': 'Tier 1', 'mode': mode, 'description': desc})
doc = {
 'bucket': 'L4-05', 'title': '页面栈与路由', 'rubric': 'B', 'snapshot': 'SNAP-2026-12-15',
 'generated': '2026-12-16',
 'source': {'name': 'libfalcon.so', 'device_path': '/usr/lib/libfalcon.so', 'sha256': '96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5', 'bytes': 10559696, 'in_repo': False, 'note': '第三方固件库，公开仓库不收录二进制本体；哈希锚定见 evidence/L3-01/elf_meta.json'},
 'toolchain': {'python': '3.14.6', 'capstone': '5.0.7 (sub_falcon/_vendor)'},
 'redaction': '无本机绝对路径、设备 SN、密钥、设备 IP；js.bin 只留派生的可打印串与哈希',
 'entries': entries
}
json.dump(doc, open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries', len(entries))
for e in entries: print(e['alias'], e['id'], e['file'], e['bytes'])