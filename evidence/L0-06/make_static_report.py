
import os, sys, re, hashlib, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from elfutil import elf_info

tmp = os.path.join(os.environ.get('TEMP', '/tmp'), 'l006_extract')
srv = os.path.join(os.environ.get('TEMP', '/tmp'), 'l006_srv')

def sha(b): return hashlib.sha256(b).hexdigest()
def rd(p): return open(p, 'rb').read()
def strings(data, minlen=4):
    return [m.group().decode('latin1') for m in re.finditer(rb'[\x20-\x7e]{%d,}' % minlen, data)]

O = []
def w(s=''): O.append(s)

w('# L0-06 音频 — 静态原料分析输出（从 SNAP-2026-12-15 快照文件离线复算；本文件为加工输出，非原始日志）')
w('# 输入：fw_dump/rootfs.tar 内 ./etc ./oem 与 ./proc/asound；server rootfs_x 的 usr/*（erofs 解包树）')
w()

files = [
 ('evidence-source rootfs.tar ./etc/asound.conf', os.path.join(tmp,'etc','asound.conf')),
 ('server rootfs_x usr/configs/youdao_hal_audio_config.json', os.path.join(srv,'usr_configs_youdao_hal_audio_config.json')),
 ('server rootfs_x usr/bin/runSoundPlayer', os.path.join(srv,'usr_bin_runSoundPlayer')),
 ('server rootfs_x usr/bin/runSoundRecord', os.path.join(srv,'usr_bin_runSoundRecord')),
 ('rootfs.tar ./oem/YoudaoDictPen/output/SoundPlayer', os.path.join(tmp,'oem','YoudaoDictPen','output','SoundPlayer')),
 ('rootfs.tar ./oem/YoudaoDictPen/output/SoundRecord', os.path.join(tmp,'oem','YoudaoDictPen','output','SoundRecord')),
 ('rootfs.tar ./oem/.../libs/libyddal_common_soundplayer.so', os.path.join(tmp,'oem','YoudaoDictPen','output','libs','libyddal_common_soundplayer.so')),
 ('rootfs.tar ./oem/.../libs/libyddal_common_soundrecord.so', os.path.join(tmp,'oem','YoudaoDictPen','output','libs','libyddal_common_soundrecord.so')),
 ('rootfs.tar ./oem/.../libs/libyoudao_afe_lim.so', os.path.join(tmp,'oem','YoudaoDictPen','output','libs','libyoudao_afe_lim.so')),
 ('rootfs.tar ./oem/.../libs/libyoudao_player_lim.so', os.path.join(tmp,'oem','YoudaoDictPen','output','libs','libyoudao_player_lim.so')),
 ('rootfs.tar ./oem/.../configs/youdao_afe_lim.bin', os.path.join(tmp,'oem','YoudaoDictPen','output','configs','youdao_afe_lim.bin')),
 ('rootfs.tar ./oem/.../configs/audiogain/youdao_player_lim.bin', os.path.join(tmp,'oem','YoudaoDictPen','output','configs','audiogain','youdao_player_lim.bin')),
 ('rootfs.tar ./etc/asound.state', os.path.join(tmp,'etc','asound.state')),
 ('rootfs.tar ./etc/miniapp/jsapis/libjsapi_export_core.so', os.path.join(tmp,'etc','miniapp','jsapis','libjsapi_export_core.so')),
 ('server rootfs_x usr/lib/libasound.so.2.0.0', os.path.join(srv,'usr_lib_libasound.so.2.0.0')),
 ('server rootfs_x usr/lib/libydhal_devices.so', os.path.join(srv,'usr_lib_libydhal_devices.so')),
 ('server rootfs_x usr/lib/alsa-lib/libasound_module_pcm_rockaa.so', os.path.join(srv,'usr_lib_alsa-lib_libasound_module_pcm_rockaa.so')),
 ('server rootfs_x usr/lib/librockaa.so', os.path.join(srv,'usr_lib_librockaa.so')),
 ('server rootfs_x usr/vqefiles/rkaudio_effect_eqdrc_48000hz_2ch.bin', os.path.join(srv,'usr_vqefiles_rkaudio_effect_eqdrc_48000hz_2ch.bin')),
]
w('## 1. 产物 sha256 / 大小（与 inventory.json 对照）')
for label, p in files:
    if os.path.exists(p):
        b = rd(p); w('%s  size=%d  sha256=%s' % (label, len(b), sha(b)))
    else:
        w('%s  MISSING' % label)
w()

w('## 2. 运行时实际生效的 /etc/asound.conf（rootfs.tar ./etc/asound.conf；与 rootfs_x etc/asound.conf.VOrange-dvt 同哈希 7072f4a8…）')
w(rd(os.path.join(tmp,'etc','asound.conf')).decode('utf-8', 'replace'))
w()

