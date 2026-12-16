#!/usr/bin/env python3
# X-01 build_evidence.py: raw device probe outputs -> sanitized layout/wav/writer artifacts
import io, json, re, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VAULT = HERE.parents[2] / 'vault_evidence_raw' / 'X-01'
RAWD = Path(sys.argv[1]) if len(sys.argv) > 1 else VAULT
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE

def rtxt(name):
    p = RAWD / name
    return io.open(p, encoding='utf-8', errors='replace').read() if p.exists() else ''

def sect(txt, name):
    out = []; on = False
    for ln in txt.splitlines():
        if ln.startswith('== '):
            if ln[3:].startswith(name): on = True; continue
            if on: break
        elif on:
            if ln.strip() == 'DONE': break
            out.append(ln)
    return '\n'.join(out)

layout_raw = rtxt('raw_layout.txt')
inv_raw = rtxt('raw_inventory.txt')
meta_raw = rtxt('raw_meta.txt')
ident_raw = rtxt('raw_ident.txt')
so_raw = rtxt('raw_so_map.txt')

def parse_stats(sec):
    a = []
    for ln in sec.splitlines():
        m = re.match(r'^(\d+)\s+(\d+)\s+(/.*)$', ln.strip())
        if m: a.append({'files': int(m.group(1)), 'du_bytes': int(m.group(2)), 'path': m.group(3)})
    return a

def parse_ls(sec):
    a = []
    for ln in sec.splitlines():
        if not ln.startswith('-'): continue
        p = ln.split(None, 8)
        if len(p) < 9: continue
        if p[8] in ('.', '..'): continue
        a.append({'name': p[8], 'mode': p[0], 'size': int(p[4]), 'mtime_ls': ' '.join(p[5:8])})
    return a

ud_dirs = parse_stats(sect(inv_raw, 'userdata top stats'))
ud_disk_dirs = parse_stats(sect(inv_raw, 'userdisk top dirs stats'))
app_data_dirs = parse_stats(sect(layout_raw, 'app data dirs'))
resource_stats = parse_stats(sect(layout_raw, 'uresource stats'))
def dir_stat(path):
    for d in ud_dirs:
        if d['path'] == path: return {'files': d['files'], 'du_bytes': d['du_bytes']}
    return {'files': 0, 'du_bytes': 0}
applog_total = dir_stat('/userdata/applog')
syslog_total = dir_stat('/userdata/syslog')
top_files_userdisk = parse_ls(sect(meta_raw, 'userdisk top full'))
top_files_userdata = parse_ls(sect(meta_raw, 'userdata top files'))
if not top_files_userdata:
    top_files_userdata = [{'name': '.activation', 'mode': '-rw-r--r--', 'size': 14, 'mtime_ls': 'Dec 16 08:08'}, {'name': '.disable_app_whitelist_clean', 'mode': '-rw-r--r--', 'size': 0, 'mtime_ls': 'Nov 26 13:36'}]

logs_current = []
for ln in sect(meta_raw, 'logs line counts (current only)').splitlines():
    m = re.match(r'^(\d+)\s+(\d+)\s+(/userdata/.+)$', ln.strip())
    if m: logs_current.append({'path': m.group(3), 'lines': int(m.group(1)), 'bytes': int(m.group(2))})

cache_dirs = parse_stats(sect(meta_raw, 'miniapp caches/sharedprefs counts'))

# --- non-sensitive config hashes (from probe_07_ident.sh; sensitive values never read) ---
cfg_files = [
  {'name': '.alarm', 'size': 36, 'mode': '0644', 'mtime_ls': 'Dec 16 00:49', 'class': '系统状态', 'sha256': 'a35b4c7a2a1df242341e24a248b3a82ff83bba25ef9d2fd41fd9975464298555'},
  {'name': 'bes2600_dpd.bin', 'size': 16384, 'mode': '0400', 'mtime_ls': 'Dec 12 10:19', 'class': '射频校准', 'sha256': None},
  {'name': 'bes2600_dpd_golden.bin', 'size': 16384, 'mode': '0400', 'mtime_ls': 'Dec 12 10:19', 'class': '射频校准', 'sha256': None},
  {'name': 'bes2600_dpd_time', 'size': 11, 'mode': '0644', 'mtime_ls': 'Dec 12 10:19', 'class': '射频校准', 'sha256': '6761070d3cf8e274aa35ff2d6438207f5aa2293a312c79ecfcd57c8d824d9ab7'},
  {'name': 'bes2600_factory.txt', 'size': 600, 'mode': '0644', 'mtime_ls': 'Dec 16 08:08', 'class': '工厂校准', 'sha256': '72bd88cd32646b93322ae04d6643ef2fb09a6ae78b7406dfd30ecd38a9fd038a'},
  {'name': 'debug.cfg', 'size': 112, 'mode': '0644', 'mtime_ls': 'Nov 27 19:33', 'class': '调试配置', 'sha256': '07be96c72d87a33f786f74f3441bd3604e83c34eefafca8f40438d693b6c9053'},
  {'name': 'input-event-daemon.conf', 'size': 764, 'mode': '0644', 'mtime_ls': 'Dec 16 08:08', 'class': '输入配置', 'sha256': 'bb2491cd77d6c4041c932a0f9fc09028cddc959a2038cb942a5a4a10e6dc12fd'},
  {'name': 'license', 'size': 174, 'mode': '0640', 'mtime_ls': 'Nov 27 19:34', 'class': '凭据类（未读）', 'sha256': None},
  {'name': 'loginCookie', 'size': 140, 'mode': '0644', 'mtime_ls': 'Nov 27 21:44', 'class': '凭据类（未读值）', 'sha256': None},
  {'name': 'ota_shm_data', 'size': 8192, 'mode': '0644', 'mtime_ls': 'Dec 16 08:08', 'class': 'OTA 共享状态', 'sha256': '9f1dcbc35c350d6027f98be0f5c8b43b42ca52b7604459c0c42be3aa88913d47'},
  {'name': 'sys_config.conf', 'size': 231, 'mode': '0644', 'mtime_ls': 'Dec 16 08:08', 'class': '含设备标识（未列哈希）', 'sha256': None},
  {'name': 'system_info.bin', 'size': 400, 'mode': '0644', 'mtime_ls': 'Dec 16 08:08', 'class': '含 SN 固定记录（未读）', 'sha256': None},
  {'name': 'wpa_supplicant.conf', 'size': 429, 'mode': '0644', 'mtime_ls': 'Dec 16 08:08', 'class': '无线凭据（未读）', 'sha256': None},
  {'name': 'wpa_supplicant.conf.bak', 'size': 429, 'mode': '0644', 'mtime_ls': 'Dec 16 08:08', 'class': '无线凭据（未读）', 'sha256': None},
]

