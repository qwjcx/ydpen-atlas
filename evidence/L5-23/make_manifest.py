#!/usr/bin/env python3
"""L5-23 evidence manifest 生成器：E 编号 = sha256[:12]，路径为同目录相对名（__file__）。"""
import os, json, hashlib
D = os.path.dirname(os.path.abspath(__file__))
order = [
 ('zip_inspect.txt','replay','amr 容器/manifest/cert 原始检查输出（222 成员、cert 220/220、2 个 .so 摘要）'),
 ('inspect_amr.py','replay','amr 容器与 manifest/cert 检查脚本（zipfile 只读，不落盘成员）'),
 ('analyze_app.py','replay','静态解剖脚本：QuickJS atom 表、require 图、pages、钩子、宽字符串、资源对账、关键词矩阵（凭据样式已掩码）'),
 ('atom_tables.json','replay','30 个 js.bin 的 QuickJS atom 表（7,792 atom；UTF-16 宽 atom 171/去重 104；凭据样式置 [REDACTED-CRED]）'),
 ('depgraph.json','replay','依赖图：30 节点 / 107 条 ./X.js 边 / 0 悬空 / 10 个入度 0 根'),
 ('pages.json','replay','app.js.bin pages 表 7 项与入口模块映射'),
 ('stats.json','replay','汇总计数与哈希（7,792 atom、171 宽、57 .vue 源文件、49 scopeId）'),
 ('hook_matrix.json','replay','36 个生命周期/选项键→模块矩阵'),
 ('ui_strings.json','replay','171 条 UTF-16LE 宽 atom（去重 104）按模块与去重表'),
 ('img_audit.json','replay','181 images + 7 assets 与 atom 引用对账（173 图片被引用、8 未引用、0 缺失）'),
 ('kw_matrix.txt','replay','75 个关键词→模块矩阵'),
 ('elf_analyze.py','replay','纯 Python ELF64 解析器 + Itanium 符号拆分 + 字符串筛选脚本（不导出 RPATH 值/构建路径）'),
 ('elf_summary.json','replay','两个 .so 的 ELF 元数据、NEEDED、dynsym 计数、URL/路径/桥提示与导入名'),
 ('so_symbol_tables.json','replay','导出符号按类全表：JSChineseArticleProxy 34 成员分类（15 sync/2 async/17 内部）+ 业务类方法表'),
 ('so_strings_libbusiness_chinese_article.txt','replay','libbusiness 字符串筛选：5 host、8 端点、错误/字段关键词（凭据与构建路径已去）'),
 ('so_strings_libjsapi_chinese_article.txt','replay','libjsapi 字符串筛选：模块名 ChineseArticle、JSChineseArticleProxy 方法与桥提示（已去构建路径）'),
 ('device_probe.sh','replay','笔只读探针脚本 1（ssh stdin；不写设备、不读用户正文）'),
 ('device_probe.txt','recorded','设备只读探针 1 输出：b/ 222 文件、安装态 .so 改名与哈希、jsapi_dump、maps（2026-12-16）'),
 ('device_probe2.sh','replay','笔只读探针脚本 2（manifest md5、数据目录仅计数、maps 计数）'),
 ('device_probe2.txt','recorded','设备只读探针 2 输出：manifest md5 与预设一致、data/ 2 空目录、miniapp maps chinese_article=0'),
 ('fetch_amr.sh','replay','amr 复取脚本（参数化源路径，不硬编码主机/本机路径，校验 sha256）'),
 ('README.md','replay','方法、复现命令、产物表、关键结论、限制与脱敏说明'),
 ('make_manifest.py','replay','生成本 manifest（E 编号 = sha256[:12]，路径取 __file__ 同目录相对名）'),
]
files = {f for f in os.listdir(D) if f != 'manifest.json' and os.path.isfile(os.path.join(D, f))}
entries = []; i = 1
for file, mode, desc in order:
    if file not in files:
        print('MISSING', file); continue
    b = open(os.path.join(D, file), 'rb').read()
    sha = hashlib.sha256(b).hexdigest()
    entries.append({'alias': 'L5-23#%d' % i, 'eid': 'E-' + sha[:12], 'file': file, 'bytes': len(b),
                    'sha256': sha, 'tier': 'Tier 1', 'mode': mode, 'desc': desc})
    i += 1; files.discard(file)
for file in sorted(files):
    b = open(os.path.join(D, file), 'rb').read()
    sha = hashlib.sha256(b).hexdigest()
    entries.append({'alias': 'L5-23#%d' % i, 'eid': 'E-' + sha[:12], 'file': file, 'bytes': len(b),
                    'sha256': sha, 'tier': 'Tier 1', 'mode': 'replay', 'desc': '派生证据文件'})
    i += 1
man = {'bucket': 'L5-23', 'title': '语文写作', 'rubric': 'A', 'snapshot': 'SNAP-2026-12-15', 'generated': '2026-12-16',
 'source': {'appid': '8001733817189797', 'app_name': '语文写作', 'version': '2.8.10',
  'preset_amr': 'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001733817189797.amr',
  'amr_sha256': 'd4a27b1bce3bdae376cc8faaf3238fa21c3bf7b0934ae5a99e7869810809a7e2', 'amr_bytes': 7254866,
  'unpacked_dir_hint': 'Tier 0 原件仅在私有 vault_evidence_raw/L5-23/raw；本目录不含 amr 成员/so/图片原件',
  'device_installed': '/userdisk/secondary/miniapp/data/mini_app/pkg/8001733817189797/b/ (v2.8.10, readonly probe)'},
 'redaction': ['JS atom：24+ hex / 20+ 混合字母数字掩码；含 @ 的 8-32 位凭据样式字面量置 [REDACTED-CRED]（index-763c07dc 1 处）',
  '.so：不导出 RPATH/RUNPATH 值；不导出含构建路径字符串；dictpen_keyid 邻近凭据字面量置 [REDACTED-CRED]',
  '设备探针：不输出 SN/用户正文/密钥；无本机绝对路径；设备地址在文档中以 <pen-ip> 指代',
  'manifest 路径均为本目录相对名（__file__）'],
 'entries': entries}
open(os.path.join(D, 'manifest.json'), 'w', encoding='utf-8').write(json.dumps(man, ensure_ascii=False, indent=1))
print('entries', len(entries))
for e in entries: print(e['alias'], e['eid'], e['file'], e['bytes'])
