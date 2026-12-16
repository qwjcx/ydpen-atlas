#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_manifest.py - build evidence/L5-07/manifest.json with content-addressed E-ids."""
import os, sys, json, hashlib
ev = os.path.dirname(os.path.abspath(__file__))
META = {
 'app_audit.json': ('Tier 1','replay','AMR 包审计：成员/解压/manifest/cert 逐条 size+md5 对账（83/83）、文件分类与哈希'),
 'app_audit.py': ('Tier 1','replay','app_audit 脚本'),
 'atom_table.py': ('Tier 1','replay','QuickJS 字节码 atom 表解析脚本（递归 8 个 js.bin）'),
 'atom_tables.json': ('Tier 1','replay','8 个 js.bin 的 atom 表（已脱敏；3569 atom，宽字符 314）'),
 'depgraph.json': ('Tier 1','replay','require 依赖图：8 节点 / 7 边 / 5 根'),
 'depgraph.py': ('Tier 1','replay','依赖图重建脚本'),
 'device_probe.txt': ('Tier 1','recorded','设备只读 SSH 探针记录（只读 ls/find/md5sum/ps/maps；脱敏）'),
 'elf_diff.json': ('Tier 1','replay','预设包 .so 与设备已安装 .so 的 ELF 对比摘要'),
 'elf_dump.py': ('Tier 1','replay','纯标准库 ELF64 解析脚本'),
 'elf_report.json': ('Tier 1','replay','预设包 libjsapi_softvideo.so ELF 全量报告（RPATH 已脱敏）'),
 'elf_report_installed.json': ('Tier 1','replay','设备已安装 libjsapi_softvideo_1957935931.so ELF 全量报告'),
 'finalize_data.py': ('Tier 1','replay','ELF 脱敏 / so_api / ui_strings / .so 字符串 / 差异 生成脚本'),
 'img_audit.json': ('Tier 1','replay','74 张 images/*.png 引用与盘上文件对账'),
 'img_audit.py': ('Tier 1','replay','图片对账脚本'),
 'installed_compare.json': ('Tier 1','recorded','预设 .amr 与设备已安装 a/ 树逐文件哈希对照与差异摘要'),
 'kw_matrix.py': ('Tier 1','replay','关键词→模块矩阵脚本'),
 'kw_matrix.txt': ('Tier 1','replay','精确 atom 匹配的关键词→模块矩阵（生命周期/服务/代理/播放器/渲染/导航/埋点）'),
 'README.md': ('Tier 1','replay','证据包说明：方法、复现命令、关键结论、脱敏与限制'),
 'scrub_atoms.py': ('Tier 1','replay','atom 凭据形态脱敏脚本（本包 0 命中）'),
 'so_api.json': ('Tier 1','replay','libjsapi_softvideo.so API 表：JS 回调方法 8 / C++ 方法 12 / 导入 / 签名摘要（预设+已安装）'),
 'so_strings_filtered.txt': ('Tier 1','replay','预设 .so 过滤后可读字符串（去符号修饰/去构建路径）310 条'),
 'so_strings_filtered_installed.txt': ('Tier 1','replay','已安装 .so 过滤后可读字符串 418 条（含 RUNPATH 串）'),
 'stats.json': ('Tier 1','replay','汇总计数与哈希基线'),
 'stats.py': ('Tier 1','replay','汇总统计脚本'),
 'ui_strings.json': ('Tier 1','replay','宽字符 atom 文案清单（CJK 34 条 + 私用区字形计数）'),
}
entries = []
files = sorted(f for f in os.listdir(ev) if os.path.isfile(os.path.join(ev, f)) and f != 'manifest.json')
for i, fn in enumerate(files, 1):
    p = os.path.join(ev, fn)
    b = open(p, 'rb').read()
    h = hashlib.sha256(b).hexdigest()
    tier, mode, desc = META.get(fn, ('Tier 1', 'replay', 'L5-07 证据'))
    entries.append({'alias': 'L5-07#%d' % i, 'eid': 'E-' + h[:12], 'file': fn, 'bytes': len(b), 'sha256': h, 'tier': tier, 'mode': mode, 'desc': desc})
man = {
 'bucket': 'L5-07', 'title': '视频播放器', 'rubric': 'A', 'snapshot': 'SNAP-2026-12-15',
 'generated': '2026-12-16',
 'source': {
   'appid': '8001661999525016',
   'preset_amr': 'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001661999525016.amr',
   'preset_amr_sha256': '35e7c91bb27d1e74931d300a9859943c68186de76b2650b0911d8a62958b151d',
   'preset_amr_bytes': 981174,
   'installed_tree': '/userdisk/secondary/miniapp/data/mini_app/pkg/8001661999525016/a/',
   'unpacked_dir': 'work (not shipped; rebuilt by app_audit.py)'
 },
 'redaction': [
   'ELF RPATH 中的构建机绝对路径替换为 <build-path-redacted>',
   '无本机绝对路径、无设备 IP、无完整设备序列号',
   'atom 经凭据形态扫描/掩码（本包 0 命中）',
   '不含原始 .amr / .so / .js.bin 二进制'
 ],
 'entries': entries
}
json.dump(man, open(os.path.join(ev, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries', len(entries))
for e in entries: print(e['alias'], e['eid'], e['file'])