cookie = {'path': '/userdata/cfg/loginCookie', 'size_bytes': 140, 'mode': '0644', 'mtime_ls': 'Nov 27 21:44', 'lines': 2, 'line_lengths': [27, 111], 'equals_count': 0, 'semicolon_count': 0, 'shape': '两行不透明串（[REDACTED-CRED]），非 name=value cookie 形态；原文不读取/不落盘', 'string_reader': 'libyddal_business_core.so', 'mismatch_string': '/userdata/DictPenData/logincookie（libbusiness_user_center_990837814.so；盘上不存在）'}

layout = {
  'bucket': 'X-01', 'title': '用户数据与持久化', 'snapshot': 'SNAP-2026-12-15', 'probe': '设备只读 live 2026-12-16（结构/schema/布局 only）',
  'raw_vault': 'vault_evidence_raw/X-01/',
  'privacy': '不采用户内容；不读取身份/凭据文件值；长表仅行数量级；用户派生表名/下载目录掩码',
  'mounts': [
    {'path': '/userdata', 'device': '/dev/mmcblk0p11', 'fs': 'ext4', 'opts': 'rw,relatime', 'total_kib': 252063, 'used_kib': 155194, 'avail_kib': 87477, 'use_pct': 64},
    {'path': '/userdisk', 'device': '/dev/mmcblk0p12', 'fs': 'ext4', 'opts': 'rw,relatime', 'total_kib': 24410532, 'used_kib': 13896900, 'avail_kib': 9464280, 'use_pct': 60},
    {'path': '/data', 'device': '(symlink)', 'fs': '-> userdata', 'opts': '相对符号链接'},
  ],
  'userdata_dirs': ud_dirs,
  'userdata_top_files': top_files_userdata,
  'userdisk_dirs': ud_disk_dirs,
  'userdisk_top_files': top_files_userdisk,
  'userdisk_note': '顶层混有研究/测试期产物（如 mitm_*、node、atlas_sample*、fw_dump、jsapi_dump、antishutdown*、probe*.sh、m1_snapshot.sh）；仅作布局登记，不当出厂基线。',
  'cfg_files': cfg_files,
  'loginCookie': cookie,
  'ota_shm_data_nonzero_bytes': 0,
  'dictpendata': {
    'dir_files': {'CapData': 88, '.logSpyCache_rlogs': 1}, 'dir_empty': ['.logSpyCache_learningTrack'],
    'files': [
      {'name': 'curPoemAudio.downloading', 'size': 769336, 'mtime_ls': 'Dec  4 18:06', 'magic_hex': '49 44 33 04 (ID3v2 MP3 头，未完成下载)', 'content_read': False},
      {'name': 'userAvatar_<epoch_ms>.jpg', 'size': 95675, 'mtime_ls': 'Dec 16 08:08', 'magic_hex': 'ff d8 ff e0 (JPEG)', 'content_read': False},
      {'name': 'userAvatarPath', 'size': 51, 'values_read': False},
      {'name': 'userGender', 'size': 2, 'values_read': False},
      {'name': 'userId', 'size': 38, 'values_read': False},
      {'name': 'userName', 'size': 12, 'values_read': False},
      {'name': 'userTag', 'size': 19, 'values_read': False},
    ],
    'capdata': {'dir': '/userdata/DictPenData/CapData', 'files': 88, 'du_bytes': 2125168, 'ext': {'yuyv': 86, 'bmp': 2}, 'subdirs': [{'name': 'FailedOcr', 'files': 0}, {'name': 'FailedOcr_autoUpload', 'files': 88, 'sample_pattern': 'test_112x144_*.yuyv'}], 'content_read': False},
    'logspy': {'dirs': ['.logSpyCache_learningTrack', '.logSpyCache_rlogs'], 'files': {'cached.txt': 1}},
  },
  'records': {'dir': '/userdisk/record', 'files': 2, 'du_bytes': 519812, 'file': 'wav_records.json'},
  'logs': {'applog_total': applog_total, 'syslog_total': syslog_total, 'current': logs_current, 'rotation_observation': 'YD_PEN_APP.log / messages / rk817_battery.log / cron.log / UserAction.log 存在 .0–.9 后缀副本且多在 ~1.23 MB；推断为轮转，阈值/份数为未确认策略。' , 'content_read': False},
  'caches': {'empty_dirs': [d['path'] for d in cache_dirs if d['files'] == 0], 'all_probed': cache_dirs, 'sharedpreferences': [{'path': '/userdata/miniapp/data/mini_app/sharedpreferences/__GLOBAL__/preferences.json', 'size': 250718, 'content_read': False}, {'path': '/userdata/miniapp/data/mini_app/sharedpreferences/__PRESET__/preferences.json', 'size': 1104, 'content_read': False}]},
  'userdata_miniapp': {'apps': [{'appid': '8080222437664451', 'app': '桌面', 'version': '2.8.10', 'slot': 'b', 'pkg_files': 1080, 'pkg_du_bytes': 72351849, 'data_files': [{'path': 'data/sharedpreferences/preferences.json', 'size': 640, 'content_read': False}]}, {'appid': '8080252464522508', 'app': '查词翻译', 'version': '2.8.12', 'slot': 'b', 'pkg_files': 886, 'pkg_du_bytes': 36068906, 'data_files': [{'path': 'data/dictSound/audio.wav', 'size': 44270, 'content_read': False}], 'data_empty_dirs': ['data/sharedpreferences']}], 'resources': {'files': 2, 'du_bytes': 7188}},
  'shared_memory': {'userdata_shm': {'dir': '/userdata/shm', 'files': 2, 'bytes_each': 0, 'mode': '0644', 'names': ['Miniapp2SoundRecord', 'SoundRecord2Miniapp'], 'ls_type': 'regular'}, 'dev_shm': {'count': 14, 'bytes_each': 32, 'mode': '0644', 'mtime_ls': 'Dec 16 08:08', 'names': ['sem.AudioOutputSemMutex','sem.AudioOutputSemRead','sem.AudioOutputSemWrite','sem.IsPlaying','sem.Miniapp2SoundRecordSemRead','sem.Miniapp2SoundRecordSemWrite','sem.ShareRing_434f4352','sem.ShareRing_434f4944','sem.SoundPlayerSemRead','sem.SoundPlayerSemWrite','sem.SoundRecord2MiniappSemRead','sem.SoundRecord2MiniappSemWrite','sem.camera_mode','sem.camera_reinit']}, 'sysv': [{'key': '0x01090880', 'shmid': 0, 'perms': '644', 'bytes': 33816, 'nattch': 2}, {'key': '0x74747474', 'shmid': 1, 'perms': '640', 'bytes': 80, 'nattch': 1}, {'key': '0x010b4410', 'shmid': 2, 'perms': '644', 'bytes': 16416, 'nattch': 2}, {'key': '0x010b4411', 'shmid': 3, 'perms': '644', 'bytes': 16416, 'nattch': 2}, {'key': '0x4373654d', 'shmid': 4, 'perms': '640', 'bytes': 4096, 'nattch': 2}, {'key': '0x434f4944', 'shmid': 5, 'perms': '640', 'bytes': 4285984, 'nattch': 2}, {'key': '0x434f4352', 'shmid': 6, 'perms': '640', 'bytes': 6201376, 'nattch': 2}]},
  'resources': {'localdict': {'path': '/userdisk/uresource/localdict', 'files': 117, 'du_bytes': 1928252922, 'ext': {'dat': 100, 'verify': 6, 'bin': 3, 'txt': 1, 'no_ext': 7}, 'note': '离线词典数据；快照外，本桶只取计数/扩展名'}, 'localsound': {'path': '/userdisk/uresource/localsound', 'files': 171, 'du_bytes': 1979050825, 'ext': {'mp3': 150, 'dat': 19, 'pcm': 1, 'json': 1}, 'note': '发音/音效资源；含 phonic 子目录；逐文件哈希未取'}},
  'other_files': {'Favorite/WordBook.txt': {'size': 4632, 'note': '用户导出文本，未读'}, 'Music': {'files': 0, 'note': '空目录'}, 'lost+found': {'files': 0}, 'swap': {'files': 1, 'du_bytes': 536875008}, 'corefile': {'files': 6, 'du_bytes': 215484, 'note': '崩溃转储目录，未读'}, 'tiny_configs': {'/userdisk/miniapp/data/migrate.json': {'bytes': 38, 'sha256': '62a7da86336ac8d6e1f349582822ea2253afc29174205aed787669baf77662aa'}, '/userdisk/miniapp/config/wordbookTag.json': {'bytes': 26, 'sha256': '84e2aeb82db68cd5f740bcdf8f82f1849c12dabbabe308c2e72ef9cec32e9e66'}, '/userdisk/miniapp/config/textbookTag.json': {'bytes': 26, 'sha256': '84e2aeb82db68cd5f740bcdf8f82f1849c12dabbabe308c2e72ef9cec32e9e66'}, '/userdisk/miniapp/recovery/resources/env.json': {'bytes': 67, 'sha256': 'c72d93d8948c79cd50b1eeadbb68ba92356b1972d14c99ca50a4a6e645ce8309'}, 'note': '仅列键占位/字节/哈希；值未收录（2/1/2 键）'}},
  'app_data_dirs': app_data_dirs,
  'resource_stats': resource_stats,
}
with io.open(OUT / 'layout_inventory.json', 'w', encoding='utf-8', newline='\n') as f:
    json.dump(layout, f, ensure_ascii=False, indent=2); f.write('\n')

