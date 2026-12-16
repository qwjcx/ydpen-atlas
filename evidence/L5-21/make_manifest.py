#!/usr/bin/env python3
"""L5-21: rebuild manifest.json (alias -> E-id -> sha256) from files in this directory.
Usage: python3 make_manifest.py
"""
import os, json, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

ORDER = [
 ("app_audit.txt", "replay", "manifest/cert/文件对账：202 文件、cert 200/200 size+md5 一致、2 个 .so 哈希"),
 ("zip_audit.txt", "recorded", "ZIP 元数据与 L4-06 amr_scan.json 交叉校验（202 成员、deflate、2026-04-22、无 zip64）"),
 ("atom_tables.json", "replay", "13 个 *.js.bin 的 QuickJS 原子表（3,392 atom，宽字符 51 条/去重 48）"),
 ("depgraph.json", "replay", "依赖图：13 节点 / 29 条 ./X.js 边，入度/出度/根，悬空 0"),
 ("pages.json", "replay", "app.js.bin pages 表 4 项及入口模块 atom 数"),
 ("stats.json", "replay", "汇总口径：文件/原子/边/页面/图片/钩子/vue 文件/作用域哈希"),
 ("ui_strings.json", "replay", "宽字符 UI 文案（51 条 / 去重 48，分模块）"),
 ("img_audit.json", "replay", "资源账：images 180 张全部被引用、assets 5 张全部被引用（含 url(...) 内嵌引用）"),
 ("atom_urls.json", "replay", "atom 中的 URL / falcon 协议串（含跨应用 video-service）"),
 ("kw_matrix.txt", "replay", "69 个关键词在 13 模块的精确 atom 命中矩阵"),
 ("elf_report.json", "replay", "两个 .so 的 ELF64 头/动态段/NEEDED/节表/dynsym 全表（含 demangle）"),
 ("jsapi_methods.json", "replay", "JSMathBookProxy 5 个 JQAsyncCallbackInfo 方法 + 模块初始化导出 + libbusiness 应用类方法表"),
 ("so_strings_filtered.txt", "replay", "精选 .rodata 字符串（端点、API 路径、参数名、错误串）；构建路径与高熵/凭据候选已剔除"),
 ("demangle_map.json", "recorded", "244 个 _Z 符号的 demangle 映射（记录自 c++filt；elf_analyze.py 优先复用，c++filt 可用时刷新）"),
 ("device_probe.txt", "recorded", "笔上只读探针记录：安装树 202 文件、du 6568 KB、manifest md5 一致、设备侧 .so 名称/大小/哈希差异、未映 mathbook 库"),
 ("device_probe.sh", "replay", "只读设备探针脚本（ssh stdin 执行，无写操作）"),
 ("analyze_app.py", "replay", "应用静态分析脚本（stdlib；用法 python3 analyze_app.py <unpacked> <out>）"),
 ("elf_analyze.py", "replay", "ELF64 解析 + 方法表 + 脱敏 strings 脚本（用法 python3 elf_analyze.py <libs_dir> <out>）"),
 ("kw_matrix.py", "replay", "关键词矩阵脚本（用法 python3 kw_matrix.py <atom_tables.json> <kw_matrix.txt>）"),
 ("make_manifest.py", "replay", "本 manifest 生成脚本"),
 ("README.md", "replay", "证据包说明、重放步骤与脱敏口径"),
]

data = {
 "bucket": "L5-21",
 "title": "数学同步学",
 "rubric": "A",
 "snapshot": "SNAP-2026-12-15",
 "generated": "2026-12-16",
 "source": {
   "appid": "8001730445555047",
   "app_name": "数学同步学",
   "version": "2.8.10",
   "preset_amr": "rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001730445555047.amr",
   "amr_bytes": 5561584,
   "amr_sha256": "29a67a23470eed89b2b01ac8e55883e42701b99468c14394e3cb5bbe169ab9e",
   "unpacked_members": 202,
   "device_installed": "/userdisk/secondary/miniapp/data/mini_app/pkg/8001730445555047/b"
 },
 "redaction": [
   "so_strings_filtered.txt 只保留精选串：构建机绝对路径整串剔除（仅计数），高熵/凭据候选串剔除（仅计数）",
   "无设备 SN、无完整密钥/凭据值、无本机绝对路径、无内网 IP、无构建路径",
   "atom_tables.json 中 24+ 位纯十六进制与 20+ 位混合大小写数字 atom 由脚本掩码（命中 0）"
 ],
 "entries": []
}
for i, (f, mode, desc) in enumerate(ORDER, 1):
    p = os.path.join(HERE, f)
    sh = sha256(p)
    data["entries"].append({
        "alias": "L5-21#%d" % i,
        "eid": "E-" + sh[:12],
        "id": "E-" + sh[:12],
        "file": f,
        "path": f,
        "bytes": os.path.getsize(p),
        "sha256": sh,
        "tier": "Tier 1",
        "mode": mode,
        "desc": desc,
    })
json.dump(data, open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK', len(data['entries']))
