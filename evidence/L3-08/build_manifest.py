#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build evidence/L3-08/manifest.json with content-addressed E-ids (sha256[:12]).
Usage: python build_manifest.py"""
import os, json, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))

DESC = {
    'README.md': '证据包说明（复现命令、产物索引、脱敏与限制）',
    'analyze_elf.py': '主脚本：ELF 元数据/节表/动态段 + dynsym 全表 + AArch64 BL/B 调用图（纯标准库）',
    'extract_strings.py': '脱敏字符串抽取（.rodata/.data.rel.ro/.comment/.data，offset+VA）',
    'disasm_key.py': 'capstone 定点反汇编 + rodata 字符串交叉引用',
    'extract_api.py': '关键 API 符号筛选为 api_symbols.tsv',
    'summarize_revdep.py': '反向依赖全树扫描输出汇总',
    'verify.py': 'inventory 哈希/大小复核 + 消费者计数 + numbers 相交键对照',
    'build_manifest.py': '生成 manifest.json（内容寻址 E-id）',
    'scripts/revdep_scan.sh': '服务器只读：按关键字 grep 反向依赖（初筛）',
    'scripts/needed_scan_server.py': '服务器只读：解析 libs 目录各 ELF 的 DT_NEEDED 与未定义符号',
    'scripts/needed_all_server.py': '服务器只读：遍历 rootfs_x 全部文件（4035/1063 ELF）的 DT_NEEDED 与未定义导入',
    'scripts/data_probe_server.py': '服务器只读：文本数据文件 sha256 与头 96 B',
    'scripts/pinyin_header_probe.py': '服务器只读：两版 dict_pinyin.dat 头 128 B hexdump',
    'scripts/pinyin_layout_probe.py': '服务器只读：拼音词典 8 字节记录布局假设检验',
    'scripts/dict_path_strings_server.py': '服务器只读：业务库中 dict/opencc/路径字符串扫描',
    'scripts/dict_path_strings2_server.py': '服务器只读：business_core/base_core 可读字符串扫描',
    'scripts/live_dirs_probe.sh': '设备只读：openccconfig/localdict 目录存在性检查',
    'scripts/live_dirs_probe2.sh': '设备只读：/userdisk 与 output 顶层目录名',
    'scripts/live_dirs_probe3.sh': '设备只读：/userdisk/uresource/localdict 列表',
    'scripts/live_dict_header_probe.sh': '设备只读：localdict 4 个 .dat 头 96 B 与计数',
    'scripts/live_dict_header_probe2.sh': '设备只读：2 个 .dat 头 120 B offset hexdump',
    'out/summary.json': '5 库 ELF 计数汇总（size/sha/needed/dynsym/callgraph 边数）',
    'out/api_symbols.tsv': '5 库关键导出符号表（lib/value/size/bind/type/name，178 行）',
    'out/api_symbols_counts.json': 'api_symbols.tsv 各库行数',
    'out/disasm_key.txt': '定点反汇编与 rodata 交叉引用摘录（16hex 常量不落原文）',
    'out/revdep_needed_all.txt': '全树 DT_NEEDED/未定义导入扫描原始输出',
    'out/revdep_summary.tsv': '按目标库汇总的消费者清单与计数',
    'out/data_probe.txt': '数据文件 sha256 与头 96 B（pinyin/icu/nmt tokenizer/jieba）',
    'out/pinyin_header_probe.txt': '两版 dict_pinyin.dat 头 128 B hexdump',
    'out/pinyin_layout_probe.txt': '413×8 B 记录假设检验结果',
    'out/dict_path_strings.txt': '业务库 dict/opencc/path 字符串（脱敏）',
    'out/dict_path_strings2.txt': 'business_core/base_core 可读字符串（脱敏）',
    'out/live_dirs_probe.txt': '设备只读：openccconfig/localdict 目录探针输出',
    'out/live_dirs_probe2.txt': '设备只读：userdisk/output 顶层目录名',
    'out/live_dirs_probe3.txt': '设备只读：uresource/localdict 列表',
    'out/live_dict_header_probe.txt': '设备只读：4 个 .dat 头 96 B 与文件计数',
    'out/live_dict_header_probe2.txt': '设备只读：2 个 .dat 头 120 B offset hexdump',
    'out/verify.json': '复核结果：哈希/大小、消费者计数、numbers.json 相交键',
    'scripts/ime_strings_probe.py': 'libfalcon 副本内 IME/ICU/fuzzy 相关字符串上下文探针',
    'out/ime_strings_probe.txt': 'libfalcon 内 dict_pinyin/ime_res/user_dict/icu/fuzzy 字符串定位结果',
}

def desc_for(rel):
    if rel in DESC:
        return DESC[rel]
    b = os.path.basename(rel)
    if b.endswith('.meta.json'):
        return 'ELF 元数据：' + b[:-len('.meta.json')]
    if b.endswith('.dynsym.tsv'):
        return '全量有名 dynsym：' + b[:-len('.dynsym.tsv')]
    if b.endswith('.callgraph.tsv'):
        return 'AArch64 BL/B 调用图：' + b[:-len('.callgraph.tsv')]
    if b.endswith('.strings.tsv'):
        return '脱敏字符串表：' + b[:-len('.strings.tsv')]
    return 'L3-08 证据文件'

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

SOURCES = [
    ('libfuzzy_search.so', 'oem/YoudaoDictPen/output/libs/libfuzzy_search.so', 130032, '2bf7806f3720fbd4f7411d5e36bf913499fbd2ecb07ea44343e49418f37f991d'),
    ('libyddal_base_dict.so', 'oem/YoudaoDictPen/output/libs/libyddal_base_dict.so', 71576, 'bd9f4c8d8e5fb79db3b39f27c093e0c674e25282a1e3fc21c92ec08c07fe595a'),
    ('libopencc.so', 'oem/YoudaoDictPen/output/libs/libopencc.so', 219056, 'b0c2958294ed65f23438e5700177acb896ace3e4f4f90592a11de15efa1848dd'),
    ('libpcre32.so.0.0.12', 'oem/YoudaoDictPen/output/libs/libpcre32.so.0.0.12', 165816, 'cdf2b6ce2a93adf5dbfa4292ed55c1a170b6fe67798782e4c0578eec04fe1921'),
    ('libpcre32.so', 'oem/YoudaoDictPen/output/libs/libpcre32.so', 104360, '266a4d600d8d2b715157e915e06e6bd974df5ddbcb6008b575613ca68308de3b'),
]

def main():
    entries = []
    for dp, dn, fn in os.walk(HERE):
        dn[:] = [d for d in dn if d != '__pycache__']
        for f in sorted(fn):
            if f == 'manifest.json' or f.endswith('.pyc'):
                continue
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, HERE).replace(os.sep, '/')
            s = sha256(p)
            entries.append(dict(id='E-' + s[:12], sha256=s, path=rel, bytes=os.path.getsize(p), description=desc_for(rel), tier='Tier 1', replay=True))
    entries.sort(key=lambda e: e['path'])
    man = dict(
        bucket='L3-08', title='检索文本（rubric B）', snapshot='SNAP-2026-12-15',
        source=[dict(name=n, device_path=p, local_ref='tmp-only（不入公开仓库）', sha256=s, bytes=b, in_repo=False, note='第三方/厂商固件库，公开仓库不收录二进制本体') for n, p, b, s in SOURCES],
        data_sources=[
            dict(path='etc/miniapp/resources/ime_res/lib64/dict_pinyin.dat', bytes=1071858, sha256='dc1663160a5312c49300a8149d71e44a305c97a86383eb124e8b2faea4606c90'),
            dict(path='etc/miniapp/resources/ime_res/lib/dict_pinyin.dat', bytes=180914, sha256='714da7c7baab90ae54c244aee794f11b3e063222865eae6a809081b7266bc96f'),
            dict(path='etc/miniapp/resources/icu/icudt56l.dat', bytes=22197648, sha256='ff75ea17e9853abf1877eb1c2ac657a371cff3b222e7bc402cc6202e2e1974e4'),
        ],
        toolchain=dict(python_pc='3.14.6', python_server='3.12', capstone='5.0.7 (disasm_key.py only)'),
        redaction=['build-path-> <build-path-redacted>', '16hex rodata const-> <redacted-16hex-token>', 'host-path-> <host-path-redacted>', 'IP-> <pen-ip>', 'SN-> MEB0...'],
        entries=entries,
    )
    out = os.path.join(HERE, 'manifest.json')
    json.dump(man, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('entries', len(entries))
    for e in entries:
        print(e['id'], e['bytes'], e['path'])

if __name__ == '__main__':
    main()