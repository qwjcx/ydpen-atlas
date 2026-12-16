#!/usr/bin/env python3
"""Build evidence/L5-33/manifest.json (E-id = sha256[:12]; paths repo-relative)."""
import os, json, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
BUCKET = 'L5-33'

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

SPEC = [
 ('app_audit.txt', 'Tier 1', 'replay', 'manifest/cert/文件清单对账：43 文件、cert 42/42 一致（12 js.bin + 28 png + 2 so）、manifest 5729 B、逐文件 sha256/md5'),
 ('atom_tables.json', 'Tier 1', 'replay', '12 个 *.js.bin 的 QuickJS atom 表（1714 atom，宽字符 6 条；共享 ui 源路径前缀归一为 <src>/ui/）'),
 ('depgraph.json', 'Tier 1', 'replay', 'require 依赖图：12 节点 / 13 条唯一边 / 0 悬空；入度出度与 4 个入度 0 根'),
 ('pages.json', 'Tier 1', 'replay', 'app.js.bin pages/services/themes 配置区：2 条页面路由、1 条 services（spell）、20 个 theme-*'),
 ('hooks.json', 'Tier 1', 'replay', '生命周期/渲染钩子 atom 分布、13 个 data-v-* scope id、14 个 .vue 源标记、24 个 theme-* atom'),
 ('ui_strings.json', 'Tier 1', 'replay', '宽字符 atom：6 条（均 app.js.bin，内嵌 i18n cn/en 文案），去重 6'),
 ('img_audit.json', 'Tier 1', 'replay', '28 张 png 引用审计：28 被引用、缺失 0、未引用 0、按模块分布'),
 ('kw_matrix.txt', 'Tier 1', 'replay', '关键词矩阵（JSAPI/服务/生命周期/渲染/拼读令牌等 96 个探针词）'),
 ('api_candidates.json', 'Tier 1', 'replay', 'URL/路径/域名/scheme/proxy-like 候选（JS 包内仅 1 条 vue-i18n 文档链接；scheme=falcon://…/spell；无 http 端点）'),
 ('jsapi_usage.json', 'Tier 1', 'replay', '按模块抽取的 get*Manager、$service_proxy 上下文、事件 Token、nav、以及 spellManager/services spell 的完整 atom 序列'),
 ('cross_app_ids.json', 'Tier 1', 'replay', 'Constant 模块内嵌 87 个 16 位 appid→name 结构化注册表对（id 后紧邻 name atom）'),
 ('stats.json', 'Tier 1', 'replay', '本桶统计汇总（文件/atom/宽字符/依赖/页面/cert/图片/so/主题等计数与逐模块表）'),
 ('elf_report.json', 'Tier 1', 'replay', '两个 .so 的 ELF64 解析全表：ELF 头、section、DT_NEEDED、dynsym、导出全表、导入表、按类分组（RPATH 值不落盘）'),
 ('so_api.json', 'Tier 1', 'replay', '两个 .so 的 API 摘要：符号计数、mangled 类/方法分组、导入表、DT_NEEDED'),
 ('elf_summary.txt', 'Tier 1', 'replay', '两个 .so 的可读 ELF 摘要（含导出全表逐行）'),
 ('device_lib_diff.json', 'Tier 1', 'recorded', '预设 .so 与笔上已装 .so 对比：改名 _43411663 后缀、哈希/体积不同；符号集/导入/分组一致；libjsapi DT_NEEDED 指向改名后的 business 库'),
 ('so_strings_filtered.txt', 'Tier 1', 'replay', '两个 .so 的过滤字符串（API/特性令牌：spell、haveSpell、spellFinished、richContentChanged、pinyin、localsound/phonic、dictpen-pinyin-word-dict.dat、SSML 模板等；已剔除构建路径与 mangled 噪声）'),
 ('device_probe.txt', 'Tier 1', 'recorded', '笔上只读探针 1（2026-12-16）：pkg 父目录 38 app、槽位 b/、43 文件/28 图/2 so、关键文件 md5、ps 与 /proc/260/maps 命中 0'),
 ('device_probe2.txt', 'Tier 1', 'recorded', '笔上只读探针 2：12 个 js.bin 与 28 图 md5 全列、manifest md5/大小、libs 列表与 sha256、images 合并 md5'),
 ('device_probe.sh', 'Tier 1', 'replay', '设备只读探针脚本 1（经 stdin 交 sh -s 执行，只读）'),
 ('device_probe2.sh', 'Tier 1', 'replay', '设备只读探针脚本 2（只读）'),
 ('analyze_app.py', 'Tier 1', 'replay', '静态解剖脚本（输入：解包目录；输出：atom/依赖/页面/钩子/图片/关键字/端点/统计）'),
 ('extract_api.py', 'Tier 1', 'replay', 'JSAPI/服务代理/事件令牌/appid 注册表抽取脚本（输入：atom_tables.json）'),
 ('elf_dump.py', 'Tier 1', 'replay', '纯标准库 ELF64 解析脚本（输入：含 .so 的目录；输出：elf_report.json、so_api.json、elf_summary.txt）'),
 ('compare_installed.py', 'Tier 1', 'replay', '预设/已装 .so 的 ELF 报告对比脚本（输出 device_lib_diff.json）'),
 ('so_strings.py', 'Tier 1', 'replay', 'so 字符串过滤抽取脚本（剔除构建路径/mangled，仅保留 API/特性令牌）'),
 ('unpack_amr.py', 'Tier 1', 'replay', '预设 .amr（ZIP）解包脚本（Tier 0 落仓库外 scratch，不入库）'),
 ('README.md', 'Tier 1', 'replay', '证据包说明：原料、复现步骤、关键结论、脱敏与边界'),
 ('make_manifest.py', 'Tier 1', 'replay', '本 manifest 生成脚本（E 编号 = sha256[:12]）'),
]
entries = []
for i, (fn, tier, mode, desc) in enumerate(SPEC, 1):
    p = os.path.join(HERE, fn)
    sh = sha256(p)
    entries.append({
        'alias': 'L5-33#%d' % i,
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
    'title': '拼读',
    'rubric': 'A',
    'snapshot': 'SNAP-2026-12-15',
    'generated': '2026-12-16',
    'appid': '8080262605498742',
    'version': '2.8.10',
    'source': {
        'preset_amr': 'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080262605498742.amr',
        'preset_amr_sha256': '58d2e62b1f20438db1706aad767160fb64d3e2fb2f3eea7a2f5e2f26b828c951',
        'preset_amr_bytes': 812742,
        'unpacked_scratch_only': True,
        'device_installed_slot': '/userdisk/secondary/miniapp/data/mini_app/pkg/8080262605498742/b/',
        'device_manifest_md5': '6d62e47a011347588070bfcb15f29daa',
        'device_libs': ['libs/libbusiness_spell_43411663.so', 'libs/libjsapi_spell_43411663.so'],
    },
    'redaction': [
        'credential-like atom 按模式掩码（长度>=24 十六进制 / 长度>=20 混合字母数字）',
        '共享组件构建路径前缀归一为 <src>/ui/...；.so 的 RPATH/RUNPATH 值不落盘（只记存在性）',
        '无完整设备 SN、无密钥/私钥、无本机绝对路径、无内网 IP；无原始 .amr、解包树或 .so 二进制入库',
    ],
    'entries': entries,
}
out = os.path.join(HERE, 'manifest.json')
json.dump(manifest, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries=%d manifest=%s' % (len(entries), os.path.getsize(out)))
for e in entries:
    print(e['alias'], e['eid'], e['file'], e['bytes'])
