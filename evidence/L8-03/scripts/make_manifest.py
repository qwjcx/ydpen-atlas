#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate evidence/L8-03/manifest.json (E-<sha256[:12]>)."""
import hashlib, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
BUCKET = os.path.dirname(HERE)
DESCS = {
 'cred_ledger.json': ('replay', '凭据硬编码总账：28 条，类型/位置/长度形态/共享簇/轮换/风险（值仅掩码）'),
 'cred_clusters.json': ('replay', '同值共享簇 K01–K06 与单例关注项（长度/形态/位置；无值无哈希）'),
 'rescan_rootfs_metadata.json': ('recorded', 'rootfs_x 只读复核元数据：17 个预设 .amr 成员与配置（偏移/长度/字符类/同值标记）'),
 'rescan_vault_metadata.json': ('recorded', '私有 vault 只读补测元数据（L5-18/23/25/29/35/38；无原值）'),
 'cred_evidence_map.tsv': ('replay', '桶→发现→总账条目→簇→源证据 EID 对照表'),
 'README.md': ('replay', '证据包说明：原料/方法/文件/复现/脱敏/局限'),
 'scripts/server_cred_metadata.py': ('replay', 'rootfs_x 只读测量脚本（ROOTFS_X 环境变量；内存读 .amr；仅输出元数据）'),
 'scripts/raw_cred_metadata.py': ('replay', '私有 vault 只读测量脚本（--vault-root/env；仅输出元数据）'),
 'scripts/build_clusters.py': ('replay', '生成 cred_clusters.json（不含值）'),
 'scripts/build_ledger.py': ('replay', '生成 cred_ledger.json（不含值）'),
 'scripts/build_rescan.py': ('replay', '生成 rescan_* 元数据 JSON（不含值）'),
 'scripts/check_local_hashes.sh': ('recorded', 'rootfs_x 只读核对：/etc/passwd root 口令字段占位、/etc/shadow 非 root 不可读、adbd_auth.sh 32-hex 计数'),
 'scripts/redact_check.py': ('replay', '本桶脱敏自检脚本（盘符/内网 IP/SN/私钥/高熵 token/赋值式密钥）'),
 'redact_check.txt': ('replay', '脱敏自检输出（scanned/hits）'),
 'scripts/make_manifest.py': ('replay', '生成本 manifest（E 编号 = sha256[:12]）'),
}
def sha(p):
    h = hashlib.sha256(); b = open(p, 'rb').read(); h.update(b); return h.hexdigest(), len(b)
entries = []
for rel, (mode, desc) in DESCS.items():
    p = os.path.join(BUCKET, rel.replace('/', os.sep))
    if not os.path.isfile(p): raise SystemExit('missing ' + rel)
    s, n = sha(p)
    entries.append({'alias': 'L8-03#%d' % (len(entries)+1), 'eid': 'E-' + s[:12], 'file': rel, 'bytes': n, 'sha256': s, 'tier': 'Tier 1', 'mode': mode, 'desc': desc})
m = {
 'bucket': 'L8-03', 'title': '凭据硬编码态', 'rubric': 'F', 'snapshot': 'SNAP-2026-12-15', 'generated': '2026-12-16',
 'source': {'cards': 'docs/L*.md (88 cards)', 'ledgers': ['conflicts.md', 'numbers.json'], 'rootfs': 'rootfs_x preset .amr + configs (read-only)', 'private_vault': 'vault_evidence_raw/<id>/ (Tier 0, not included)'},
 'redaction': ['仅长度/字符类/偏移/标签/同值标记；无原值/前缀/后缀/指纹', '无完整 SN、无私钥、无本机绝对路径、无内网 IP、无构建路径', 'Tier 0 原始物不入 evidence/；脚本以环境变量/__file__ 取根'],
 'entries': entries,
}
open(os.path.join(BUCKET, 'manifest.json'), 'w', encoding='utf-8').write(json.dumps(m, ensure_ascii=False, indent=1) + '\n')
for e in entries: print(e['alias'], e['eid'], e['file'], e['bytes'])