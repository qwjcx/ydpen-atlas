#!/usr/bin/env python3
# L3-06 audio front-end: ELF scan over erofs unpack tree (read-only).
# Output TSV: path, size, sha256, machine, etype, soname, NEEDED(;), dynsym_total, defined, undefined
import os, sys, struct, hashlib, json, re

ROOT = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get('L306_ROOT', '')).rstrip('/')
if not ROOT or not os.path.isdir(ROOT):
    sys.exit('usage: elfscan_server.py <rootfs_x_dir>  (or set L306_ROOT)')
OUT = '/tmp/l306_elfscan.tsv'
AUDIO_EXPORTS = '/tmp/l306_audio_exports.json'
AUDIO_RE = re.compile(r'(speex|opus|flac|libmad|sndfile|asound|alsa-lib|alsa/|rockaa|rkaudio|ytts|soundplayer|soundrecord|afe_lim|player_lim|ydhal_devices|/SoundPlayer$|/SoundRecord$|libogg|libvorbis|libmp3lame|libmpg123|libfaad|libsbc|libout123|libsox\.|libavcodec|libavformat|libavutil|libswresample|libavresample|libavfilter|libavdevice|libswscale|libatopology|libpulse|libfluidsynth|bluealsa)', re.I)

def u16(b,o): return struct.unpack_from('<H',b,o)[0]
def u32(b,o): return struct.unpack_from('<I',b,o)[0]
def u64(b,o): return struct.unpack_from('<Q',b,o)[0]

def parse(data):
    if data[:4] != b'\x7fELF': return None
    cls = data[4]; endian = data[5]
    if cls != 2 or endian != 1: return {'class': cls, 'endian': endian}
    e_type = u16(data,16); e_machine = u16(data,18)
    e_shoff = u64(data,40); e_shentsize = u16(data,58); e_shnum = u16(data,60); e_shstrndx = u16(data,62)
    if e_shoff == 0 or e_shnum == 0: return {'type': e_type, 'machine': e_machine, 'secs': 0}
    secs = []
    for i in range(e_shnum):
        off = e_shoff + i*e_shentsize
        if off+64 > len(data): break
        name, typ, flags, addr, offset, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', data, off)
        secs.append((name, typ, offset, size, link, entsize))
    if e_shstrndx >= len(secs): shstr = b''
    else:
        s = secs[e_shstrndx]; shstr = data[s[2]:s[2]+s[3]]
    def nm(n):
        e = shstr.find(b'\0', n)
        return shstr[n:e if e>=0 else None].decode('latin1')
    byname = {}
    for i,s in enumerate(secs):
        byname[nm(s[0])] = s
    soname = ''
    needed = []
    dyn = byname.get('.dynamic')
    if dyn:
        link = dyn[4] if dyn[4] < len(secs) else None
        if link is not None:
            st = secs[link]; strtab = data[st[2]:st[2]+st[3]]
            for j in range(0, dyn[3], 16):
                if dyn[2]+j+16 > len(data): break
                tag, val = struct.unpack_from('<qQ', data, dyn[2]+j)
                if tag == 0: break
                if tag == 1:
                    e = strtab.find(b'\0', val); needed.append(strtab[val:e if e>=0 else None].decode('latin1'))
                elif tag == 14:
                    e = strtab.find(b'\0', val); soname = strtab[val:e if e>=0 else None].decode('latin1')
    syms = byname.get('.dynsym')
    exported = []; imported = []; ntotal = 0
    if syms:
        link = syms[4]
        st = secs[link]; strtab = data[st[2]:st[2]+st[3]]
        entsize = syms[5] or 24
        for j in range(0, syms[3], entsize):
            if syms[2]+j+24 > len(data): break
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', data, syms[2]+j)
            if st_name == 0: continue
            e = strtab.find(b'\0', st_name)
            name = strtab[st_name:e if e>=0 else None].decode('latin1')
            ntotal += 1
            bind = st_info >> 4
            if st_shndx != 0:
                exported.append(name)
            else:
                imported.append(name)
    return {'type': e_type, 'machine': e_machine, 'soname': soname, 'needed': needed,
            'dynsym_total': ntotal, 'exported': exported, 'imported': imported}

rows = []
audio = {}
for dp, dn, fn in os.walk(ROOT):
    for f in fn:
        p = os.path.join(dp, f)
        if os.path.islink(p): continue
        try:
            with open(p, 'rb') as fh:
                head = fh.read(4)
                if head != b'\x7fELF': continue
                data = fh.read()
        except Exception as e:
            continue
        rp = p[len(ROOT)+1:]
        info = parse(head + data)
        if info is None or 'exported' not in info:
            rows.append('\t'.join([rp, str(os.path.getsize(p)), '', '', '', '', '', '0', '0', '0']))
            continue
        h = hashlib.sha256(head + data).hexdigest()
        rows.append('\t'.join([rp, str(len(head)+len(data)), h, str(info['machine']), str(info['type']),
                               info['soname'], ';'.join(info['needed']), str(info['dynsym_total']),
                               str(len(info['exported'])), str(len(info['imported']))]))
        ap = AUDIO_RE.search(rp)
        if ap:
            audio[rp] = {'size': len(head)+len(data), 'sha256': h, 'soname': info['soname'],
                         'needed': info['needed'], 'exported': info['exported'], 'imported': info['imported']}

rows.sort()
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('path\tsize\tsha256\tmachine\tetype\tsoname\tneeded\tdynsym_total\tdefined\tundefined\n')
    f.write('\n'.join(rows) + '\n')
with open(AUDIO_EXPORTS, 'w', encoding='utf-8') as f:
    json.dump(audio, f, ensure_ascii=False)
print('elf files', len(rows), 'audio files', len(audio))
