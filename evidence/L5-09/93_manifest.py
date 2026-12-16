#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""93_manifest.py <evidence_dir> — 生成 manifest.json（alias L5-09#n / eid E-sha256[:12] / bytes / sha256 / tier / mode / desc）。"""
import os, sys, json, hashlib
d = os.path.abspath(sys.argv[1])
meta = [
 ('01_stats.json','replay','包级统计 + manifest/cert 复算（647 成员、645/645 cert 一致）'),
 ('02_atoms.json','replay','124 个 *.js.bin 的 QuickJS atom 表（24,225 atom、447 宽字符 atom）'),
 ('03_so_elf.json','replay','两枚 .so 的 ELF64 解析（段/NEEDED/导出符号全表/JSAPI 类；RPATH 构建路径已脱敏）'),
 ('04_jsapi_methods.json','replay','JSAPI 方法全表：JSCloudDiskProxy 87 + JSCloudDiskShareProxy 61（146 去重名）'),
 ('05_depgraph.json','replay','require 依赖图：124 节点 / 917 边 / 16 根'),
 ('06_ui_strings.json','replay','447 条宽 atom UI 词条（70 个模块）'),
 ('07_jsapi_callsites.json','replay','JS atom ↔ JSAPI 方法名共现（146 个去重方法中 92 个命中 JS atom）'),
 ('08_nav_probe.json','replay','跨应用 falcon:// URI、navTo、页面生命周期 atom 探测'),
 ('09_pages.json','replay','14 条页面路由、主题变体、钩子 atom 表'),
 ('10_elf_classes.json','replay','导出符号按类聚合计数（两枚 .so）'),
 ('11_endpoints.json','replay','30 条 API 路径模板 + 2 个主机（prod/test）'),
 ('11_endpoints.txt','replay','同 11_endpoints.json 的可读版'),
 ('12_sign_const_shape.txt','replay','签名 key getter 引用常量的形态/长度（只记掩码，不含凭据值）'),
 ('13_assets.tsv','replay','520 张 PNG 资源清单：相对路径/字节/sha256'),
 ('13_assets_summary.json','replay','资源按目录聚合统计'),
 ('14_device_probe.txt','replay','笔只读探针 1：安装目录/进程 maps/数据目录（主机名已替换）'),
 ('15_installed_probe.txt','replay','笔只读探针 2：已安装 a/ 树清单与 md5'),
 ('16_installed_manifest_probe.txt','replay','笔只读探针 3：已安装 manifest 字段与 SQLite 表名'),
 ('17_db_schema.txt','replay','clouddisk.db 仅 schema（23 表/22 索引，无用户行）'),
 ('18_installed_vs_pkg.json','replay','预设包 .so 与笔上已安装 .so 对比（字节/哈希/符号表）'),
 ('24_symtargets.json','replay','签名相关导出符号地址/大小'),
]
scripts = ['01_stats.py','02_atoms.py','03_elf.py','04_strings.py','05_bridge.py','06_jsapi_callsites.py','07_nav_probe.py','08_depgraph.py','10_device_probe.sh','11_device_install_probe.sh','12_installed_manifest_probe.sh','14_db_schema_probe.sh','15_elf_summary.py','17_assets.py','18_pages.py','24_symtargets.py','25_sign_disasm.py','26_sign_const_shape.py','92_finalize.py','93_manifest.py']
entries = []; n = 0
for name, mode, desc in meta:
    b = open(os.path.join(d, name), 'rb').read(); h = hashlib.sha256(b).hexdigest(); n += 1
    entries.append({'alias': 'L5-09#%d' % n, 'eid': 'E-' + h[:12], 'file': name, 'bytes': len(b), 'sha256': h, 'tier': 'Tier 1', 'mode': mode, 'desc': desc})
for name in scripts:
    b = open(os.path.join(d, name), 'rb').read(); h = hashlib.sha256(b).hexdigest(); n += 1
    entries.append({'alias': 'L5-09#%d' % n, 'eid': 'E-' + h[:12], 'file': name, 'bytes': len(b), 'sha256': h, 'tier': 'Tier 1', 'mode': 'replay', 'desc': 'script: ' + name})
_b = open(os.path.join(d, '05_bridge.json'), 'rb').read(); _h = hashlib.sha256(_b).hexdigest(); n += 1
entries.append({'alias': 'L5-09#%d' % n, 'eid': 'E-' + _h[:12], 'file': '05_bridge.json', 'bytes': len(_b), 'sha256': _h, 'tier': 'Tier 1', 'mode': 'replay', 'desc': '桥名/模块名/JSAPI 关键字 atom 共现（静态关键词扫描）'})
m = {'bucket': 'L5-09', 'title': '有道云盘', 'rubric': 'A', 'snapshot': 'SNAP-2026-12-15', 'generated': '2026-12-15',
     'source': {'amr': 'oem/secondary/etc/miniapp/resources/presetpkgs/8001667273038889.amr', 'appid': '8001667273038889', 'amr_bytes': 6401011, 'amr_sha256': '78333d96934357eb3c464bcad63569926d77ad0df47e5d8126994fd996536636', 'tier0_note': '原始 .amr 与笔上 .so 属 Tier 0 固件内容，公开仓库不收录'},
     'redaction': ['不含完整 SN / 主机名替换为 <pen-host>', '不含设备 IP', '不含本机绝对路径与 /data1 构建路径（RPATH 已替换）', '凭据仅记形态/长度/2 位掩码，不抄值', '数据库仅 schema，无用户行'],
     'entries': entries}
json.dump(m, open(os.path.join(d, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries', len(entries))
for e in entries[:5]: print(e['alias'], e['eid'], e['file'], e['bytes'])