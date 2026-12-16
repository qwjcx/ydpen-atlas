#!/usr/bin/env python3
# X-01 make_manifest.py: hash all evidence files and emit manifest.json (EID = sha256[:12])
import hashlib, io, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = [
 ('db_inventory.json', 'recorded', '19 个 SQLite 库的路径/字节/md5/sha256/头/PRAGMA/对象计数/表行量级/DDL（脱敏）'),
 ('db_schema.txt', 'recorded', '19 库的可读 DDL 与行量级全表'),
 ('layout_inventory.json', 'recorded', '挂载、/userdata 与 /userdisk 目录统计、cfg、DictPenData、日志、缓存、shm、资源、app data 目录'),
 ('layout_inventory.txt', 'recorded', '布局与文件清单可读摘要（顶层文件、cfg 哈希、WAV、日志、shm、资源）'),
 ('wav_records.json', 'recorded', '/userdisk/record 两个 WAV 的 RIFF/fmt/data 头字段与大小不一致标注'),
 ('writer_matrix.json', 'recorded', '19 库属主 appid/app/写库 .so、变更/同步线索；非库持久化写入方；生命周期事件'),
 ('core_path_map.txt', 'recorded', 'rootfs_x 核心库/系统二进制的持久化路径静态串（已剔除构建路径）'),
 ('probe_00_layout.sh', 'replay', '设备只读探针 00：挂载、顶层布局、df/du'),
 ('probe_01_inventory.sh', 'replay', '设备只读探针 01：/userdata 子树统计、DB/shm/cookie 名搜索'),
 ('probe_02_db.sh', 'replay', '设备只读探针 02：19 库哈希/头/PRAGMA/schema/行量级'),
 ('probe_03_layout.sh', 'replay', '设备只读探针 03：cfg、DictPenData、日志、缓存、record、uresource、shm/SysV'),
 ('probe_04_meta.sh', 'replay', '设备只读探针 04：journal_mode、cookie 结构、CapData、WAV 头、prefs、资源扩展名'),
 ('probe_06_so_map.sh', 'replay', '设备只读探针 06：已安装 app .so 的 DB/用户数据路径串匹配'),
 ('probe_07_ident.sh', 'replay', '设备只读探针 07：/userdata 两个小程序 manifest、非敏感配置哈希、data 文件形状'),
 ('probe_08_ctx.sh', 'replay', '设备只读探针 08：cookie/用户数据路径字符串上下文'),
 ('server_probe_00.sh', 'replay', '服务器只读：rootfs_x 库/二进制目录清单'),
 ('server_probe_01.sh', 'replay', '服务器只读：rootfs_x 二进制持久化路径串匹配'),
 ('server_probe_02.sh', 'replay', '服务器只读：核心库路径串上下文'),
 ('build_db.py', 'replay', 'raw_db.txt → db_inventory.json / db_schema.txt（__file__ 解析，无本机绝对路径）'),
 ('build_evidence.py', 'replay', 'vault 原始探针输出 → 布局/WAV/writer 矩阵/摘要'),
 ('make_manifest.py', 'replay', '生成本 manifest；EID = sha256[:12]'),
 ('README.md', 'replay', '证据包说明：口径、方法、复现、脱敏、限制'),
]

def sha(p):
    h = hashlib.sha256()
    with io.open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

entries = []
for i, (name, mode, desc) in enumerate(ORDER, 1):
    p = HERE / name
    if not p.exists():
        raise SystemExit('missing evidence file: ' + name)
    s = sha(p)
    entries.append({'alias': 'X-01#%d' % i, 'eid': 'E-' + s[:12], 'file': name, 'bytes': p.stat().st_size, 'sha256': s, 'tier': 'Tier 1', 'mode': mode, 'desc': desc})

listed = {e['file'] for e in entries}
extra = sorted(p.name for p in HERE.iterdir() if p.is_file() and p.name != 'manifest.json' and p.name not in listed)
for name in extra:
    p = HERE / name; s = sha(p)
    entries.append({'alias': 'X-01#%d' % (len(entries) + 1), 'eid': 'E-' + s[:12], 'file': name, 'bytes': p.stat().st_size, 'sha256': s, 'tier': 'Tier 1', 'mode': 'replay', 'desc': '附加证据文件'})

manifest = {
 'bucket': 'X-01', 'title': '用户数据与持久化', 'rubric': 'D', 'snapshot': 'SNAP-2026-12-15', 'generated': '2026-12-16',
 'source': {
   'scope': '全系统持久化面：/userdata、/userdisk 布局，SQLite 库 schema/行量级，记录/配置/缓存/日志/共享内存，写入与上传/同步线索',
   'probe': '设备只读 live 2026-12-16（结构/schema/布局 only）+ 服务器 rootfs_x 只读字符串扫描',
   'snapshot_note': '/userdata 与 /userdisk 不在 system_a 快照内；本包为只读 live 记录，L2-07 userdata.img 作旁证',
   'mounts': {'/userdata': '/dev/mmcblk0p11 ext4 rw', '/userdisk': '/dev/mmcblk0p12 ext4 rw', '/data': '-> userdata'},
   'sqlite_dbs': 19,
   'raw_vault': 'vault_evidence_raw/X-01/',
 },
 'redaction': [
   '不采用户内容：不读词条/历史/成绩/音频负载/身份值/头像；不读 Cookie/license/Wi-Fi 凭据原文',
   'Cookie 仅登记 140 B/2 行/行长 27+111/无 = 无 ;；值以 [REDACTED-CRED] 表示，不列哈希',
   '用户派生表后缀 _urs… → _<user-tag>；下载目录 u<digits> → <user-id>；头像名时间戳 → <epoch_ms>',
   '凭据或设备标识文件（license、system_info.bin、sys_config.conf、wpa_supplicant*、*.bin 校准）只列路径/大小/模式',
   '原始探针输出留在私有 vault_evidence_raw/X-01/；公开 evidence 不含 .amr/.so/音频/截图及本机绝对路径/内网 IP/SN/构建路径',
 ],
 'entries': entries,
}
with io.open(HERE / 'manifest.json', 'w', encoding='utf-8', newline='\n') as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2); f.write('\n')
print('entries=%d' % len(entries))
for e in entries:
    print('%s %s %-9s %8d %s' % (e['alias'], e['eid'], e['mode'], e['bytes'], e['file']))