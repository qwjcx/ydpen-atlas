#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build evidence/L5-29/manifest.json (E-<sha256[:12]>, alias L5-29#n).
All paths relative to this script's directory (__dirname)."""
import os, json, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = [
 ('app_audit.json','replay','包/ZIP/manifest/cert/成员/资源/atom 审计（158 成员；cert 156/156 一致；PNG 149/149 被引用）'),
 ('depgraph.json','replay','require 依赖图：6 节点 / 4 边 / 4 根 / 0 悬空'),
 ('pages.json','replay','3 条页面路由与入口模块、每页 hooks/vue 原子/内联源文件/scope id、17 主题、8 主题图标映射'),
 ('hooks.json','replay','生命周期钩子与框架命令/Vue 钩子 → 模块矩阵'),
 ('bridge.json','replay','native JSAPI article/Article 11 方法 + 10 信号 ↔ JS atom 调用点；getter、camera、nav、日志事件、业务类表'),
 ('ui_strings.json','replay','6 模块宽字符 atom（83 条）'),
 ('stats.json','replay','关键计数汇总（amr/zip/js/atom/边/页/cert/资源/so/JSAPI/端点）'),
 ('atom_tables.json','replay','6 个 js.bin 的 QuickJS atom 表（3451 atom；宽 83；无凭据 atom）'),
 ('elf_report.json','replay','两个 .so 的 ELF64 解析：头/section/DT_NEEDED/DT_SONAME/dynsym 全表/类族/JSAPI 表（RPATH 值已剔除）'),
 ('so_strings.txt','replay','两个 .so 的脱敏可读串（仅业务相关；凭据与构建路径已剔除）'),
 ('so_endpoints.json','replay','端点主机/路径、参数键、字段名（key=***/keyid=***）'),
 ('device_probe.txt','recorded','设备只读探针输出（recorded 2026-12-16T02:00:45Z；已省 host/user/key，无 SN）'),
 ('README.md','replay','证据包说明（原料/复现/输出/脱敏/边界）'),
 ('fetch_amr.sh','replay','只读取回预设 amr 并解包到私有 vault raw 的脚本（host/port/key 用环境变量）'),
 ('parse_atoms.py','replay','QuickJS atom 表解析脚本'),
 ('analyze_app.py','replay','包审计/依赖图/页面/钩子/桥/UI 串/统计脚本'),
 ('elf_scan.py','replay','ELF 解析 + 字符串脱敏 + 端点/字段抽取脚本'),
 ('device_probe.sh','recorded','设备只读探针脚本（on-device，仅 ls/find/md5sum/stat/grep/pidof）'),
 ('make_manifest.py','replay','本 manifest 生成脚本'),
]

def sha256(p):
    h = hashlib.sha256()
    with open(p,'rb') as f:
        for c in iter(lambda: f.read(1<<20), b''): h.update(c)
    return h.hexdigest()

entries = []
for i, (fn, mode, desc) in enumerate(ORDER, 1):
    p = os.path.join(HERE, fn)
    h = sha256(p)
    entries.append({'alias': 'L5-29#%d' % i, 'eid': 'E-' + h[:12], 'file': fn, 'bytes': os.path.getsize(p),
                    'sha256': h, 'tier': 'Tier 1', 'mode': mode, 'desc': desc})

manifest = {
 'bucket': 'L5-29', 'title': '英语写作', 'rubric': 'A', 'snapshot': 'SNAP-2026-12-15', 'generated': '2026-12-16',
 'source': {'appid': '8080212680903142', 'app_name': '英语写作', 'version': '2.8.10',
            'preset_amr': 'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080212680903142.amr',
            'amr_sha256': '27476935f40726c23cc4b66e880fbd850f7fcc362ae1184720075b18c55accff', 'amr_bytes': 4856735,
            'raw_vault': 'vault_evidence_raw/L5-29/raw (Tier 0, not in repo)',
            'device_installed': 'installed tree /userdisk/secondary/miniapp/data/mini_app/pkg/8080212680903142/a/ (v2.8.10, read-only probe)'},
 'redaction': ['构建路径行与 RPATH/RUNPATH 值已剔除；脚本与输出无本机绝对路径，路径均相对 __dirname 或环境变量',
               '凭据样字面量仅记长度（libbusiness_article.so 3 个：31/32/16 字节；libjsapi_article.so 1 个：16 字节），值不写入任何文件',
               'so_endpoints.json 参数值掩码为 key=*** / keyid=***',
               '无完整设备 SN；无内网 IP；设备 data/ 只记 0 文件与字节数，不收录用户内容',
               '本目录不含 .amr / .js.bin / .so / 图片等 Tier 0 原始二进制（在仓库外 vault）'],
 'entries': entries,
}
json.dump(manifest, open(os.path.join(HERE,'manifest.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries', len(entries))
for e in entries: print(e['alias'], e['eid'], e['file'], e['bytes'])
