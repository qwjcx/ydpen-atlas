#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import hashlib, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
DESC = {
 'README.md': ('证据包说明（对象/哈希、复现命令、产物、限制、脱敏）', True),
 'extract_core_jsapi.py': ('主脚本：ELF/dynsym 解析、16 类成员分类、模块映射、字符串筛选、复算', True),
 'elf_meta.json': ('ELF 元数据：sha256/大小/dynsym 计数/NEEDED 66/SONAME/RPATH 脱敏/vtable 类', True),
 'dynsym_named.tsv': ('.dynsym 全量有名符号 3,189 行（idx/bind/type/shndx/value/size/name）', True),
 'exports_defined.tsv': ('已定义导出 2,776 行（family 分组）', True),
 'exports_grouped.tsv': ('已定义导出按 family 计数（26 组）', True),
 'core_classes.tsv': ('16 个 JS*Proxy 类汇总：total/method/async/signal/lifecycle/other/注册模板符号数', True),
 'core_members.tsv': ('16 类 493 个成员明细：kind/member/stype/value/size/n_syms/symbol', True),
 'module_map.tsv': ('类→模块字面量→init 符号（16 计入 + JHeadSetInfoProxy 不计入）', True),
 'verify_report.json': ('复算与对账：类数/成员和/方法符号数/共享名/methods.json 0 差异/次级库/inventory 哈希', True),
 'strings_modules.txt': ('模块名、init 名、proxy 容器/mutex 字符串（已过滤路径串）', True),
 'strings_validation.txt': ('78 条参数校验字符串 should be …（已过滤路径串）', True),
 'strings_classes.json': ('每类 path-free 字符串计数与日志样例行', True),
 'scan_server_core_consumers.py': ('服务器只读扫描脚本：rootfs_x 中 libjsapi_export_core 引用', True),
 'server_core_consumers.txt': ('服务器扫描结果：4,013 文件/1,068 ELF，命中 3 文件', False),
 'probe_server_loader.py': ('服务器只读探针脚本：libfalcon 加载器字符串与 miniapp DT_NEEDED', True),
 'server_loader_strings.txt': ('libfalcon __load_custom_jsapis 字符串/符号；miniapp DT_NEEDED', False),
 'scan_apps_core_usage.py': ('服务器只读脚本：39 个 .amr 包 js.bin 标识符词法扫描', True),
 'app_core_usage.txt': ('39 个预设包的核心 JSAPI 方法名/模块字面量词法命中（非运行态）', False),
 'disasm_core_excerpt.py': ('服务器 capstone 摘录脚本：BL/B 目标解析 + 近似 ADRP+ADD 字符串引用', True),
 'disasm_excerpt.txt': ('8 个方法 + 5 个 init 入口的 capstone 摘录（调用目标确定；字符串引用近似）', False),
}
entries = []
for name in sorted(os.listdir(HERE)):
    if name == 'manifest.json' or not os.path.isfile(os.path.join(HERE, name)): continue
    b = open(os.path.join(HERE, name), 'rb').read()
    h = hashlib.sha256(b).hexdigest()
    desc, replay = DESC.get(name, ('补充产物', True))
    entries.append({'id': 'E-' + h[:12], 'sha256': h, 'path': name, 'bytes': len(b), 'description': desc, 'tier': 'Tier 1', 'replay': replay})
manifest = {
 'bucket': 'L4-01',
 'title': 'JSAPI_core（rubric B）',
 'snapshot': 'SNAP-2026-12-15',
 'source': {
  'name': 'libjsapi_export_core.so',
  'device_path': '/etc/miniapp/jsapis/libjsapi_export_core.so',
  'local_ref': 'libs/libjsapi_export_core.so',
  'sha256': '88ed844a911d7c0b318808fb6109fd8159563ebfba36978ecab678167c572535',
  'bytes': 1210280,
  'in_repo': False,
  'note': '第三方固件库，公开仓库不收录二进制本体',
 },
 'toolchain': {'python_local': '3.14.6', 'python_server': '3.12', 'capstone': '5.0.7'},
 'entries': entries,
}
json.dump(manifest, open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries', len(entries))
for e in entries: print(e['id'], e['path'], e['bytes'])