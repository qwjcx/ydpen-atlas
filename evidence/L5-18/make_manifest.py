import os, hashlib, json, sys

d = os.path.dirname(os.path.abspath(__file__))
desc = {
 'atom_tables.json': ('replay', '34 个 js.bin 的 QuickJS atom 表（已脱敏；8432 atom，其中 139 宽字符 atom）'),
 'depgraph.json': ('replay', 'require 依赖图：34 节点 / 92 条边 / 7 根 / 0 悬空'),
 'elf_report.json': ('replay', '包内两个 .so 的 ELF64 解析：ELF 头/section/DT_NEEDED/dynsym 全表/JS*Proxy 类成员/导入（RPATH 构建路径已剔除）'),
 'elf_installed_summary.json': ('recorded', '设备已安装 lib*_713674709.so 的 ELF 摘要：SONAME/NEEDED/RUNPATH 被安装期改写、size/sha256'),
 'so_strings.txt': ('replay', '两个 .so 的可读字符串（关键词过滤；构建路径行已剔除；keyid 值已掩码）'),
 'so_endpoints.json': ('replay', '域名/URL/API 路径/协议参数键/JS 侧路径字面量'),
 'app_audit.txt': ('replay', 'manifest/cert/文件清单 size+md5 对账输出'),
 'img_audit.json': ('replay', '174 张 images/*.png 引用对账（无缺失/无未引用）+ camera.png 图标'),
 'ui_strings.json': ('replay', '15 个模块的宽字符 atom（中文 UI 词条，139 条）'),
 'hook_matrix.json': ('replay', '生命周期/框架 atom → 模块矩阵 + 每模块 atom 计数'),
 'kw_matrix.txt': ('replay', 'native 桥/导航/服务/生命周期/feature/主题 atom → 模块矩阵'),
 'stats.json': ('replay', '本桶计数汇总：包/cert/JS 图/图片/原生库'),
 'installed_compare.txt': ('replay', '已安装 a/ 212 文件 vs amr：210 md5 相同，仅 2 个 .so 安装期改写'),
 'device_probe.txt': ('recorded', '设备只读 SSH 探针：已安装树计数/md5/字节、进程 maps、数据目录计数（文件名不含 SN）'),
 'runtime_logs.txt': ('recorded', '设备既有轮转日志中的 ai_camera 命中摘录（2026-12-14，已脱敏 MEB0...）'),
 'README.md': ('replay', '证据说明、方法、复现、限制'),
 'fetch_amr.sh': ('replay', '只读取回服务器预设 .amr 并解包到 raw/pkg（host 用占位符）'),
 'parse_atoms.py': ('replay', 'QuickJS atom 表解析脚本'),
 'scrub_atoms.py': ('replay', 'atom 表凭据脱敏脚本（保留前 2 位 + ****）'),
 'build_depgraph.py': ('replay', 'require 依赖图重建脚本'),
 'elf_scan.py': ('replay', 'ELF64 解析脚本（纯标准库；RPATH 剔除）'),
 'so_strings.py': ('replay', '.so 字符串/端点抽取脚本'),
 'build_evidence.py': ('replay', '对账/图片/UI/钩子/关键词/统计生成脚本'),
 'installed_compare.py': ('replay', '已安装树 md5 清单 vs amr 对比脚本'),
 'probe_tree.sh': ('recorded', '设备只读探针脚本（安装树/数据计数/md5）'),
 'probe_logs.sh': ('recorded', '设备只读探针脚本（maps/日志命中）'),
 'make_manifest.py': ('replay', 'manifest 生成脚本'),
}
order = ['atom_tables.json', 'depgraph.json', 'elf_report.json', 'elf_installed_summary.json', 'so_strings.txt',
         'so_endpoints.json', 'app_audit.txt', 'img_audit.json', 'ui_strings.json', 'hook_matrix.json',
         'kw_matrix.txt', 'stats.json', 'device_probe.txt', 'runtime_logs.txt', 'installed_compare.txt', 'README.md']
files = sorted(f for f in os.listdir(d) if f != 'manifest.json' and os.path.isfile(os.path.join(d, f)) and f != 'raw')
files = [f for f in order if f in files] + [f for f in files if f not in order]
entries = []
for i, f in enumerate(files, 1):
    b = open(os.path.join(d, f), 'rb').read()
    h = hashlib.sha256(b).hexdigest()
    mode, ds = desc.get(f, ('replay', '复现脚本'))
    entries.append({'alias': 'L5-18#%d' % i, 'eid': 'E-' + h[:12], 'file': f, 'bytes': len(b), 'sha256': h,
                    'tier': 'Tier 1', 'mode': mode, 'desc': ds})
m = {'bucket': 'L5-18', 'title': 'AI拍照', 'rubric': 'A', 'snapshot': 'SNAP-2026-12-15', 'generated': '2026-12-16',
     'source': {'appid': '8001699004677776', 'preset_amr': 'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001699004677776.amr (server unpack tree, read-only)',
                'installed_tree': '/userdisk/secondary/miniapp/data/mini_app/pkg/8001699004677776 (a/ + data/, read-only probe)'},
     'redaction': ['凭据值仅留前 2 位 + ****（cut.js.bin keyId/secretKey）', '已剔除 /data1 构建路径、RPATH 与本机绝对路径',
                   '无完整设备 SN（日志中 MEB0... 已掩码）', 'data/ 只记计数与字节数，不收录图片文件名/内容'],
     'entries': entries}
json.dump(m, open(os.path.join(d, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries', len(entries))
for e in entries: print(e['alias'], e['eid'], e['file'], e['bytes'])
