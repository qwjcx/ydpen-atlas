import re
src = 'fw_dump/meta/dmesg.txt'
out = 'ydpen-atlas/evidence/L0-06/out10_dmesg_audio_snapshot.txt'
lines = open(src, encoding='utf-8', errors='replace').read().splitlines()
pat = re.compile(r'rk817-codec|sai|asoc|pdm|i2s|alsa|sound|snd|codec|audio', re.I)
skip = re.compile(r'rk817-bat|rk817-battery|rk817-charger|rk817_bat')
sel = [(i+1, l) for i, l in enumerate(lines) if pat.search(l) and not skip.search(l)]
o = ['# 来源: fw_dump/meta/dmesg.txt（SNAP-2026-12-15 快照；行号指原文件）', '# 过滤: rk817-codec|sai|asoc|pdm|i2s|alsa|sound|snd|codec|audio；排除 rk817-bat/battery/charger', '', 'total dmesg lines=%d；命中 %d 行' % (len(lines), len(sel)), '']
for n, l in sel: o.append('L%d: %s' % (n, l))
open(out, 'w', encoding='utf-8', newline='\n').write('\n'.join(o) + '\n')
print('\n'.join(o))