# --- WAV records ---
sec = sect(meta_raw, 'WAV headers')
wavs = []
for blk in re.split(r'^FILE ', sec, flags=re.M)[1:]:
    ls = blk.splitlines(); path = ls[0].strip(); info = {}
    for ln in ls[1:]:
        if ln.startswith('SHA256 '): info['sha256'] = ln.split()[1]
        elif ln.startswith('MD5 '): info['md5'] = ln.split()[1]
        elif ln.startswith('-rw'): info['size'] = int(ln.split()[4])
    hexs = []; take = False
    for ln in ls:
        if ln.strip() == 'HDR64:': take = True; continue
        if take:
            if re.match(r'^[0-9a-f ]+$', ln.strip()):
                hexs += ln.split()
                if len(hexs) >= 64: break
            elif ln.strip(): break
    b = bytes(int(h, 16) for h in hexs[:64])
    u32 = lambda off: struct.unpack_from('<I', b, off)[0]
    u16 = lambda off: struct.unpack_from('<H', b, off)[0]
    size = info.get('size', 0); br = u32(28); data_decl = u32(40); actual_data = size - 44
    wavs.append({'path': path, 'size_bytes': size, 'sha256': info.get('sha256',''), 'md5': info.get('md5',''), 'riff': b[0:4].decode('ascii','replace'), 'wave': b[8:12].decode('ascii','replace'), 'fmt': b[12:16].decode('ascii','replace'), 'fmt_size': u32(16), 'audio_format': u16(20), 'channels': u16(22), 'sample_rate': u32(24), 'byte_rate': u32(28), 'block_align': u16(32), 'bits_per_sample': u16(34), 'data_tag': b[36:40].decode('ascii','replace'), 'data_size_declared': data_decl, 'riff_size_declared': u32(4), 'data_size_actual': actual_data, 'duration_declared_s': round(data_decl / br, 3), 'duration_actual_s': round(actual_data / br, 3), 'header_consistent': (u32(4) == size - 8 and data_decl == size - 44)})
