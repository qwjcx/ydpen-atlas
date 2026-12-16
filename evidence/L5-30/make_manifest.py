#!/usr/bin/env python3
"""Build evidence/L5-30/manifest.json (E-id = sha256[:12]; paths repo-relative)."""
import os, json, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
BUCKET = 'L5-30'

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

SPEC = [
 ('atom_tables.json', 'Tier 1', 'replay', '20 个 *.js.bin 的 QuickJS atom 表（8814 atom，宽字符 129 条；构建路径前缀已归一为 <src>/）'),
 ('depgraph.json', 'Tier 1', 'replay', 'require 依赖图：20 节点 / 49 条边 / 0 悬空；含入度出度与 9 个根'),
 ('stats.json', 'Tier 1', 'replay', '本桶统计汇总（文件/atom/宽字符/依赖/页面/cert/图片/字符串计数）'),
 ('app_audit.txt', 'Tier 1', 'replay', 'manifest/cert/文件清单对账：394 文件、cert 393/393 一致、0 .so、逐文件 sha256/md5'),
 ('pages.json', 'Tier 1', 'replay', 'app.js.bin 的 8 个页面路由 + app.js.bin 页面配置区 atom 上下文'),
 ('ui_strings.json', 'Tier 1', 'replay', '宽字符 UI 串：129 条 / 去重 77 条，按模块分组'),
 ('hooks.json', 'Tier 1', 'replay', '生命周期/渲染钩子 atom 分布、96 个 data-v-* scope id、103 个 .vue 源标记'),
 ('kw_matrix.txt', 'Tier 1', 'replay', '关键词矩阵（JSAPI/网络/存储/导航/生命周期/渲染等 98 个探针词）'),
 ('img_audit.json', 'Tier 1', 'replay', '373 张图片引用审计（直接 atom 引用 362 + CSS url() 子串引用 11，缺失 0）'),
 ('api_candidates.json', 'Tier 1', 'replay', 'URL/路径/域名/proxy-like/$falcon 上下文候选'),
 ('jsapi_usage.json', 'Tier 1', 'replay', '按模块抽取的 $service_proxy 服务名、get*Manager、CAPT/storage/navTo/log 令牌'),
 ('cross_app_ids.json', 'Tier 1', 'replay', 'systemInfoManager 内嵌 88 个 16 位 appid 常量与相邻 name 候选（启发式，10 个已校验）'),
 ('device_probe.txt', 'Tier 1', 'recorded', '笔上只读探针：pkg 父目录 38 app、本 app 槽位 a/、ps 与 maps（本 app 命中 0）'),
 ('device_probe2.txt', 'Tier 1', 'recorded', '笔上只读探针 2：a/ 槽位 394 文件/373 图/0 .so、manifest 前 360 B、5 个关键文件 md5'),
 ('analyze_app.py', 'Tier 1', 'replay', '静态解剖脚本（输入：解包目录；输出：本目录 JSON/TXT）'),
 ('extract_api.py', 'Tier 1', 'replay', 'JSAPI/appid 抽取脚本（输入：evidence/L5-30；输出：jsapi_usage.json、cross_app_ids.json）'),
 ('unpack_amr.py', 'Tier 1', 'replay', '预设 .amr 解包脚本（Tier 0 落仓库外 scratch，不入库）'),
 ('device_probe.sh', 'Tier 1', 'replay', '设备只读探针脚本 1（经 stdin 交由 sh -s，只读）'),
 ('device_probe2.sh', 'Tier 1', 'replay', '设备只读探针脚本 2（只读）'),
 ('make_manifest.py', 'Tier 1', 'replay', '本 manifest 生成脚本（E 编号 = sha256[:12]）'),
 ('README.md', 'Tier 1', 'replay', '证据包说明：原料、脚本、关键结论、边界'),
]
entries = []
for i, (fn, tier, mode, desc) in enumerate(SPEC, 1):
    p = os.path.join(HERE, fn)
    sh = sha256(p)
    entries.append({
        'alias': 'L5-30#%d' % i,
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
    'title': '跟读',
    'rubric': 'A',
    'snapshot': 'SNAP-2026-12-15',
    'generated': '2026-12-15',
    'appid': '8080212693101341',
    'version': '2.8.10',
    'source': {
        'preset_amr': 'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080212693101341.amr',
        'preset_amr_sha256': '4152f9b0200bbe39eeef83ab64041157f966551d23a2cace496cfc66a6cbe96f',
        'preset_amr_bytes': 4588351,
        'unpacked_scratch_only': True,
        'device_installed_slot': '/userdisk/secondary/miniapp/data/mini_app/pkg/8080212693101341/a/',
        'device_manifest_md5': 'c90c95deac773cf2c0ac164af1470999',
    },
    'redaction': [
        'credential-like atom 按模式掩码（长度>=24 十六进制 / 长度>=20 混合字母数字）',
        '共享组件构建路径前缀归一为 <src>/，无本机绝对路径、无完整内网 IP',
        '无完整设备 SN、无密钥/私钥、无原始 .amr 或解包树入库',
    ],
    'entries': entries,
}
out = os.path.join(HERE, 'manifest.json')
json.dump(manifest, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries=%d manifest=%s' % (len(entries), os.path.getsize(out)))
for e in entries:
    print(e['alias'], e['eid'], e['file'], e['bytes'])