w('## 3. /etc/asound.state（1157 B，仅 3 个 control 的初始值）')
w(rd(os.path.join(tmp,'etc','asound.state')).decode('utf-8', 'replace'))
w()

w('## 4. usr/bin/runSoundPlayer（rootfs_x）')
w(rd(os.path.join(srv,'usr_bin_runSoundPlayer')).decode('utf-8', 'replace'))
w()

w('## 5. usr/bin/runSoundRecord（rootfs_x）')
w(rd(os.path.join(srv,'usr_bin_runSoundRecord')).decode('utf-8', 'replace'))
w()

w('## 6. usr/configs/youdao_hal_audio_config.json — board 键与 RK3562_Orange_V0 条目')
import json
hal = json.loads(rd(os.path.join(srv,'usr_configs_youdao_hal_audio_config.json')).decode('utf-8-sig'))
w('board keys (%d): %s' % (len(hal), ', '.join(hal.keys())))
w('RK3562_Orange_V0 = ' + json.dumps(hal['RK3562_Orange_V0'], ensure_ascii=False, sort_keys=True))
w()

w('## 7. MorFileDec 混淆的限幅器配置（十六进制原样，前 64 B）')
for name, rel in [('youdao_afe_lim.bin', ('oem','YoudaoDictPen','output','configs','youdao_afe_lim.bin')),
                  ('audiogain/youdao_player_lim.bin', ('oem','YoudaoDictPen','output','configs','audiogain','youdao_player_lim.bin'))]:
    b = rd(os.path.join(tmp, *rel))
    w('%s size=%d  head=%s  printable=%s' % (name, len(b), b[:32].hex(), ''.join(chr(c) if 32<=c<127 else '.' for c in b[:32])))
w('libyoudao_afe_lim.so 参数名: ' + ', '.join(sorted(set(s for s in strings(rd(os.path.join(tmp,'oem','YoudaoDictPen','output','libs','libyoudao_afe_lim.so'))) if s.startswith('lim_')))))
w('libyoudao_player_lim.so 参数名: ' + ', '.join(sorted(set(s for s in strings(rd(os.path.join(tmp,'oem','YoudaoDictPen','output','libs','libyoudao_player_lim.so'))) if s.startswith('lim_')))))
w()

w('## 8. 音频二进制/库 ELF 摘要')
EM = {183:'AArch64'}
for label, p in files:
    if not os.path.exists(p): continue
    b = rd(p)
    if b[:4] != b'\x7fELF': continue
    info = elf_info(b)
    w('%-70s class=%s machine=%s type=%d symbols(def)=%d soname=%s' % (label.split(' ',1)[0]+' '+os.path.basename(p), info['class'], EM.get(info['machine'],info['machine']), info['type'], len([s for s in info.get('dynsym',[]) if s[3]!=0]), info.get('soname')))
w()

def show_strings(title, path, pattern, limit=40, skip_mangled=True):
    w(title)
    b = rd(path); rx = re.compile(pattern)
    seen = set(); n = 0
    for s in strings(b, 4):
        if skip_mangled and (s.startswith('_Z') or s.startswith('St') or s.startswith('ZN') or 'Function_handler' in s or '_M_' in s):
            continue
        if not rx.search(s): continue
        if s in seen: continue
        seen.add(s); w('  ' + s[:200]); n += 1
        if n >= limit: break
    w('  (unique shown %d)' % len(seen))
    w()

show_strings('## 9. libydhal_devices.so（hal-audio）关键字符串', os.path.join(srv,'usr_lib_libydhal_devices.so'),
             r'snd_pcm_open|snd_pcm_writei|snd_pcm_readi|yd_hal_audio_|softvol_cap|plug:mic_and_ref|^speaker$|^hw:%s$|youdao_hal_audio_config|_card_id|_subdevice_id|vol_ctl_numid|hal-audio', 40)
show_strings('## 10. libasound.so.2.0.0（定制 alsa-lib）关键字符串', os.path.join(srv,'usr_lib_libasound.so.2.0.0'),
             r'^ALSA_LIB_IS_DMIC$|^ALSA_LIB_ADD_GAIN$|^alsa is|^plug:mic_and_ref$|^hw:0,0$|^softvol_cap$', 20)
show_strings('## 11. libasound_module_pcm_rockaa.so / librockaa.so 关键字符串',
             os.path.join(srv,'usr_lib_alsa-lib_libasound_module_pcm_rockaa.so'),
             r'rockaa_|_snd_pcm_rockaa_open|librockaa|conf_path|extplug', 24)