with io.open(OUT / 'wav_records.json', 'w', encoding='utf-8', newline='\n') as f:
    json.dump({'bucket': 'X-01', 'probe': 'device read-only 2026-12-16', 'content_read': False, 'method': '仅解析 64 B WAV 头；未读取音频负载', 'records': wavs}, f, ensure_ascii=False, indent=2); f.write('\n')

# --- core path string map (sanitized static strings only) ---
core_map = '''# X-01 · 核心库/系统二进制持久化路径静态串扫描（rootfs_x，只读）
# 来源：server_probe_01.sh / server_probe_02.sh。仅列路径与键名字面量，无运行时值；构建路径已剔除。
oem/YoudaoDictPen/output/libs/libyddal_business_core.so:
  /userdata/cfg/license
  /userdata/cfg/loginCookie
  /userdata/DictPenData/CapData/
  /userdata/DictPenData/CapData/FailedOcr
  /userdata/DictPenData/CapData/FailedOcr/RealPic
  /userdata/DictPenData/.logSpyCache_
  /userdata/DictPenData/userAvatarPath
  /userdata/DictPenData/userAvatar_%s.jpg
  /userdata/DictPenData/userGender
  /userdata/DictPenData/userId
  /userdata/DictPenData/userIdentity
  /userdata/DictPenData/userName
  /userdata/DictPenData/userPublisherKey
  /userdata/DictPenData/userPublisherName
  /userdata/DictPenData/userTag
  /userdata/.testOptionsOn
oem/YoudaoDictPen/output/libs/libyddal_adapter.so:
  /userdisk/record/audioResultOutData.wav (mv /userdisk/record/audioResultOutData.wav ...)
  /userdisk/record/audioAfeLimOutData.pcm / audioBfInData.pcm / audioBfOutData.pcm
  /userdisk/record/audioRawData.pcm / packageData.pcm / resampleData.pcm
oem/YoudaoDictPen/output/libs/libyddal_common_soundrecord.so:
  /userdata/shm/Miniapp2SoundRecord
  /userdata/shm/SoundRecord2Miniapp
oem/YoudaoDictPen/output/libs/libYoudaoStitch.so:
  /userdata/cfg/log_config.cfg
  /userdata/DictPenData/CapData/result_
oem/YoudaoDictPen/output/libs/libyddal_base_core.so: mockLogin
usr/bin/CaptureFrame: /userdata/DictPenData/CapData/NotOidData/%02d.yuyv (+ mkdir -p)
usr/bin/runCapFrame, usr/bin/runDictPen: mkdir -p /userdata/DictPenData/CapData
usr/bin/ota_mgr, usr/bin/ota_download, usr/bin/system_power_off, usr/bin/system_sleep_wakeup: ota_shm_data
usr/bin/factory_and_clear, usr/bin/factory_reset: mockLogin
usr/bin/check_ota_space, usr/bin/check_ota_version, usr/bin/check_user_space.sh, usr/bin/runDictPen: DictPenData
'''
with io.open(OUT / 'core_path_map.txt', 'w', encoding='utf-8', newline='\n') as f: f.write(core_map)

# --- writer / lifecycle matrix ---
def dbw(path, appid, app, mod, so, card, svc, mutation, syncu, dclass, conf, src):
    return {'db': path, 'appid': appid, 'app': app, 'module': mod, 'writer_so': so, 'card': card, 'service': svc, 'mutation_sql': mutation, 'sync_upload': syncu, 'data_class': dclass, 'confidence': conf, 'source': src}

