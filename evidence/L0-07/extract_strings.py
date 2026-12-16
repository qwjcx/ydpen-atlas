import re, os, hashlib
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EV = os.path.join(REPO, 'evidence', 'L0-07')
RAW = os.path.join(EV, 'rawtree')
INV = {x['p']: x for x in __import__('json').load(open(os.path.join(REPO,'inventory.json'),encoding='utf-8'))['items']}
SPEC = [
 ('usr/bin/input-event-daemon', r'UNKNOWN|Idle|reload input config|/etc/input-event|Keys|Idle|Extend|InputSh|exlisten|inputlisten|hall_down|Start listening|idle reset|idle_event|key_event|switch_event|/dev/input/by-path/led_control|/dev/input/event%d|struct extend_events|struct inputlisten_events|^POWER$|^VOLUMEUP$|^VOLUMEDOWN$|^MUTE$|^SLEEP$|^SCREENLOCK$|^SCREEN$|^POWER2$|^KEYBOARD$|^SUSPEND$|input-event-daemon 0.1.3'),
 ('usr/bin/hal-key', r'.'),
 ('usr/bin/hal-gsensor', r'.'),
 ('usr/bin/hal-led', r'.'),
 ('usr/bin/input_subsytem_monitor', r'.'),
 ('usr/bin/send_event', r'button_name|press|release|slip|camera|led_control|gpio-keys|asr|adc-keys|menu|touch|screen_off|fake-keys|rk8xx_pwrkey|preview|/dev/input/event%d|used :'),
 ('usr/lib/libydhal_devices.so', r'hal_key|hal_led|hal_gsensor|gsensor_|key_id|key_code|hall_key|volume_up|volume_down|power_key|home_key|head_key|play_key|back_key|forward_key|preview_key|hal_key_config|/dev/input/by-path/%s|/dev/input/event%d|/dev/input/by-path/fake-keys|hall_down|Invalid hall|/sys/kernel/gsensor/|/proc/bus/input/devices|read gsensor|yd_gsensor_mgr|/sys/class/power_supply/(battery|ac)/|/sys/class/extcon|/sys/class/gpio/gpio120|yd_hal_fake_keys_event|yd_hal_screen_'),
 ('system/lib/modules/fake_keys.ko', r'.'),
 ('system/lib/modules/gs-da267.ko', r'MIR3DA|gsensor|mir3da|gs_mir3da|gs_da267|axis_data|cali_data|report_active|report_frequency|wake_enable|threshold|reg_data|primary_offset|chip_id|proc|layout|irq|vermagic|description=|author=|name=gs_da267'),
 ('system/lib/modules/hynitron_touch.ko', r'HYN|hyn_|hynitron|input_|touch|cst3|firmware|esd|proc|sysfs|vermagic|description=|name=hynitron'),
]
out = ['# L0-07 二进制/模块 ASCII 字符串摘录（由 rawtree 副本提取；副本用 inventory sha256 校验一致后未保留）',
       '# 提取方式: python re.finditer(rb"[ -~]{4,}") + 关键字过滤；行格式: <path> | size | sha256 | 命中串以 " | " 连接', '']
for rel, pat in SPEC:
    data = open(os.path.join(RAW, rel), 'rb').read()
    h = hashlib.sha256(data).hexdigest()
    invh = INV.get(rel, {}).get('h')
    ss = [m.group().decode('ascii') for m in re.finditer(rb'[ -~]{4,}', data)]
    if pat != '.':
        rx = re.compile(pat)
        hit = [s for s in ss if rx.search(s)]
    else:
        hit = ss
    out.append(f'===== {rel} | {len(data)} B | sha256={h} | inventory_match={h==invh} | strings={len(ss)} hits={len(hit)} =====')
    out.append(' | '.join(hit))
    out.append('')
open(os.path.join(EV, 'out6_binary_strings.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
print('written', sum(1 for _ in open(os.path.join(EV,'out6_binary_strings.txt'),encoding='utf-8')))