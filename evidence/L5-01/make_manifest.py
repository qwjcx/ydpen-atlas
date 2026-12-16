# -*- coding: utf-8 -*-
"""Build evidence/L5-01/manifest.json: E-<sha256[:12]> -> file -> bytes -> desc."""
import os, json, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))

ENTRIES = [
    ('atom_tables.json', 'Tier 1', 'replay', '119 个 js.bin 的 QuickJS atom 表（27773 atom，宽字符 429；含 table_end）'),
    ('depgraph.json', 'Tier 1', 'replay', 'require 依赖图：119 节点 / 755 边 / 24 根 / 0 悬空'),
    ('elf_report.json', 'Tier 1', 'replay', '两个 .so 的 ELF64 全量解析：头/section/DT_NEEDED/dynsym 全表/JS*Proxy 类成员'),
    ('app_audit.txt', 'Tier 1', 'replay', 'manifest/cert/已安装树逐文件 size+md5 对账'),
    ('so_endpoints.json', 'Tier 1', 'replay', 'libbusiness/libjsapi 字符串提取：URL、/music/yun API 路径、websocket 串、协议键（已去构建路径）'),
    ('kw_matrix.txt', 'Tier 1', 'replay', '关键词 -> JS 模块命中矩阵'),
    ('ui_strings.json', 'Tier 1', 'replay', '52 模块宽字符 UI 文案 429 条'),
    ('img_audit.json', 'Tier 1', 'replay', 'png 引用对账：242 被引用 / 273 盘上 / 31 未静态引用'),
    ('stats.json', 'Tier 1', 'replay', '本桶计数汇总'),
    ('device_probe.txt', 'Tier 1', 'recorded', '设备只读探针：安装树/data 计数/进程映射/日志命中（已脱敏）'),
    ('runtime_logs.txt', 'Tier 1', 'recorded', '设备既有日志脱敏摘录（2026-12-14 cloudmusic 播放链）'),
    ('README.md', 'Tier 1', 'replay', '方法、复现步骤、口径与保密边界'),
    ('parse_atoms.py', 'Tier 1', 'replay', '脚本：解析 js.bin atom 表'),
    ('build_depgraph.py', 'Tier 1', 'replay', '脚本：重建 require 图'),
    ('build_evidence.py', 'Tier 1', 'replay', '脚本：manifest/cert 对账 + ELF + 端点 + 关键词 + stats'),
    ('elf_scan.py', 'Tier 1', 'replay', '脚本：ELF64 解析器（dynsym/NEEDED/RUNPATH）'),
    ('img_audit.py', 'Tier 1', 'replay', '脚本：图片引用对账'),
    ('make_manifest.py', 'Tier 1', 'replay', '脚本：生成本 manifest'),
    ('fetch_a.sh', 'Tier 1', 'replay', '脚本：设备只读 tar|base64 取 a/ 树到 raw/a'),
    ('probe_tree.sh', 'Tier 1', 'replay', '脚本：设备只读安装树探针'),
    ('probe_live.sh', 'Tier 1', 'replay', '脚本：设备只读进程/日志/路径探针'),
]

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

def main():
    entries = []
    for i, (fn, tier, mode, desc) in enumerate(ENTRIES, 1):
        p = os.path.join(HERE, fn)
        h = sha256(p)
        entries.append({
            'alias': 'L5-01#%d' % i,
            'eid': 'E-' + h[:12],
            'file': fn,
            'bytes': os.path.getsize(p),
            'sha256': h,
            'tier': tier,
            'mode': mode,
            'desc': desc,
        })
    mf = {
        'bucket': 'L5-01',
        'title': '网易云音乐',
        'rubric': 'A',
        'snapshot': 'SNAP-2026-12-15',
        'generated': '2026-12-16',
        'source': {
            'appid': '8001649731775833',
            'installed_tree': '/userdisk/secondary/miniapp/data/mini_app/pkg/8001649731775833/a (project-relative: raw/a after fetch_a.sh)',
            'preset_amr': 'absent from rootfs_x 39 preset .amr (L4-06 §7.1)',
        },
        'redaction': [
            '无完整 SN / 无设备 IP / 无本机绝对路径',
            '.so 内构建路径与源码路径已剔除',
            'device_probe/runtime_logs 已去除主机名与用户标识（media_id_key 等）',
            'data/ 只记计数与结构，不收录用户内容文件名与内容',
        ],
        'entries': entries,
    }
    json.dump(mf, open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('entries', len(entries))
    for e in entries:
        print(e['alias'], e['eid'], e['file'], e['bytes'])

if __name__ == '__main__':
    main()