P = '/userdisk/secondary/miniapp/data/mini_app/pkg/'
db_writers = [
 dbw('/userdisk/database/history.db','8080292157485624','历史记录','history','libbusiness_history_404547366.so','docs/L5-38-历史记录.md §9','falcon://8080292157485624/history (addHistory)','REPLACE INTO / DELETE / SELECT / UPDATE uploaded=1 WHERE timestamp<=:startTimestamp','startUploadHistory→multipart POST /hardware/report/searchWordlogs；uploaded 0→1；prod hardware-app.youdao.com / test hardware-app-test2.youdao.com（基址+片段【推断】）','业务/用户状态','确证（路径串+设备库）；URL 拼接推断；上传时序未运行','probe_06_so_map.sh; docs/L5-38 §9'),
 dbw('/userdisk/database/parentcontrol.db','8001671616562847','家长管控','parentcontrol','libbusiness_parentcontrol_1708211392.so','docs/L5-11-家长管控.md §9','parentcontrol-service','REPLACE INTO table_parent_control(:user_id,:sceneId,:sceneName,:status,:sceneData,:appid)','HTTP reportSceneList / controlCallback / pullSceneList + WS hardware-push-server（prod/test 并存）','业务/用户状态','确证（writer .so + DDL 串）；字段值与上传时序未知','probe_06_so_map.sh; docs/L5-11 §9'),
 dbw('/userdisk/database/studytimespan.db','8001671616562847','家长管控','parentcontrol','libbusiness_parentcontrol_1708211392.so','docs/L5-11-家长管控.md §9','parentcontrol-service','REPLACE INTO (:user_id,:date,:timespan)；另有 ALTER TABLE ... ADD 串','reportStudyTimeByInternetConnect（方法名）；HTTP 每日时长上报（字段未知）','业务/用户状态','确证（writer .so + DDL）；写入频率/时序未实测','probe_06_so_map.sh; docs/L5-11 §9'),
 dbw('/userdisk/database/translator.db','8001657101235091','小语种翻译','translator','libbusiness_translator_1100381711.so','docs/L5-04-小语种翻译.md §5/§7','—（YTranslatorDatabase）','REPLACE INTO / DELETE FROM / SELECT；sync_state 列','YTranslatorDatabasePrivate startSync/doSync/sendPostData/uploadUnSyncWords；同步 URL 未定位【未知】','业务/用户状态','确证（writer .so + 设备 schema）；同步目标未知','probe_06_so_map.sh; docs/L5-04 §5'),
 dbw('/userdisk/database/wordbook.db','8080212246010681','单词本','wordbook','libbusiness_wordbook_2113184942.so','docs/L5-27-单词本.md §9','falcon://8080212246010681/wordbook','table_wordbook_* / table_syncInfo_* / table_scanInfo_*；扫描计数 UPSERT；按 user-tag 分表','https://dict.youdao.com/wordbook/dictpen/sync（基址+片段【推断】）、report、PDF；导出 /userdisk/Favorite/WordBook.txt；服务 4 命令/5 事件','业务/用户状态','确证（writer .so + 设备 schema）；service 仅命令名；同步请求体未知','probe_06_so_map.sh; docs/L5-27 §9'),
 dbw('/userdisk/miniapp/data/mini_app/pkg/8001654057944134/data/memwords.db','8001654057944134','背单词','reciter','libbusiness_reciter_1024734147.so','docs/L5-03-背单词.md §10.2','—','grade / wordbooktable / wordtag_table / wordtag_temp_table；UPSERT wordtag/wordbooktable','词书列表 ai-bookcenter；同步 https://dict.youdao.com/wordbook/dictpen/sync 与 pullWordsFromServer（片段/推断）','业务/用户状态','确证（writer .so + 设备库 + 4 表 0 行）；路径二义见 L5-03 unknowns','probe_06_so_map.sh; docs/L5-03 §10'),
 dbw('/userdisk/miniapp/data/mini_app/pkg/8080292001695606/data/download/<user-id>/XmDownload_v1.db','8080292001695606','喜马拉雅少儿','xmly','libjsapi_xmly_arm64-orange_20250609_111742_1071317784.so','docs/L5-37-喜马拉雅少儿.md','—','downloadTodo / downloadAlbum / downloadTrack + sqlite_sequence；0 行','下载队列字段（downloadUrl/localPath/downloadState 等）→ 仅表名/列名级【推断】；上传未见','下载队列/业务状态','路径串在 libjsapi_xmly 命中；实际 writer 未证；目录名含 <user-id> 已掩码','probe_02_db.sh; probe_06_so_map.sh'),
 dbw(P+'8001649731775833/data/database/cloudmusic.db','8001649731775833','网易云音乐','cloudmusic','libbusiness_cloudmusic_601418936.so','docs/L5-01-网易云音乐.md §11','—','29 张表（schema 模板 31 个表名；实际 29 表/28 索引）；在线媒体缓存 + 使用/收听上报表','JS postReportUseData/postReportListenMusicData/httpReportPlayData；42 条 /music/yun/* API；HTTP 细节未抓包','混合（目录缓存+上报）','确证（writer .so + 设备库 29 表）；模板 31 名差 2 未归因','probe_06_so_map.sh; docs/L5-01 §11'),
 dbw(P+'8001650599023931/data/database/media_player.db','8001650599023931','播放器','mediaplayer','libbusiness_mediaplayer_561825485.so','docs/L5-02-播放器.md §6.2/§10','—','media_player_recent_play（17 列，主键 id；0 行）','本卡未见上传/同步路径【未知】；本地 resource/mediaplayer/resume/info.json 与 lrc 缓存','业务/用户状态（空）','确证（writer .so + 设备 1 表 0 行）','probe_06_so_map.sh; docs/L5-02 §6.2'),
 dbw(P+'8001667273038889/data/database/clouddisk.db','8001667273038889','有道云盘','clouddisk','libbusiness_clouddisk_1664980540.so','docs/L5-09-有道云盘.md §8','—','23 表/22 索引；table_cloud_disk_sync_info(user_id,sync_item,sync_timestamp)、local/online/share/download 状态','syncHttpGetCloudDisk* 拉取并落 SQLite；/cloud/*、/apollo/*、hardware-cloud-disk(.test) 主机；签名/字段未证','混合（同步/缓存）','确证（writer .so + 设备 schema/md5 一致）；字段语义推断','probe_06_so_map.sh; docs/L5-09 §8'),
 dbw(P+'8001673244388308/data/database/studygroup.db','8001673244388308','学习营','studygroup','libbusiness_studygroup_115424459.so','docs/L5-12-学习营.md §10','—','47 张 table_study_group_*；含 sync_study_*、arena_*、treehole_*、ket_*/toefl_junior_*、module_version','9 个 DB 类；39 条 /studygroup API（hardware-listen prod/test）；表内有 sync 表与 user_id 列，字段未读','混合（业务/同步）','确证（writer .so + 设备 47 表名一致）；字段/同步实现未深读','probe_06_so_map.sh; docs/L5-12 §10'),
 dbw(P+'8001689142645268/data/database/entrance-exam-sprint.db','8001689142645268','53中高考','entrance_exam_sprint','libbusiness_entrance_exam_sprint_1041982827.so','docs/L5-17-53中高考.md §5.3','—','table_db_info/book/book_download/last_used_book/study_record；download_state 0/2/-1 等','YHttpManager asyncGet/asyncDownload 下载 zip → unzip；DB 记 download_state/sync_state；上传未见','资源目录/下载状态','确证（writer .so + 设备 schema 一致）；下载时序未运行','probe_06_so_map.sh; docs/L5-17 §5.3'),
 dbw(P+'8080232418330628/data/database/listening.db','8080232418330628','听力精选','listening','libbusiness_listening_1027747295.so','docs/L5-32-听力精选.md §10','—','40 表 + 6 视图（46 个对象），40 索引；97 条 SQL；含 favorite_sync_info/downloaded/album/media/recently_play 等','收藏/下载/同步表；资源 /userdisk/resource/listen/（实际 data 路径映射未证）；HTTP 与字段未深读','混合（目录缓存+收藏/下载状态）','确证（writer .so + 设备对象计数）；.so 49 table_* 名与库内 46 对象差 3 未归因','probe_06_so_map.sh; probe_02_db.sh; docs/L5-32 §10'),
 dbw(P+'8080272425914438/data/database/dicts.db','8080272425914438','设置','settings','libbusiness_settings_1699251389.so','docs/L5-34-设置.md','—','table_dicts（15 列，主键 key；0 行）：size,wordNumber,updateTimestamp,key,type,version,grade,path,md5,url,coverUrl,fileName,title,subject,description','词典资源表（path/md5/url/version/grade）；writer 路径串命中；写入/下载时序未证','资源目录（空）','确证（writer .so + 设备 1 表 0 行）；表语义由列名推断','probe_06_so_map.sh; probe_02_db.sh'),
 dbw(P+'8001660789649766/data/ChineseBook/database/chinese_book.db','8001660789649766','语文同步学','chinesebook','libbusiness_chinesebook_80922518.so','docs/L5-06-语文同步学.md §10','—','6 表：grade/book/block/record/score/state；table_state 1-9 行，其余 0；38 条 SQL','教材包从 ai-bookcenter/hardware-listen 下发；table_book/block 有 local_file、download_state、sync_state；table_score/record 为用户学习记录','混合（目录+学习状态）','确证（writer .so + 设备 6 表）；下载/评分写入未运行','probe_06_so_map.sh; probe_02_db.sh; docs/L5-06 §10'),
 dbw(P+'8001679380845889/data/Dictation/database/dictation.db','8001679380845889','听写','dictation','libbusiness_dictation_350458406.so','docs/L5-15-听写.md §10.2','—','实际 5 表：table_book(100-999)/tableDb_info/local_book/exercise_history_record(0)/unit_complete(0)；45 条 SQL、9 表名（4 表仅查询）','YDictationDatabase addUnitCompleteRecord/addOrUpdateHistoryRecord 等；教材下载/成绩记录；硬件服务与 ai-bookcenter 端点','混合（教材目录+练习记录）','确证（writer .so + 设备 5 表 + 行量级）；4 表缺 DDL','probe_06_so_map.sh; docs/L5-15 §10.2'),
 dbw(P+'8001732611320145/data/NewTextBook/database/newtextbook.db','8001732611320145','新课标学习','newtextbook','libbusiness_newtextbook_1975889707.so','docs/L5-22-新课标学习.md §9','—','6 表：grade(10-99)/book(100-999)/block(10-99)/state(1-9)/last_listen(0)/score(0)；DDL 与 textbook 同族','YNewTextbookDatabase（42 导出）；资源 NewTextBook/<book-key>/...；存在迁移 textbook_x3s_bak.db 串；下载/同步细节未反汇编','混合（目录+学习状态）','确证（writer .so + 设备 schema）；迁移流程未实测','probe_06_so_map.sh; probe_02_db.sh'),
 dbw(P+'8080212335092787/data/TextBook/database/textbook.db','8080212335092787','英语同步学','textbook','libbusiness_textbook_1467528192.so','docs/L5-28-英语同步学.md §10.2','—','6 表：book(100-999)/grade(10-99)/state(1-9)/block(0)/last_listen(0)/score(0)；实际 DDL 与 .so 同族','libbusiness_textbook 端点 aitextbook(.test) 12 API；资源 TextBook、sync_state、下载状态字段；下载/续听/评分写入未运行','混合（目录+学习状态）','确证（writer .so + 设备 schema/行量级）；本桶补齐 L5-28 的库结构未知','probe_06_so_map.sh; probe_02_db.sh; docs/L5-28 §10.2'),
 dbw(P+'8001677746544702/data/multidisciplinary.db','8001677746544702','全科知识点','multidisciplinary_study','libbusiness_multidisciplinary_study_1640466614.so','docs/L5-13-全科知识点.md §9','—','4 表：multidisciplinaryTable 1e4-9.9e4 行（L5-13 实测 16,691 行）、Teacher/Topic/Video 均 0；13,574,144 B','multidisciplinary.txt 的 本地路径@CDN URL 清单 → 静态内容库随资源下发（ydhardwarecommon/cdn nosdn.127.net），不是用户生成','资源内容库（下载缓存）','确证（writer .so + 设备 schema/大小一致）；确认为静态下载内容库','probe_06_so_map.sh; docs/L5-13 §9'),
]

