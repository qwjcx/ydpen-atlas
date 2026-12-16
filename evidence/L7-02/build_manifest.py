#!/usr/bin/env python3
# Rebuild manifest.json: hashes every evidence artifact and assigns E-<sha256[:12]>.
import hashlib, json, os, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
ITEMS = [
 ('elf_business_core.txt', 'replay', 'analyze_elf.py elf 输出：libyddal_business_core.so 的 ELF 头/节表/dynsym 命中符号（含 5 份 signParams 实例 VA+size）与签名字符串命中（含脱敏后的 ydsecret URI）。', ['Tier1', 'replay']),
 ('disasm_signparams.txt', 'replay', 'disasm_signparams.py 输出：capstone 5.0.7 对 5 份 signParams 模板实例的反汇编摘要（字面量顺序、getSNInfo/getTimestampWithMilliseconds/md5Hex/addParam 调用、= 与 & 立即数、md5Hex 第二参 w1=0）。', ['Tier1', 'replay']),
 ('pool_export_core.txt', 'replay', 'libjsapi_export_core.so .rodata 0xef8e0-0xefb60 字符串池：httpBridge 两组入参字段与 v3/POST 等邻接字面量（构建路径已替换为 <BUILD_PATH>）。', ['Tier1', 'replay']),
 ('str_export_core.txt', 'replay', 'libjsapi_export_core.so 按关键词筛选的字符串命中（httpBridge / 入参字段 / dictpen_keyid）。', ['Tier1', 'replay']),
 ('str_export_core_errors.txt', 'replay', 'libjsapi_export_core.so 校验/错误类字符串筛选（含 appId should be string、method should be string 等）。', ['Tier1', 'replay']),
 ('str_xmly.txt', 'replay', 'libjsapi_xmly_*.so 按关键词筛选的字符串命中（OAuth 路由/Token 字段/签名器/错误日志/生产与测试基址）。', ['Tier1', 'replay']),
 ('str_xmly_crypto.txt', 'replay', 'libjsapi_xmly_*.so 密码学相关符号/字符串（XmEncryptor_md5、MD5/SHA1/HMAC 例程名、computeMD5 等）。', ['Tier1', 'replay']),
 ('str_falcon.txt', 'replay', 'libfalcon.so 按关键词筛选的字符串命中（hmacsha256 模板、设备凭证字段、dynreg API、生产后缀/测试主机）。', ['Tier1', 'replay']),
 ('hashes.txt', 'replay', '四个输入 .so 的本地/设备 sha256 与大小对照（设备侧只读命令 sha256sum）。', ['Tier1', 'replay']),
 ('analyze_elf.py', 'replay', '纯标准库 ELF64 分析脚本（elf / str / range 三种模式，自带脱敏）。', ['Tier1', 'replay']),
 ('disasm_signparams.py', 'replay', 'signParams 复核脚本（需 capstone 5.x；解析 .plt GOT 重定位映射导入调用）。', ['Tier1', 'replay']),
 ('notes.md', 'replay', '证据说明：方法、命令、置信度、脱敏规则、未能复核项。', ['Tier1']),
]
RAW = [
 ('raw-business-core', 'evidence/pilot/atlas_sample/E_libyddal_business_core.so', 'private-evidence', '主程序 DAL 业务核心（第三方固件片段，Tier 0，不入公开包）'),
 ('raw-falcon', 'libs/libfalcon.so', 'private-evidence', '系统 UI 运行时库（Tier 0）'),
 ('raw-export-core', 'libs/libjsapi_export_core.so', 'private-evidence', '系统 JSAPI 核心库（Tier 0）'),
 ('raw-xmly', 'libs/apps/jsapi_dump/8080292001695606__libjsapi_xmly_arm64-orange_20250609_111742_1071317784.so', 'private-evidence', '喜马拉雅小程序原生库（Tier 0）'),
]
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''): h.update(chunk)
    return h.hexdigest()
out = {'bucket': 'L7-02', 'snapshot': 'SNAP-2026-12-15', 'schema': 'L7-02 manifest v1',
       'note': 'E-<sha256[:12]> 指向 evidence/L7-02/ 下的公开脱敏加工产物；raw 输入为 Tier 0 私有物，仅登记哈希。',
       'updated_at': '2026-12-15', 'artifacts': [], 'raw_inputs': []}
n = 0
for name, replay, desc, tags in ITEMS:
    p = os.path.join(BASE, name)
    n += 1
    h = sha(p)
    out['artifacts'].append({'alias': 'L7-02#%d' % n, 'id': 'E-' + h[:12], 'path': 'evidence/L7-02/' + name,
                             'sha256': h, 'bytes': os.path.getsize(p), 'replay': replay, 'tags': tags, 'description': desc})
for alias, rel, tier, desc in RAW:
    p = os.path.join(os.path.dirname(os.path.dirname(BASE)), rel) if rel.startswith('evidence') else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(BASE))), rel)
    h = sha(p)
    out['raw_inputs'].append({'alias': alias, 'path': rel, 'sha256': h, 'bytes': os.path.getsize(p), 'tier': tier, 'description': desc})
with open(os.path.join(BASE, 'manifest.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print('artifacts', len(out['artifacts']), 'raw_inputs', len(out['raw_inputs']))
for a in out['artifacts']: print(a['alias'], a['id'], a['path'])
for a in out['raw_inputs']: print(a['alias'], a['sha256'][:12], a['bytes'])