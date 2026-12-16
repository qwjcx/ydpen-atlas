#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_manifest.py - build manifest.json for evidence/L5-15.
E-ID = E- + sha256[:12]; every non-manifest file in this directory is registered.
Usage: python3 make_manifest.py"""
import os, json, hashlib, sys
HERE = os.path.dirname(os.path.abspath(__file__))
# (file, description, mode) - curated order; formal outputs first, then scripts, then README.
ORDER = [
 ('final_stats.json', '汇总数字：amr/解包/manifest/cert/atom/依赖/页面/钩子/图片/常量/ELF（可复算）', 'replay'),
 ('zip_info.json', 'AMR ZIP 元数据与 396 个成员（name/size/csize/crc）', 'replay'),
 ('app_audit.txt', 'manifest/cert 逐条 size+md5 对账与文件/目录汇总输出', 'replay'),
 ('atom_tables.json', '79 个 js.bin 的 QuickJS atom 表（已脱敏；17241 atom / 457 宽 atom）', 'replay'),
 ('depgraph.json', 'JS 模块 require 依赖图：79 节点 / 410 边 / 30 根 / 悬空记录', 'replay'),
 ('pages.json', 'app.js.bin 顺序 atom 还原的 pages 表：29 项 path+name+entry', 'replay'),
 ('pages_table.json', '29 个页面入口富化：atom/宽/字节/出度/宽 atom 样本/主题页计数', 'replay'),
 ('hooks.json', '生命周期/选项/渲染钩子的精确 atom 命中：数量与模块清单', 'replay'),
 ('elf_report.json', '两个预设 .so 的 ELF64 全量解析（已脱敏 RPATH；dynsym/NEEDED/JSAPI/导入）', 'replay'),
 ('jsapi_table.json', 'JSDictationProxy 65 方法按符号签名分类（30 同步/8 异步/25 回调/2 内部）', 'replay'),
 ('jsapi_table.txt', 'JSDictationProxy 方法分类的可读文本', 'replay'),
 ('jsapi_atom_refs.json', '65 个 JSAPI 方法名与 JS atom 的精确匹配矩阵（32 个有命中）', 'replay'),
 ('so_strings.json', '.so 可打印字符串摘要：URL/路径/SQL/模块初始化/JSAPI 串（已脱敏）', 'replay'),
 ('so_strings.txt', '.so 字符串摘要的可读文本（已脱敏）', 'replay'),
 ('sql_audit.json', 'libbusiness_dictation.so 的 SQL 计数、动词分布、9 张表与 DDL 表名', 'replay'),
 ('images_audit.json', '图片文件与 atom 引用对账（images/ 160 全引用；td_images 仅目录前缀）', 'replay'),
 ('constant_audit.json', 'Constant 模块 87 个 appid->name 对、falcon:// 服务串、各模块 appid atom', 'replay'),
 ('device_probe.txt', '设备只读探针输出（recorded）：安装树/哈希/库名/进程 maps/数据库/日志检索', 'recorded'),
 ('device_so_compare.json', '预设 .so vs 设备安装 .so 对账：dynsym 名称集合相同、JSAPI 相同、名称/依赖/RPATH 差异', 'replay'),
 ('unpack_amr.py', '校验并解包 .amr，输出 ZIP 元数据（scratch 目录不入证据包）', 'replay'),
 ('app_audit.py', 'manifest/cert/文件统计审计脚本', 'replay'),
 ('atom_table.py', 'QuickJS 字节码 atom 表解析脚本', 'replay'),
 ('scrub_atoms.py', 'atom 凭据形态掩码脚本（窄规则）', 'replay'),
 ('depgraph.py', 'require 依赖图重建脚本', 'replay'),
 ('pages.py', 'app.js.bin pages 表还原脚本', 'replay'),
 ('pages_table.py', '页面入口富化脚本', 'replay'),
 ('hooks.py', '生命周期/选项钩子精确 atom 统计脚本', 'replay'),
 ('elf_dump.py', '纯标准库 ELF64 解析脚本', 'replay'),
 ('jsapi_table.py', 'JSAPI 方法签名分类脚本', 'replay'),
 ('jsapi_atom_refs.py', 'JSAPI 方法名↔JS atom 匹配脚本', 'replay'),
 ('so_strings.py', '.so 字符串摘录与脱敏脚本', 'replay'),
 ('sql_audit.py', 'SQL 语句/动词/表统计脚本', 'replay'),
 ('images_audit.py', '图片引用对账脚本', 'replay'),
 ('constant_audit.py', 'Constant appid 表与 falcon:// 服务串提取脚本', 'replay'),
 ('stats.py', '汇总统计脚本（生成 final_stats.json）', 'replay'),
 ('device_compare.py', '预设/设备 .so 对账脚本', 'replay'),
 ('scrub_evidence.py', '证据文本终检脱敏脚本（构建路径/本机路径/口令字面量）', 'replay'),
 ('probe_pen.sh', '设备只读探针脚本（经 ssh stdin 执行，不写设备）', 'recorded'),
 ('make_manifest.py', '本清单生成脚本（E-ID=sha256[:12]；注册全部文件）', 'replay'),
 ('README.md', '证据包说明：方法、复现命令、关键结论、脱敏与限制', 'replay'),
]
def sha(p):
    h = hashlib.sha256(); h.update(open(p,'rb').read()); return h.hexdigest()
entries = []
for i, (fn, desc, mode) in enumerate(ORDER, 1):
    p = os.path.join(HERE, fn)
    if not os.path.isfile(p): raise SystemExit('missing: ' + fn)
    h = sha(p)
    entries.append(dict(alias='L5-15#%d' % i, eid='E-' + h[:12], file=fn, bytes=os.path.getsize(p),
                        sha256=h, tier='Tier 1', mode=mode, desc=desc))
registered = set(x['file'] for x in entries) | {'manifest.json'}
on_disk = set(os.listdir(HERE))
extra = sorted(on_disk - registered)
if extra: raise SystemExit('unregistered files: ' + ', '.join(extra))
man = dict(
  bucket='L5-15', title='听写', rubric='A', snapshot='SNAP-2026-12-15', generated='2026-12-15',
  appid='8001679380845889', appName='听写', version='2.8.10',
  source=dict(amr='rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001679380845889.amr',
              amr_bytes=8527787,
              amr_sha256='dd86d5d0d1d99dc6bc62fdcd20db6f13e88889a981eba77385e349f3df852985',
              unpacked_file_count=396, unpacked_bytes=10930105,
              note='预设 .amr 解包到临时 scratch 目录后分析；原始二进制不进入公开证据包'),
  redaction=[
    '构建机 RPATH 绝对路径已替换为 <build-path>，不导出',
    'JS atom 中 1 处凭据形态字面量已掩码（case 743 of wordInput.js.bin）',
    '.so 字符串中 1 处疑似口令字面量已掩码',
    '无完整 SN、私钥、固件镜像；不写设备 LAN IP 与本机绝对路径'],
  entries=entries)
json.dump(man, open(os.path.join(HERE,'manifest.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('manifest entries', len(entries), 'files on disk', len(on_disk))
for e in entries: print(e['alias'], e['eid'], e['file'])