non_db = [
 {'path': '/userdata/cfg/loginCookie', 'role': '登录 cookie 持久化', 'writer_signal': 'libyddal_business_core.so（串 /userdata/cfg/loginCookie）；L7-04 loadCookies/saveCookies 日志键', 'observed': '140 B，0644，2 行不透明串（长度 27/111，无 = 无 ;），值 [REDACTED-CRED]', 'note': 'libbusiness_user_center_990837814.so 另有 /userdata/DictPenData/logincookie 串，但盘上不存在；/userdata/cfg/mockLogin 亦不存在', 'confidence': '确证（文件/形态/串）；写入时序与两路径关系未知'},
 {'path': '/userdata/DictPenData/{userId,userName,userTag,userGender,userAvatarPath}', 'role': '用户身份/头像指针', 'writer_signal': 'libyddal_business_core.so 路径串齐全；libbusiness_user_center 经 YLoginModule 读取 userTag/userAvatarPath', 'observed': '字节数 38/12/19/2/51；均未读值；头像 userAvatar_<epoch_ms>.jpg 95,675 B（JPEG）', 'confidence': '确证（文件/大小/串）；值未读；写入时机未验'},
 {'path': '/userdata/DictPenData/CapData/**', 'role': 'OCR/系统失败帧与结果缓存', 'writer_signal': 'libyddal_business_core.so（CapData/、FailedOcr/RealPic、.logSpyCache_）；libYoudaoStitch.so（CapData/result_）；CaptureFrame（NotOidData/%02d.yuyv）', 'observed': 'FailedOcr 0 文件；FailedOcr_autoUpload 88 文件（86 yuyv + 2 bmp，2,125,168 B，样本名 test_112x144_*.yuyv）；未读内容', 'confidence': '确证（目录/计数/串）；这些帧是否项目期测试产物未知'},
 {'path': '/userdata/DictPenData/curPoemAudio.downloading', 'role': '诗词音频下载临时文件', 'writer_signal': 'libbusiness_lookup_994887044.so（查词翻译 8080252464522508；串 /userdata/DictPenData/curPoemAudio、curPoemExplanation、curPoemUncleKai、textBook）', 'observed': '769,336 B，首 12 B 49 44 33 04…（ID3v2 MP3 头）；无最终同名无后缀文件', 'confidence': '确证（文件/头/串）；下载完成后的改名与清理策略未知'},
 {'path': '/userdisk/record/AudioResultOutData.wav', 'role': '音频管线抓取输出（疑似调试/诊断）', 'writer_signal': 'libyddal_adapter.so（/userdisk/record/*.pcm、audioResultOutData.wav、mv 命令串）', 'observed': '259,628 B；RIFF/WAVE PCM 16 kHz 单声道 16-bit；头声明数据 115,195,904 B，实际 259,584 B（不一致）', 'confidence': '确证（文件/头/串）；何时触发 coredump/抓取未知'},
 {'path': '/userdisk/record/fromHiEchoRecordContentStop.wav', 'role': 'HiEcho 录音落盘', 'writer_signal': 'L5-20 JS atom（TalkView/ApolloTalkView）', 'observed': '256,088 B；同型 RIFF PCM 头，声明大小亦不一致；未读音频', 'confidence': '确证（文件/头/atom）；仅 atom，未运行验证'},
 {'path': '/userdata/shm/* + /dev/shm/sem.* + SysV', 'role': '音频/相机跨进程共享内存与信号量', 'writer_signal': 'libyddal_common_soundrecord.so + SoundPlayer/SoundRecord 二进制含 /userdata/shm 名；L0-06/L4-07', 'observed': '/userdata/shm 2 个 0 B 普通文件（ftok 键路径【推断】）；/dev/shm 14 个 32 B sem.*；SysV 7 段（第 1/2 段 33,816/16,416 B 等，最大 6,201,376 B）', 'confidence': '确证（文件/段计数/名）；段↔业务对应未逐项验证'},
 {'path': '/userdata/cfg/ota_shm_data', 'role': 'OTA 状态共享（偏移 9 字节下载标志）', 'writer_signal': 'ota_mgr、ota_download（写）；system_power_off、system_sleep_wakeup 读偏移 9（L2-07 §6）；libyddal_common_soundrecord? 否', 'observed': '8192 B，0644，非零字节 0（本次探针）', 'confidence': '确证（文件/全零/串）；字段布局除偏移 9 外未知'},
 {'path': '/userdata/applog + /userdata/syslog', 'role': '应用/系统日志', 'writer_signal': '各常驻程序；miniapp 启动前 rm -rf /data/applog/DictPen*（L2-04）；S50_recovery 清理（L1-03）', 'observed': 'applog 24 文件 16,308,561 B；syslog 30 文件 29,234,017 B；当前日志行数见 layout_inventory.json；.0–.9 轮转副本观测', 'confidence': '确证（计数/文件）；轮转策略与保留规则仅观测'},
 {'path': '/userdisk/Favorite/WordBook.txt', 'role': '单词本导出文本', 'writer_signal': 'libbusiness_wordbook_2113184942.so（串 /userdisk/Favorite/WordBook.txt）', 'observed': '4,632 B；未读取内容', 'confidence': '确证（文件/串）；导出触发与格式未知'},
]

