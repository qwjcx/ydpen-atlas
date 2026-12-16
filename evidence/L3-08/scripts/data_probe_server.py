import os,hashlib,struct,sys
ROOT=os.environ.get('ROOTFS','rootfs_x')
def info(rel,head=96):
    p=os.path.join(ROOT,rel)
    if not os.path.exists(p): print('MISSING',rel); return
    st=os.stat(p); h=hashlib.sha256()
    with open(p,'rb') as f:
        first=f.read(head); f.seek(0)
        while True:
            c=f.read(1<<20)
            if not c: break
            h.update(c)
    print(rel, 'size', st.st_size, 'sha256', h.hexdigest())
    print('  head96', first.hex())
    print('  ascii ', ''.join(chr(c) if 32<=c<127 else '.' for c in first))
for rel in ['etc/miniapp/resources/ime_res/lib/dict_pinyin.dat','etc/miniapp/resources/ime_res/lib64/dict_pinyin.dat','etc/miniapp/resources/icu/icudt56l.dat','oem/YoudaoDictPen/output/nmt/llmModel/tokenizer.txt','oem/YoudaoDictPen/output/nmt/transformer_c2e/lang_resource/Dic/jieba.dict.utf8.bin']:
    try: info(rel)
    except Exception as e: print('ERR',rel,e)
print('--- ascii strings in dict_pinyin (first 40, len>=4) ---')
import re
for rel in ['etc/miniapp/resources/ime_res/lib/dict_pinyin.dat','etc/miniapp/resources/ime_res/lib64/dict_pinyin.dat']:
    b=open(os.path.join(ROOT,rel),'rb').read()
    ss=re.findall(rb'[\x20-\x7e]{4,}',b)[:25]
    print(rel, 'ascii_hits', len(ss), [s.decode()[:40] for s in ss[:15]])
    th=re.findall(rb'(?:[\x20-\x7e][\x00]){4,}',b[:4096])[:5]
    print('  utf16le-ish', [t.decode('utf-16le','replace')[:30] for t in th])