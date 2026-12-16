import json, re, os, hashlib, sys
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EV = os.path.join(REPO, 'evidence', 'L0-07')
RAW = os.path.join(EV, 'rawtree')
INV = json.load(open(os.path.join(REPO,'inventory.json'), encoding='utf-8'))
ITEMS = {x['p']: x for x in INV['items']}

def w(name, text):
    open(os.path.join(EV,name),'w',encoding='utf-8',newline='\n').write(text)

# ---------- out2: snapshot dmesg filter ----------
pats = re.compile(r'input: |led_control_probe|\[HYN\]|\[MIR3DA\] (mir3da_dev_init|interrupt index|laytou |Found Gsensor|Probe gsensor|mir3da chip info|Match Asic|mir3da_open_active_interrupt|mir3da_close_interrupt|gsensor_wake_status_store|mir3da_report_wakeup)|read gsensor raw data|rk817-charger|rk817_battery_probe|rk817-bat: (bat_type_res|probe init|name:|0x81|75$|get_charge_state|charge off|CHRG_CUR_SEL|rk817 driver version)|rk817-bat_get_charge_state|rk817_bat_get_charge_state|rk817-bat: rk817 driver version')
src = os.path.join(os.environ.get('YD_FW_DUMP', os.path.join(os.path.dirname(REPO),'fw_dump')), 'meta', 'dmesg.txt')
lines = open(src, encoding='utf-8', errors='replace').read().splitlines()
hit = [f'{i+1}: {ln}' for i,ln in enumerate(lines) if pats.search(ln)]
w('out2_snapshot_dmesg_filter.txt', '\n'.join([
  '# L0-07 snapshot dmesg filter (source: fw_dump/meta/dmesg.txt, snapshot SNAP-2026-12-15)',
  '# filter: '+pats.pattern,
  '# matched lines: %d / %d' % (len(hit), len(lines)), '' ] + hit) + '\n')

# ---------- inventory table ----------
sel = []
for p in sorted(ITEMS):
    if re.match(r'etc/input-event-daemon', p) or p.startswith('etc/init.d/S99input') or p in (
      'etc/init.d/S40load_modules','etc/init.d/S01systeminit','usr/bin/load_module.sh','usr/bin/input-event-handle',
      'usr/bin/input-event-daemon','usr/bin/input_subsytem_monitor','usr/bin/run_input_event_monitor','usr/bin/input_rule.sh',
      'usr/bin/reset_input-event','usr/bin/check_stop_input_deamon_times.sh','usr/bin/runGsorChger','usr/bin/runLcdEsd',
      'usr/bin/hal-key','usr/bin/hal-gsensor','usr/bin/hal-led','usr/bin/send_event','usr/bin/evtest','usr/bin/hal-screen',
      'usr/bin/len_onoff.sh','usr/bin/freq_adj','usr/bin/system_sleep_wakeup','usr/bin/system_post_wakeup',
      'usr/configs/hal_key_config.json','usr/configs/hal_led_config.json','usr/configs/input_subsytem_monitor_config.json','usr/configs/zlog_input_evt_mon.conf',
      'system/lib/modules/fake_keys.ko','system/lib/modules/gs-da267.ko','system/lib/modules/hynitron_touch.ko',
      'usr/lib/libydhal_devices.so','usr/lib/libydhal_base.so',
      'evidence/pilot/atlas_sample/C_hw.txt'):
        x=ITEMS[p]; sel.append(f"{x['t']}\t{x['s']}\t{x.get('m','')}\t{x.get('h','')}\t{p}")
hdr = ['# L0-07 inventory.json 相关条目（t/size/mode/sha256/path）', '# source: inventory.json (rootfs_x, SNAP-2026-12-15)', '']
w('out3_inventory_relevant.txt', '\n'.join(hdr+sel)+'\n')

# ---------- out4: snapshot configs & scripts (exact bytes from rawtree) ----------
parts = []
def add(title, rel):
    data = open(os.path.join(RAW, rel),'rb').read()
    parts.append('\n===== '+title+' ('+rel+', '+str(len(data))+' B, sha256 '+hashlib.sha256(data).hexdigest()+') =====')
    parts.append(data.decode('utf-8', errors='replace'))
for rel in ['etc/input-event-daemon_Orange.conf','etc/input-event-daemon.conf',
            'etc/init.d/S99input-event-daemon','usr/bin/input-event-handle',
            'usr/bin/runGsorChger','usr/bin/runLcdEsd','usr/bin/input_rule.sh','usr/bin/reset_input-event',
            'usr/bin/check_stop_input_deamon_times.sh','usr/bin/run_input_event_monitor',
            'etc/init.d/S40load_modules','usr/bin/load_module.sh']:
    add('snapshot file', rel)
w('out4_snapshot_configs_scripts.txt', '\n'.join(['# L0-07 snapshot 关键配置与脚本原文（rootfs_x 逐字节）']+parts)+'\n')

# ---------- out5: hal config excerpts (Orange + contrast) ----------
hk = json.load(open(os.path.join(RAW,'usr/configs/hal_key_config.json')))
hl = json.load(open(os.path.join(RAW,'usr/configs/hal_led_config.json')))
hm = json.load(open(os.path.join(RAW,'usr/configs/input_subsytem_monitor_config.json')))
o = ['# L0-07 HAL 配置摘录（原文件 usr/configs/*.json, 快照 rootfs_x）','']
o.append('== hal_key_config.json : RK3562_Orange_V0 ==')
o.append(json.dumps(hk['RK3562_Orange_V0'], ensure_ascii=False, indent=2))
o.append('')
o.append('== hal_key_config.json : 有 volume_up/volume_down 的板型（对照） ==')
o.append(', '.join(k for k,v in hk.items() if 'volume_up_key_id' in v))
o.append('== hal_key_config.json : 有 hall_key_top/bottom 的板型（对照） ==')
o.append(', '.join(k for k,v in hk.items() if 'hall_key_top_id' in v))
o.append('== hal_key_config.json : 板型数 / 含各角色数 ==')
o.append(f"boards={len(hk)} power={sum('power_key_id' in v for v in hk.values())} home={sum('home_key_id' in v for v in hk.values())} head={sum('head_key_id' in v for v in hk.values())} volume_up={sum('volume_up_key_id' in v for v in hk.values())} hall_top={sum('hall_key_top_id' in v for v in hk.values())}")
o.append(''); o.append('== hal_led_config.json : RK3562_Orange_V0 ==')
o.append(json.dumps(hl['RK3562_Orange_V0'], ensure_ascii=False, indent=2))
o.append(''); o.append('== input_subsytem_monitor_config.json : RK3562_Orange_V0 ==')
o.append(json.dumps(hm['RK3562_Orange_V0'], ensure_ascii=False, indent=2))
o.append(''); o.append('== input-event-daemon_Orange.conf 关键段 ==')
conf = open(os.path.join(RAW,'etc/input-event-daemon_Orange.conf'), encoding='utf-8').read()
o.append(conf)
o.append('== /data/cfg 运行时覆盖值来自本桶 live 探针 out1（570s/600s/1200s） ==')
w('out5_hal_config_excerpts.txt', '\n'.join(o)+'\n')
print('done')