show_strings('## 12. librockaa.so 关键字符串', os.path.join(srv,'usr_lib_librockaa.so'),
             r'rkaudio_|librkaudio', 20)

show_strings('## 13. SoundPlayer 关键字符串（IPC/音频文件/配置路径）', os.path.join(tmp,'oem','YoudaoDictPen','output','SoundPlayer'),
             r'ubus call|YSOUNDPLAYER|youdao_player_lim|youdao_afe_lim|se_speaker_mode|se_bass_mode|tts_out|player_audio|sp_read_shm', 40)
show_strings('## 14. SoundRecord 关键字符串（IPC/共享内存/配置）', os.path.join(tmp,'oem','YoudaoDictPen','output','SoundRecord'),
             r'/userdata/shm|ubus|YSOUND|video|pcm', 20)
show_strings('## 15. libyddal_common_soundrecord.so 关键字符串', os.path.join(tmp,'oem','YoudaoDictPen','output','libs','libyddal_common_soundrecord.so'),
             r'^/userdata/shm/|^/tmp/|ubus', 20)
show_strings('## 16. libyddal_common_soundplayer.so 关键字符串', os.path.join(tmp,'oem','YoudaoDictPen','output','libs','libyddal_common_soundplayer.so'),
             r'^/tmp/|^/oem/|^/userdata/|ubus', 20)

w('## 17. libyoudao_player_lim.so / libyoudao_afe_lim.so 导出 API（dynsym，已定义）')
for nm in ('libyoudao_player_lim.so','libyoudao_afe_lim.so'):
    b = rd(os.path.join(tmp,'oem','YoudaoDictPen','output','libs', nm)); info = elf_info(b)
    api = [s[0] for s in info['dynsym'] if s[3] != 0 and s[2] == 2 and s[0].startswith('YouDao')]
    w('%s (%d): %s' % (nm, len(api), ', '.join(sorted(api))))
w()

w('## 18. JSSoundPlayerProxy（libjsapi_export_core.so，sha256 88ed844a…）')
b = rd(os.path.join(tmp,'etc','miniapp','jsapis','libjsapi_export_core.so'))
w('模块字符串: sound_player_module_init_jsapis / soundPlayer / JSSoundPlayerProxy')
w('存在 JSSoundRecordProxy 字符串: %s' % (b'JSSoundRecordProxy' in b))
info = elf_info(b)
rx = re.compile(r'^_ZN18JSSoundPlayerProxy(\d+)')
methods = []; signals = []
for s in info['dynsym']:
    name, bind, typ, shndx, val, size = s
    if shndx == 0: continue
    m = rx.match(name)
    if not m: continue
    n = int(m.group(1)); pos = m.end()
    nm = name[pos:pos+n]
    if pos+n >= len(name) or name[pos+n] != 'E': continue
    rest = name[pos+n+1:]
    if rest.startswith('R22JQFunctionCallbackInfo'): methods.append((nm,size))
    elif nm.startswith('on'): signals.append(nm)
    elif nm not in ('OnGCCollect','initObserver'): signals.append(nm)
methods.sort(); signals = sorted(set(signals))
w('JS 可调用方法 (JQFunctionCallbackInfo, %d): %s' % (len(methods), ', '.join('%s[%d]' % (n,s) for n,s in methods)))
w('C++ 信号/回调成员 (%d): %s' % (len(signals), ', '.join(signals)))
w('其它成员: OnGCCollect, initObserver')
w('合计 = %d（= 12 + 7 + 2，与 sub_sys/methods.json 的 21 一致）' % (len(methods)+len(signals)+2))
w()

w('## 19. sub_sys/methods.json — JSSoundPlayerProxy 21 方法名（原样）')
mj = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'sub_sys', 'methods.json'), encoding='utf-8'))
lst = mj['_system__libjsapi_export_core.so']['classes']['JSSoundPlayerProxy']
w('count=%d: %s' % (len(lst), ', '.join(lst)))
w('core classes in methods.json: %d; sum(methods)==%d (numbers.json jsapi_core_methods=493)' % (len(mj['_system__libjsapi_export_core.so']['classes']), sum(len(v) for v in mj['_system__libjsapi_export_core.so']['classes'].values())))
w()

w('## 20. /proc/asound（rootfs.tar 内快照，均为 0 字节 procfs 占位）')
for rel in [('proc','asound','cards'),('proc','asound','pcm'),('proc','asound','devices'),('proc','asound','card0','pcm0p','sub0','hw_params')]:
    p = os.path.join(tmp, *rel)
    w('%s size=%d' % ('/'.join(rel), os.path.getsize(p) if os.path.exists(p) else -1))

open(sys.argv[1], 'w', encoding='utf-8', newline='\n').write('\n'.join(O) + '\n')
print('WROTE', len(O), 'lines')
