#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate manifest.json for evidence/L5-28 (E-<sha256[:12]>)."""
import os, json, hashlib, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
PRI = ['app_audit.txt', 'stats.json', 'atom_tables.json', 'depgraph.json', 'pages.json', 'elf_report.json',
       'jsapi_methods.json', 'bridge_table.json', 'so_endpoints.json', 'so_strings.txt', 'ui_strings.json',
       'hook_matrix.json', 'kw_matrix.txt', 'img_audit.json', 'constant_appids.json', 'nav_targets.json',
       'installed_compare.txt', 'device_probe.txt', 'README.md']
DESC = {
 'app_audit.txt': 'manifest/cert/文件清单对账（808 文件、cert 806/806、未认证 2）',
 'stats.json': '汇总计数与 sha256',
 'atom_tables.json': '113 个 js.bin 的 QuickJS atom 表（24532 atom，宽 617；已脱敏）',
 'depgraph.json': 'require 依赖图（113 节点/696 边/27 根/0 悬空）+ 入出度',
 'pages.json': 'app.js.bin pages 表 25 条路由',
 'elf_report.json': '两个 .so 的 ELF64 解析：section/DT_NEEDED/dynsym 全表/JSTextbookProxy 68 成员/导入导出（RPATH 构建路径剔除）',
 'jsapi_methods.json': 'JSTextbookProxy 68 方法表（JS atom 命中归属）与模块初始化导出',
 'bridge_table.json': 'native 服务桥：textbookManager 包装模块 atom、getTextbookManager/textbook/$service_proxy 模块清单',
 'so_endpoints.json': '.so 与 JS 的域名/URL/API 路径/参数与 SQL 表名',
 'so_strings.txt': '两个 .so 的关键词过滤可读串（构建路径行已剔除）',
 'ui_strings.json': '50 个模块 617 条宽字符 atom（中/英 UI 文案与日志）',
 'hook_matrix.json': '生命周期/框架 atom → 模块矩阵',
 'kw_matrix.txt': '关键词→模块矩阵（native API、服务、导航、凭据键）',
 'img_audit.json': '667 张 images/*.png 引用对账（666 引用/0 缺失/1 未引用）+ 24 张 assets + 图标',
 'constant_appids.json': 'Constant 表 87 组 appid+名称 对（含 8080212335092787 TextBook）',
 'nav_targets.json': 'falcon:// 与 navTo/launchMode atom 的模块上下文',
 'installed_compare.txt': '已安装 a/ vs amr：806 相同 / 2 个 .so 安装期改名替换',
 'device_probe.txt': 'recorded：设备只读探针（计数/libs sha256/文本库大小/未加载 maps）+ a/ 全量 md5 列表',
 'README.md': '证据包说明与复现步骤',
 'fetch_amr.sh': '从服务器解包树取回预设 amr 并解包到私有 vault（Tier 0，不入库）',
 'parse_atoms.py': '解析全部 js.bin 的 QuickJS atom 表',
 'scrub_atoms.py': '凭据形态 atom 掩码器（本包 0 命中）',
 'build_depgraph.py': '重建 require 依赖图',
 'elf_scan.py': '纯标准库 ELF64 解析器',
 'so_strings.py': '提取 .so 字符串/端点/表名与 JS 路径字面量',
 'build_evidence.py': '生成 app_audit/img_audit/ui_strings/hook_matrix/kw_matrix/pages/stats',
 'build_tables.py': '生成 jsapi_methods/bridge_table/constant_appids/nav_targets',
 'installed_compare.py': '已安装 a/ md5 清单 vs amr 对账',
 'probe_tree.sh': '设备只读探针脚本（ssh sh -s 标准输入执行）',
}
files = [f for f in os.listdir(HERE) if os.path.isfile(os.path.join(HERE, f)) and f not in ('manifest.json',) and not f.startswith('_')]
order = [f for f in PRI if f in files] + sorted(f for f in files if f not in PRI and f not in PRI)
entries = []
for i, f in enumerate(order, 1):
    p = os.path.join(HERE, f)
    b = open(p, 'rb').read()
    h = hashlib.sha256(b).hexdigest()
    eid = 'E-' + h[:12]
    mode = 'replay' if f.endswith(('.py', '.sh')) or f in ('app_audit.txt','stats.json','atom_tables.json','depgraph.json','pages.json','elf_report.json','jsapi_methods.json','bridge_table.json','so_endpoints.json','so_strings.txt','ui_strings.json','hook_matrix.json','kw_matrix.txt','img_audit.json','constant_appids.json','nav_targets.json','installed_compare.txt') else 'recorded'
    entries.append({'alias': 'L5-28#%d' % i, 'eid': eid, 'file': f, 'bytes': len(b), 'sha256': h, 'tier': 'Tier 1', 'mode': mode, 'desc': DESC.get(f, '')})
mf = {'bucket': 'L5-28', 'title': '英语同步学', 'rubric': 'A', 'snapshot': 'SNAP-2026-12-15', 'generated': datetime.date.today().isoformat(),
      'source': {'appid': '8080212335092787', 'preset_amr': 'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080212335092787.amr (server unpack tree, read-only)',
                 'installed_tree': '/userdisk/secondary/miniapp/data/mini_app/pkg/8080212335092787 (a/ + data/, read-only probe)'},
      'redaction': ['凭据形态 atom 扫描 0 命中（scrub_atoms.py）', 'RPATH 厂商构建路径整段不写入，含构建路径的字符串行剔除', '本机绝对路径不写入，脚本用 __dirname/HERE', '设备 IP 不写入', 'data/ 只记大小与表名，不收录用户内容'],
      'entries': entries}
json.dump(mf, open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries', len(entries))
for e in entries: print(e['alias'], e['eid'], e['file'])