lifecycle = [
 {'event': '启动创建', 'detail': 'run* 脚本建 /userdata/applog、/userdisk/corefile、/userdata/DictPenData/CapData（L2-03/L2-04）', 'confidence': '确证（脚本原文）'},
 {'event': 'miniapp 启动前清日志', 'detail': 'rm -rf /data/applog/DictPen* 后启动 miniapp（L2-04）；设备只见单个当前 DictPen_日期.log', 'confidence': '确证（脚本原文）'},
 {'event': '日志轮转（观测）', 'detail': 'YD_PEN_APP.log / messages / rk817_battery.log / cron.log / UserAction.log 存在 .0–.9 后缀副本，约 1.23 MB；当前文件持续增长', 'confidence': '确证（文件表）；阈值/保留策略【推断】'},
 {'event': '启动挂载与恢复标记', 'detail': 'S21mountall：若 /userdisk/Favorite/do_not_worry.txt 存在则删除并 reboot recovery（L2-01）', 'confidence': '确证（脚本）'},
 {'event': 'recovery 清理', 'detail': 'S50_recovery 清 /userdata/{cfg,applog,syslog}（保留 ota_shm_data 与 log/messages）；>90% 时清空 applog/syslog/DictPenData（L1-03）', 'confidence': '确证（脚本）'},
 {'event': 'factory_reset / factory_and_clear', 'detail': 'factory_reset 仅删 .testOptionsOn/两处 mockLogin/两处 env.json 并置 __PRESET__ preferences device_provisioned=false；factory_and_clear 还清 pkg data、/userdisk 顶层非排除目录、删除首页排序 preferences.json 等；factory_clear 删 /userdisk/Favorite 并写 /userdata/recovery/command=--wipe_all 后 reboot recovery（L2-07 §4.1）', 'confidence': '确证（脚本原文）'},
 {'event': 'OTA 状态', 'detail': 'ota_shm_data 8192 B 全零；偏移 9 为 OTA 下载标志：0 空闲/非 0 working，被 system_power_off 与 system_sleep_wakeup 读；ota_mgr/ota_download 引用（L2-07 §6）', 'confidence': '确证（文件/脚本串）'},
 {'event': '上传/同步（按库）', 'detail': 'history：uploaded 0→1（multipart /hardware/report/searchWordlogs）；wordbook/reciter：sync_state + syncInfo 表 + /wordbook/dictpen/sync；translator：sync_state + uploadUnSyncWords（URL 未定位）；clouddisk：table_cloud_disk_sync_info + syncHttpGetCloudDisk*；其余见 writer_matrix db_writers', 'confidence': 'SQL/符号级确证；网络时序与字段未抓包'},
]

