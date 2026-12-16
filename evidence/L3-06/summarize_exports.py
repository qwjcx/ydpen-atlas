# -*- coding: utf-8 -*-
import os, csv, collections
HERE = os.path.dirname(os.path.abspath(__file__))
E = os.path.join(HERE, 'exports')
def load(n):
    rows = list(csv.DictReader(open(os.path.join(E, n + '.exports.tsv'), encoding='utf-8'), delimiter='\t'))
    return rows
def groups(names, rules):
    c = collections.Counter()
    for nm in names:
        hit = False
        for lab, rx in rules:
            if rx.search(nm): c[lab] += 1; hit = True; break
        if not hit: c['other'] += 1
    return c
out = []
def p(s=''): out.append(s)
# small vendor libs: full exports
for n in ['oem_libyoudao_afe_lim.so','oem_libyoudao_player_lim.so','oem_libytts.so','alsa-lib_libasound_module_rate_speexrate.so','alsa-lib_libasound_module_pcm_rockaa.so','librkaudio_effect_eqdrc.so']:
    r = load(n); p('==== ' + n + ' defined=' + str(len(r)))
    for row in r: p('  %-7s %-7s %s' % (row['bind'], row['type'], row['name']))
# codec libs: all exports grouped by module prefix, plus full list of top-level
for n in ['libspeex.so.1.5.1','libopus.so.0.8.0','libFLAC.so.8.3.0','libFLAC++.so.6.3.0','libmad.so.0.2.1','libsndfile.so.1.0.31','libogg.so.0.8.5','libvorbis.so.0.4.9','libvorbisfile.so.3.3.8','libvorbisenc.so.2.0.12','libmpg123.so.0.44.12','libmp3lame.so.0.0.0','libfaad.so.2.0.0','libsbc.so.1.3.0','libout123.so.0.2.2']:
    r = load(n); names = [x['name'] for x in r]
    p('==== ' + n + ' defined=' + str(len(r)))
    p('  ' + ' | '.join(names[:70]))
    if len(names) > 70: p('  ... (' + str(len(names)-70) + ' more in exports tsv)')
for n in ['libasound.so.2.0.0','librockaa.so','libydhal_devices.so','oem_libyddal_common_soundplayer.so','oem_libyddal_common_soundrecord.so']:
    r = load(n); p('==== ' + n + ' defined=' + str(len(r)))
    if 'libasound' in n:
        rules = [(k, __import__('re').compile('^' + k)) for k in ['snd_pcm_plugin','snd_pcm_extplug','snd_pcm_ioplug','snd_pcm','snd_ctl','snd_config','snd_hwdep','snd_rawmidi','snd_seq','snd_timer','snd_mixer','snd_ump','snd_use_case','snd_device_name','snd_dl','snd_lib','snd_async','snd_global','snd_local','snd_input','snd_output','snd_pcm_hook','__snd']]
        c = groups([x['name'] for x in r], rules)
        for k,v in c.most_common(): p('  %-20s %d' % (k,v))
        for k in ['snd_pcm_open','snd_pcm_writei','snd_pcm_readi','snd_pcm_hw_params','snd_pcm_sw_params','snd_pcm_set_params','snd_pcm_get_params','snd_pcm_start','snd_pcm_drain','snd_pcm_drop','snd_pcm_prepare','snd_pcm_close','snd_pcm_recover','snd_pcm_wait','snd_pcm_poll_descriptors','snd_ctl_open','snd_ctl_elem_read','snd_ctl_elem_write','snd_ctl_elem_info','snd_ctl_elem_list','snd_config_search','snd_config_update','snd_config_update_free_global','snd_device_name_hint']:
            p('  HAS ' + k if any(x['name']==k for x in r) else '  MISSING ' + k)
    else:
        p('  ' + ' | '.join(x['name'][:90] for x in r[:120]))
open(os.path.join(HERE,'out9_exports_groups.txt'),'w',encoding='utf-8').write('\n'.join(out)+'\n')
print('lines', len(out))