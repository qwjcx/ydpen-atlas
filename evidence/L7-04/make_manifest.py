#!/usr/bin/env python3
# L7-04 make_manifest.py - compute sha256 and write manifest.json (E-<sha256[:12]>).
import os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(os.path.dirname(HERE))

ITEMS = [
 ('01_inputs.txt', 'input inventory: 27 targets (path, bytes, sha256, n_strings) + 3 supplemental', 'replay'),
 ('02_endpoints.txt', 'URL/WS endpoints and API paths extracted from targets (sanitized)', 'replay'),
 ('03_http_common_sign.txt', 'HTTP common params, sign/query templates, httpBridge pool, app sign literals, headers', 'replay'),
 ('04_sse.txt', 'SSE: text/event-stream, YHttpSSE literal/call sites, littlep/hiecho event and field names', 'replay'),
 ('05_websocket.txt', 'WebSocket: websocketpp base, device_socket heartbeat/message fields, scanner WS handshake', 'replay'),
 ('06_tts_asr.txt', 'TTS/ASR protocol strings: stream_tts, wrapper ws/tts, zhiyun, 6 ASR channels, asrapi', 'replay'),
 ('07_ota.txt', 'OTA: ADUPS dmgr endpoints, ota_mgr/ota_download control payload, update_engine misc CLI', 'replay'),
 ('08_ubus_shm.txt', 'ubus: 31 sender topics, 4 uevent receive topics, YShm/SysV/sem, MsgType, ota_mgr shm paths', 'replay'),
 ('09_disasm_signs.txt', 'AArch64 disasm summary of 6 signing functions (literals + resolved calls)', 'replay'),
 ('10_symbols.txt', 'protocol-relevant dynamic symbol names (YHttpSSE/YWebSocket/YStreamTTS/YShm/sign helpers)', 'replay'),
 ('11_error_branches.txt', 'protocol-relevant error fields and error-branch strings (subset)', 'replay'),
 ('scan_proto.py', 'server-side raw string scanner (ROOTFS_X env; read-only; output is Tier 0 until derived)', 'replay'),
 ('scan_asr.py', 'supplemental ASR/TTS string scanner for libyasr2/SoundRecord/SoundPlayer', 'replay'),
 ('ctx_dump.py', 'range context dumper for core libs and OTA binaries (ROOTFS_X env)', 'replay'),
 ('ctx_dump_apps.py', 'range context dumper for preset .amr members (ROOTFS_X env, in-memory zip reads)', 'replay'),
 ('disasm_signs.py', 'capstone 5.0.7 disassembly summary for YZhiyunSign + parentcontrol sign helpers', 'replay'),
 ('derive_evidence.py', 'derives sanitized 01..11 from Tier 0 raw scans (RAW_DIR argv)', 'replay'),
 ('README.md', 'evidence package notes: method, sanitization, replay commands, limits', 'recorded'),
 ('make_manifest.py', 'manifest builder (sha256 -> E-id)', 'replay'),
]
arts = []
for i, (name, desc, replay) in enumerate(ITEMS, 1):
    p = os.path.join(HERE, name)
    data = open(p, 'rb').read()
    sha = hashlib.sha256(data).hexdigest()
    arts.append({
        'alias': 'L7-04#%d' % i,
        'id': 'E-' + sha[:12],
        'path': 'evidence/L7-04/' + name,
        'sha256': sha,
        'bytes': len(data),
        'replay': replay,
        'tags': ['Tier1', replay],
        'description': desc,
    })
man = {
    'bucket': 'L7-04',
    'snapshot': 'SNAP-2026-12-15',
    'schema': 'L7-04 manifest v1',
    'note': 'E-<sha256[:12]> 指向 evidence/L7-04/ 下公开脱敏加工产物；未脱敏原始扫描输出为 Tier 0，存私有 vault，不公开。',
    'updated_at': '2026-12-16',
    'artifacts': arts,
}
with open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump(man, f, ensure_ascii=False, indent=2)
    f.write('\n')
for a in arts: print(a['alias'], a['id'], a['path'], a['bytes'])