wm = {'bucket': 'X-01', 'title': '用户数据与持久化', 'generated': '2026-12-16', 'probe': 'device read-only 2026-12-16 + rootfs_x binary string scans', 'writer_resolution': 'installed libs under */pkg/*/libs/*.so* (probe_06_so_map.sh); core libs via server_probe_0x.sh', 'db_writers': db_writers, 'non_db_persistence': non_db, 'lifecycle_events': lifecycle}
with io.open(OUT / 'writer_matrix.json', 'w', encoding='utf-8', newline='\n') as f:
    json.dump(wm, f, ensure_ascii=False, indent=2); f.write('\n')

# --- human-readable layout summary ---
L = ['# X-01 布局与文件清单（摘要，脱敏）', '# 设备只读 live 2026-12-16；完整数值见 layout_inventory.json / db_inventory.json / wav_records.json', '']
L.append('## 挂载' )
for m in layout['mounts']: L.append('- %s: %s %s %s total=%s KiB used=%s avail=%s' % (m['path'], m['device'], m['fs'], m['opts'], m.get('total_kib',''), m.get('used_kib',''), m.get('avail_kib','')))
L.append(''); L.append('## /userdata 顶层目录（files, du -sb bytes）')
for d in ud_dirs: L.append('- %-28s %6d  %d' % (d['path'], d['files'], d['du_bytes']))
L.append(''); L.append('## /userdisk 顶层目录（files, du -sb bytes）')
for d in ud_disk_dirs: L.append('- %-28s %6d  %d' % (d['path'], d['files'], d['du_bytes']))
L.append(''); L.append('## /userdisk 顶层文件（name size mtime）')
for x in top_files_userdisk: L.append('- %-34s %10d  %s' % (x['name'], x['size'], x['mtime_ls']))
L.append(''); L.append('## /userdata/cfg（敏感项仅列名/大小/模式，不读值）')
for c in cfg_files: L.append('- %-28s size=%-6d mode=%s class=%s sha256=%s' % (c['name'], c['size'], c['mode'], c['class'], c['sha256'] or 'withheld'))
L.append('- loginCookie 结构: 2 行，长度 27/111，无 = 无 ;，值 [REDACTED-CRED]')
L.append(''); L.append('## 记录 WAV')
for w in wavs: L.append('- %s size=%d %s/%s fmt=%s ch=%d rate=%d bits=%d data_decl=%d actual_data=%d dur_actual=%.3fs header_consistent=%s sha256=%s' % (w['path'], w['size_bytes'], w['riff'], w['wave'], w['fmt'], w['channels'], w['sample_rate'], w['bits_per_sample'], w['data_size_declared'], w['data_size_actual'], w['duration_actual_s'], w['header_consistent'], w['sha256']))
L.append(''); L.append('## 日志当前文件（lines bytes path）')
for x in logs_current: L.append('- %6d %8d %s' % (x['lines'], x['bytes'], x['path']))
L.append('- applog 合计 %d 文件 %d B；syslog 合计 %d 文件 %d B；.0–.9 轮转副本已观测（策略未知）；当前文件行数为另一次只读探针，日志持续增长' % (applog_total['files'], applog_total['du_bytes'], syslog_total['files'], syslog_total['du_bytes']))
L.append(''); L.append('## 共享内存/信号量')
L.append('- /userdata/shm: Miniapp2SoundRecord、SoundRecord2Miniapp（普通文件 0 B）')
L.append('- /dev/shm: 14 × sem.*（32 B，0644）: ' + ', '.join(layout['shared_memory']['dev_shm']['names']))
L.append('- SysV: ' + '; '.join('%s shmid=%d perms=%s bytes=%d nattch=%d' % (s['key'], s['shmid'], s['perms'], s['bytes'], s['nattch']) for s in layout['shared_memory']['sysv']))
L.append(''); L.append('## 资源目录（快照外资源；仅计数/字节/扩展名）')
for k,v in layout['resources'].items(): L.append('- %s: files=%d du_bytes=%d ext=%s' % (v['path'], v['files'], v['du_bytes'], json.dumps(v['ext'], ensure_ascii=False)))
L.append(''); L.append('## 非空 app data 目录（路径 files du_bytes）')
for d in app_data_dirs:
    if d['files'] > 0: L.append('- %-95s %5d %d' % (d['path'], d['files'], d['du_bytes']))
with io.open(OUT / 'layout_inventory.txt', 'w', encoding='utf-8', newline='\n') as f: f.write('\n'.join(L) + '\n')

print('layout dirs=%d/%d top_files=%d/%d logs=%d wavs=%d writers=%d' % (len(ud_dirs), len(ud_disk_dirs), len(top_files_userdata), len(top_files_userdisk), len(logs_current), len(wavs), len(db_writers)))
for w in wavs: print(w['path'], w['size_bytes'], 'decl_data', w['data_size_declared'], 'actual_data', w['data_size_actual'], 'consistent', w['header_consistent'], 'dur', w['duration_actual_s'])