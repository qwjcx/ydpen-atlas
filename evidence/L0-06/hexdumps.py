import os, hashlib
t = os.path.join(os.environ['TEMP'],'l006_extract','oem','YoudaoDictPen','output','configs')
for f in ['youdao_afe_lim.bin','audiogain/youdao_player_lim.bin','bf.bin']:
    p = os.path.join(t, f.replace('/', os.sep))
    b = open(p,'rb').read()
    print('===', f, len(b), hashlib.sha256(b).hexdigest())
    for i in range(0, len(b), 16):
        chunk = b[i:i+16]
        print('%04x  %-48s |%s|' % (i, ' '.join('%02x'%c for c in chunk), ''.join(chr(c) if 32<=c<127 else '.' for c in chunk)))