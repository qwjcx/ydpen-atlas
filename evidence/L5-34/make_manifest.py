#!/usr/bin/env python3
"""Build evidence/L5-34/manifest.json (E id = sha256[:12], paths repo-relative)."""
import os, json, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
BUCKET = 'L5-34'

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

SPEC = [
 ('atom_tables.json', 'Tier 1', 'replay', '162 个 *.js.bin 的 QuickJS atom 表（30615 atom，宽字符 942；构建路径/凭据样长串已脱敏）'),
 ('stats.json', 'Tier 1', 'replay', '统计汇总：490 文件/10562330 B、162 js.bin、30615 atom、991 边、81 根、79 页面、2 .so、324 图'),
 ('app_audit.txt', 'Tier 1', 'replay', 'manifest/cert/文件清单对账：488 cert 全匹配；盘上多 manifest.json 与 app_icon.png；非图片文件逐项 sha256/md5'),
 ('depgraph.json', 'Tier 1', 'replay', 'require 依赖图：162 节点 / 991 边 / 0 悬空 / 81 个入度 0 根；含入度出度 Top'),
 ('pages.json', 'Tier 1', 'replay', 'app.js.bin 的 79 个页面路由（路径 + name atom）与编译模块候选'),
 ('ui_strings.json', 'Tier 1', 'replay', '宽字符 UI 串：942 条 / 去重 689 条，按模块分组'),
 ('hooks.json', 'Tier 1', 'replay', '生命周期/渲染钩子分布、162 个 scope id、220 个 .vue 标记、28 个 theme、22 个 Apollo 命名模块'),
 ('kw_matrix.txt', 'Tier 1', 'replay', '关键词矩阵（ADB/亮度/Wi-Fi/管理器/JSAPI/生命周期/测试开关等）'),
 ('img_audit.json', 'Tier 1', 'replay', '324 张图片引用审计：直接引用 279、拼接候选 38、剩余 7；缺失 0'),
 ('api_candidates.json', 'Tier 1', 'replay', 'falcon 路由、$service_proxy 上下文、21 个 get*Manager、89 个 appid 字面量、测试 URL 开关、关键 token 上下文'),
 ('jsapi_usage.json', 'Tier 1', 'replay', 'JSAPI 方法名原子与 L4-01/L4-02/native 表求交：22 类 186 命中（160 强）；含 ADB/亮度/Wi-Fi 专项'),
 ('cross_app_ids.json', 'Tier 1', 'replay', '89 个 16 位 appid 字面量；8 个经清单/路由/coverage 校验的名字；其余仅邻接启发式'),
 ('elf_audit.json', 'Tier 1', 'replay', '两 .so ELF 元数据/DT_NEEDED/dynsym 统计/导入分组/自定义导出；含已装 libjsapi 对照(符号集相同)'),
 ('native_jsapi.json', 'Tier 1', 'replay', 'libjsapi_settings.so 的 JSSettingsProxy 44 方法全表；已装同内容符号集'),
 ('native_exports.tsv', 'Tier 1', 'replay', '两 .so 全部 defined dynsym 1301 行（lib/bind/type/shndx/value/size/class/method/symbol）'),
 ('native_imports.tsv', 'Tier 1', 'replay', '两 .so 全部 undefined dynsym 335 行（lib/bind/type/top_group/class/method/symbol）'),
 ('endpoints.json', 'Tier 1', 'replay', 'native rodata 中的 URL/配置路径（5 个 native URL + 1 个 JS 文档链接）；91 个 JS 测试 URL 开关；无构建路径'),
 ('device_probe.txt', 'Tier 1', 'recorded', '笔上只读探针 1：槽位 a/、manifest 2.8.11、490 文件/162 js.bin/2 .so、关键文件 md5、miniapp pid 260'),
 ('device_probe2.txt', 'Tier 1', 'recorded', '笔上只读探针 2：maps 中两 .so 已装载、data/database 列表、已装树 490 文件 md5 清单'),
 ('device_diff.json', 'Tier 1', 'replay', '预设 2.8.10 vs 已装 2.8.11 对账：486 同 md5；2 改（app.js.bin、manifest.json）；2 .so 改名且字节不同'),
 ('unpack_amr.py', 'Tier 1', 'replay', '预设 .amr 解包脚本（raw 落仓库外 scratch，不入库）'),
 ('analyze_app.py', 'Tier 1', 'replay', '静态解剖脚本（输入解包目录；输出 app_audit/stats/atom_tables/depgraph/pages/ui/hooks/img/kw/api）'),
 ('analyze_elf.py', 'Tier 1', 'replay', '原生库审计脚本（输入 .so 目录与可选已装 libjsapi；输出 elf/native/endpoints）'),
 ('extract_api.py', 'Tier 1', 'replay', 'JSAPI 使用与 appid 交叉表抽取（输入本目录产物 + L4-01/L4-02 表）'),
 ('compare_installed.py', 'Tier 1', 'replay', '已装树 md5 清单与预设解包树对比脚本（输出 device_diff.json）'),
 ('device_probe.sh', 'Tier 1', 'replay', '笔上只读探针脚本 1（经 stdin 交 sh -s）'),
 ('device_probe2.sh', 'Tier 1', 'replay', '笔上只读探针脚本 2（maps/已装 md5 清单，只读）'),
 ('make_manifest.py', 'Tier 1', 'replay', '本 manifest 生成脚本（E 编号 = sha256[:12]）'),
 ('README.md', 'Tier 1', 'replay', '证据包说明：原料、脚本、关键结论、边界'),
]
entries = []
for i, (fn, tier, mode, desc) in enumerate(SPEC, 1):
    p = os.path.join(HERE, fn)
    sh = sha256(p)
    entries.append({'alias': 'L5-34#%d' % i, 'eid': 'E-' + sh[:12], 'file': 'evidence/%s/%s' % (BUCKET, fn),
                    'bytes': os.path.getsize(p), 'sha256': sh, 'tier': tier, 'mode': mode, 'desc': desc})
manifest = {
    'bucket': BUCKET, 'title': '设置', 'rubric': 'A', 'snapshot': 'SNAP-2026-12-15', 'generated': '2026-12-15',
    'appid': '8080272425914438', 'version': '2.8.10',
    'source': {
        'preset_amr': 'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080272425914438.amr',
        'preset_amr_sha256': 'ab0e94fe8b8d682edad7b2a9d19e1496361f459c473cc96a147707c689d024a8',
        'preset_amr_bytes': 7309909, 'preset_zip_members': 490, 'preset_version': '2.8.10',
        'unpacked_scratch_only': True, 'unpacked_files': 490, 'unpacked_bytes': 10562330,
        'installed_version_from_probe': '2.8.11',
        'installed_slot': '/userdisk/secondary/miniapp/data/mini_app/pkg/8080272425914438/a/',
        'installed_manifest_md5': '5d98013a217912943861907b6924c324',
    },
    'redaction': [
        '长十六进制/混合字母数字凭据样 atom 按模式掩码；无密钥、无私钥、无完整设备 SN、无完整内网 IP',
        '共享组件相对源路径前缀归一为 <src>/；设备/构建绝对路径未收录',
        '原始 .amr 与解包树只在仓库外 scratch 处理，未复制进 evidence/；设备探针只读',
    ],
    'entries': entries,
}
out = os.path.join(HERE, 'manifest.json')
json.dump(manifest, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entries=%d manifest_bytes=%d' % (len(entries), os.path.getsize(out)))
for e in entries:
    print(e['alias'], e['eid'], e['file'], e['bytes'])
