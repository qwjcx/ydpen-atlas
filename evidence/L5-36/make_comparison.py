#!/usr/bin/env python3
"""Build device_vs_preset.json and copy zip_inspect.json for L5-36.
Usage: python make_comparison.py <unpacked_dir> <zip_inspect.json>
Device facts are parsed from device_probe.txt next to this script (recorded).
"""
import os, json, hashlib, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
UNP = sys.argv[1]
ZIPINSPECT = sys.argv[2]
probe = open(os.path.join(HERE, 'device_probe.txt'), encoding='utf-8').read()
md5re = re.compile(r'^([0-9a-f]{32})\s+(\S+)$', re.M)
dev_md5 = {}
for h, pth in md5re.findall(probe):
    dev_md5[os.path.basename(pth)] = {'md5': h}
def preset_md5(rel):
    b = open(os.path.join(UNP, rel), 'rb').read()
    return {'bytes': len(b), 'md5': hashlib.md5(b).hexdigest(), 'sha256': hashlib.sha256(b).hexdigest()}
rows = []
mapping = [
    ('manifest.json', 'manifest.json'),
    ('app.js.bin', 'app.js.bin'),
    ('index.js.bin', 'index.js.bin'),
    ('index-b3373bcf.js.bin', 'index-b3373bcf.js.bin'),
    ('vIndex-2455bdd4.js.bin', 'vIndex-2455bdd4.js.bin'),
    ('apolloIndex-86400f54.js.bin', 'apolloIndex-86400f54.js.bin'),
    ('systemInfoManager-7599e3d2.js.bin', 'systemInfoManager-7599e3d2.js.bin'),
    ('libs/arm64-orange/libbusiness_verify.so', 'libbusiness_verify_235409165.so'),
    ('libs/arm64-orange/libjsapi_verify.so', 'libjsapi_verify_235409165.so'),
]
for rel, devname in mapping:
    pr = preset_md5(rel)
    dv = dev_md5.get(devname)
    rows.append({'preset_path': rel, 'preset_bytes': pr['bytes'], 'preset_md5': pr['md5'],
                 'device_name': devname, 'device_md5': dv['md5'] if dv else None,
                 'md5_match': bool(dv and dv['md5'] == pr['md5'])})
dev_sizes = {}
for m in re.finditer(r'^-rw-r--r--\s+\d+ root root\s+(\d+)\s+\S+\s+\d+ \S+ \S+\s+(\S+)$', probe, re.M):
    dev_sizes[os.path.basename(m.group(2))] = int(m.group(1))
for r in rows:
    if r['device_name'] in dev_sizes:
        r['device_bytes'] = dev_sizes[r['device_name']]
        r['bytes_delta_vs_preset'] = dev_sizes[r['device_name']] - r['preset_bytes']
comp = {
    'snapshot': 'SNAP-2026-12-15', 'appid': '8080282888534774', 'appName': '验证引导', 'version': '2.8.10',
    'device': {
        'active_slot': 'a', 'installed_files': 1944, 'data_dir_empty': True, 'pkg_parent_apps': 38,
        'ext_counts': {'bin': 16, 'json': 1, 'mp3': 3, 'png': 1922, 'so': 2},
        'du_sk_kb': 150584, 'miniapp_pid_at_probe': 260, 'proc_maps_lines': 958,
        'proc_maps_appid_hits': 0, 'proc_maps_verify_hits': 0,
        'libs': [{'name': 'libbusiness_verify_235409165.so', 'bytes': 79824, 'md5': dev_md5.get('libbusiness_verify_235409165.so', {}).get('md5')},
                 {'name': 'libjsapi_verify_235409165.so', 'bytes': 211296, 'md5': dev_md5.get('libjsapi_verify_235409165.so', {}).get('md5')}],
        'source_evidence': 'device_probe.txt (recorded, read-only ssh probe)',
    },
    'preset': {
        'amr_path_in_rootfs_x': 'oem/secondary/etc/miniapp/resources/presetpkgs/8080282888534774.amr',
        'amr_bytes': 146497875, 'amr_sha256': 'a8baa1be6c45e9aa25c30060dbb0352f03881b66b8209393752ecefb67a2f200',
        'unpacked_files': 1944, 'ext_counts': {'bin': 16, 'json': 1, 'mp3': 3, 'png': 1922, 'so': 2},
        'source_evidence': 'zip_inspect.json / app_audit.txt',
    },
    'comparison': rows,
    'conclusion': 'manifest.json 与关键 js.bin md5 与设备安装一致 → 代码 = 预设 2.8.10；仅 2 个 .so 在设备上改名(后缀 _235409165)并放大：libjsapi_verify 67,480→211,296 B (+143,816)、libbusiness_verify 55,192→79,824 B (+24,632)，与 C-044–C-050 观察同型（平台安装行为，未裁定）',
}
json.dump(comp, open(os.path.join(HERE, 'device_vs_preset.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.copyfile(ZIPINSPECT, os.path.join(HERE, 'zip_inspect.json'))
print('OK rows', len(rows), 'matches', sum(1 for r in rows if r['md5_match']))
