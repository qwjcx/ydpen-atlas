#!/usr/bin/env python3
"""Build evidence/L5-36/manifest.json (E-id = sha256[:12]; paths repo-relative)."""
import os, json, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
BUCKET = 'L5-36'

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

SPEC = [
    ('atom_tables.json', 'Tier 1', 'replay', '16 个 *.js.bin 的 QuickJS atom 表（7,428 atom；宽 atom 73 条；共享构建前缀归一为 <src>/）'),
    ('depgraph.json', 'Tier 1', 'replay', 'require 依赖图：16 节点 / 31 条去重边 / 0 悬空；3 个根、8 个叶，含入度出度'),
    ('app_audit.txt', 'Tier 1', 'replay', 'manifest/cert/盘上文件对账：1944 文件、cert 1943/1943 一致、0 失配；逐文件 sha256/md5'),
    ('pages.json', 'Tier 1', 'replay', 'app.js.bin 的 2 项 pages 表 + 页面配置区 atom + 47 个 .vue 源标记'),
    ('ui_strings.json', 'Tier 1', 'replay', '宽字符 UI 串 73 条 / 去重 59 条，按 9 个模块分组'),
    ('img_audit.json', 'Tier 1', 'replay', '1922 张 PNG 引用审计（1922 命中、0 缺失、0 未引用）与 3 个 MP3 引用'),
    ('stats.json', 'Tier 1', 'replay', '本桶统计汇总（文件/atom/图/页面/钩子/cert/资源/so）'),
    ('kw_matrix.txt', 'Tier 1', 'replay', '关键词矩阵（148 个探针词的模块命中）'),
    ('hooks.json', 'Tier 1', 'replay', '生命周期/渲染钩子分布、45 个 scope id、47 个 .vue 标记、25 个 theme-*'),
    ('api_candidates.json', 'Tier 1', 'replay', 'JS 侧 URL/斜杠 atom/falcon:///manager getter/88 个 16 位 appid 常量/设备路径'),
    ('elf_report.json', 'Tier 1', 'replay', 'libjsapi_verify.so 与 libbusiness_verify.so 的 ELF64 头/节/NEEDED/动态符号（含 c++filt 反修饰）'),
    ('jsapi_verify_table.json', 'Tier 1', 'replay', 'verify 模块 / JSVerifyProxy / YVerifyManager 系列 / 端点 / 字段与许可证副作用结构化表'),
    ('so_strings_filtered.txt', 'Tier 1', 'replay', '两个 .so 脱敏应用字符串（端点、字段、日志、模板；构建路径已删除）'),
    ('so_endpoint_context.json', 'Tier 1', 'replay', '端点 URL 与 verify atom 的 ±700B 字符串上下文（构建路径已替换）'),
    ('device_probe.txt', 'Tier 1', 'recorded', '设备只读探针：pkg 父目录 38、a/ 1944 文件、data 空、关键文件 md5、so 改名放大、maps 0 命中'),
    ('device_vs_preset.json', 'Tier 1', 'replay', '预设 vs 设备安装比对（manifest/js md5 一致；两 .so 改名放大 +143,816/+24,632 B）'),
    ('zip_inspect.json', 'Tier 1', 'replay', '.amr ZIP 容器检查（1944 成员、压缩法全 8、无重复、无 ZIP64、testzip 无坏成员）'),
    ('analyze_app.py', 'Tier 1', 'replay', '应用静态解剖脚本（输入解包目录；输出本目录 JSON/TXT）'),
    ('analyze_elf.py', 'Tier 1', 'replay', 'ELF64 解析脚本（节表/动态符号/NEEDED，输出 elf_jsapi/elf_business）'),
    ('extract_strings.py', 'Tier 1', 'replay', '可打印字符串抽取脚本（偏移+字符串 JSON）'),
    ('build_native_reports.py', 'Tier 1', 'replay', '原生库报告脚本（合并 ELF/反修饰、脱敏字符串、上下文、JSAPI 表）'),
    ('make_comparison.py', 'Tier 1', 'replay', '预设与设备安装对比脚本（解析 device_probe.txt，输出 device_vs_preset.json）'),
    ('unpack_amr.py', 'Tier 1', 'replay', '.amr ZIP 检查与解包脚本（Tier 0 落私有 vault，不入库）'),
    ('device_probe.sh', 'Tier 1', 'replay', '设备只读探针脚本（经 stdin 交 sh -s）'),
    ('make_manifest.py', 'Tier 1', 'replay', '本 manifest 生成脚本（E 编号 = sha256[:12]）'),
    ('README.md', 'Tier 1', 'replay', '证据包说明：原料、复现、关键结论、脱敏与限制'),
]
entries = []
for i, (fn, tier, mode, desc) in enumerate(SPEC, 1):
    p = os.path.join(HERE, fn)
    sh = sha256(p)
    entries.append({
        'alias': 'L5-36#%d' % i,
        'eid': 'E-' + sh[:12],
        'file': 'evidence/%s/%s' % (BUCKET, fn),
        'bytes': os.path.getsize(p),
        'sha256': sh,
        'tier': tier,
        'mode': mode,
        'desc': desc,
    })
manifest = {
    'bucket': BUCKET,
    'title': '验证引导',
    'rubric': 'A',
    'snapshot': 'SNAP-2026-12-15',
    'generated': '2026-12-15',
    'appid': '8080282888534774',
    'version': '2.8.10',
    'source': {
        'preset_amr': 'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080282888534774.amr',
        'preset_amr_sha256': 'a8baa1be6c45e9aa25c30060dbb0352f03881b66b8209393752ecefb67a2f200',
        'preset_amr_bytes': 146497875,
        'unpacked_scratch_only': True,
        'device_installed_slot': '/userdisk/secondary/miniapp/data/mini_app/pkg/8080282888534774/a/',
        'device_manifest_md5': 'ebf750ce496538f78260cae1b135c9ef',
    },
    'redaction': [
        '共享组件构建路径前缀归一为 <src>/；.so 的 build/RPATH 路径行删除并替换为 <build-path-redacted>',
        'credential-like atom 按模式掩码（>=24 十六进制 / >=20 混合字母数字）；.so 字符串中未发现硬编码密钥',
        '无本机绝对路径/盘符、无完整设备 SN、无 SSH 密钥、无内网 IP、无原始 .amr 或解包树入库',
    ],
    'entries': entries,
}
json.dump(manifest, open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries=%d manifest=%d' % (len(entries), os.path.getsize(os.path.join(HERE, 'manifest.json'))))
for e in entries:
    print(e['alias'], e['eid'], e['file'], e['bytes'])
