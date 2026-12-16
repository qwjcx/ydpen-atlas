#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build evidence/L5-31/manifest.json (E-<sha256[:12]>, alias L5-31#n).
All paths relative to this script's directory (__dirname)."""
import os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = [
 ('app_audit.json','replay','包/ZIP/manifest/cert/成员/资源/atom 审计（257 成员；cert 256/256 一致；PNG 246/246 被引用；86 组 appid→名称表）'),
 ('depgraph.json','replay','require 依赖图：10 节点 / 20 边 / 3 根 / 0 悬空'),
 ('pages.json','replay','2 条页面路由与入口模块、每页 hooks/vue 原子/内联源文件/scope id、26 主题'),
 ('hooks.json','replay','生命周期钩子与框架命令/Vue 钩子 → 模块矩阵'),
 ('bridge.json','replay','JSAPI getter（13 核心类+3 应用 getter）、$service_proxy 14 服务、2 条 falcon:// 服务路由、32 事件回调名'),
 ('ui_strings.json','replay','4 个模块宽字符 atom（49 条）'),
 ('stats.json','replay','关键计数汇总（amr/zip/js/atom/边/页/cert/资源/主题/端点）'),
 ('atom_tables.json','replay','10 个 js.bin 的 QuickJS atom 表（3159 atom；宽 49；构建路径样 atom 已替换）'),
 ('installed_compare.json','replay','设备只读探针 vs 预设包对账（257 文件；10/10 js.bin md5 一致；manifest 一致；无 libs；data/ 空）'),
 ('device_probe.txt','recorded','设备只读探针输出（recorded 2026-12-16T04:18:50Z；已省 host/user/key，无 SN/IP）'),
 ('device_probe.sh','recorded','设备只读探针脚本（on-device，仅 ls/find/md5sum/stat/grep/pidof/du）'),
 ('README.md','replay','证据包说明（原料/复现/输出/脱敏/边界）'),
 ('fetch_amr.sh','replay','只读取回预设 amr 并解包到私有 vault raw 的脚本（host/port/key 用环境变量）'),
 ('parse_atoms.py','replay','QuickJS atom 表解析脚本（含构建路径样 atom 脱敏）'),
 ('analyze_app.py','replay','包审计/依赖图/页面/钩子/桥/UI 串/统计脚本'),
 ('compare_installed.py','replay','设备探针对账脚本'),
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
    entries.append({'alias': 'L5-31#%d' % i, 'eid': 'E-' + h[:12], 'file': fn, 'bytes': os.path.getsize(p),
                    'sha256': h, 'tier': 'Tier 1', 'mode': mode, 'desc': desc})
manifest = {
 'bucket': 'L5-31', 'title': '下拉菜单', 'rubric': 'A', 'snapshot': 'SNAP-2026-12-15', 'generated': '2026-12-16',
 'source': {'appid': '8080222501178405', 'app_name': '下拉菜单', 'internal_name': 'TopPanel / youdao-top-panel', 'version': '2.8.10',
            'preset_amr': 'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080222501178405.amr',
            'amr_sha256': '2c70e934b2cdbd265b9beaf0f262a6a1996dc6db30bec643c078005cf302c277', 'amr_bytes': 2851310,
            'raw_vault': 'vault_evidence_raw/L5-31/raw (Tier 0, not in repo)',
            'device_installed': 'installed tree /userdisk/secondary/miniapp/data/mini_app/pkg/8080222501178405/a/ (v2.8.10, read-only probe)'},
 'redaction': ['脚本与输出无本机绝对路径，路径均相对 __dirname 或环境变量',
               '构建路径样 atom（../../... 相对源码仓路径）已替换为 <redacted-src-path>/<basename>',
               '无凭据字面量：atom 扫描 0 个 key/secret/password 赋值或高熵 token；*Token 为订阅句柄变量名',
               '无完整设备 SN；无内网 IP；设备 data/ 只记 0 文件与字节数，不收录用户内容',
               '本目录不含 .amr / .js.bin / .so / 图片等 Tier 0 原始二进制（在仓库外 vault）；包内无 .so'],
 'entries': entries,
}
json.dump(manifest, open(os.path.join(HERE,'manifest.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries', len(entries))
for e in entries: print(e['alias'], e['eid'], e['file'], e['bytes'])