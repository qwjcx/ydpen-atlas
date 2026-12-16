import os, re, hashlib, struct
import os
ROOT=os.environ['ROOTFS_X']
N=ROOT+'/oem/YoudaoDictPen/output/nmt'
def sha(p):
    h=hashlib.sha256(); h.update(open(p,'rb').read()); return h.hexdigest()
files=['transformer_c2e/model.cfg','transformer_c2e/checklist','transformer_c2e/bpe_exclude.voc','transformer_c2e/model-140000-qsh64.bin','transformer_c2e/en.vocab.bin','transformer_c2e/cnen.codec.bin','transformer_c2e/truecase.vocab.bin','transformer_c2e/lang_resource/Dic/jieba.dict.utf8.bin','transformer_e2c/model.bin','transformer_e2c/model.dat']
print('## 03_headers (SNAP-2026-12-15, relative to oem/YoudaoDictPen/output/nmt/)')
for rel in files:
    p=os.path.join(N,rel); d=open(p,'rb').read()
    print()
    print('===',rel,'size',len(d),'sha256',sha(p))
    print('first64_hex',d[:64].hex(' '))
    print('first64_ascii',''.join(chr(c) if 32<=c<127 else '.' for c in d[:64]))
    if rel.endswith('model-140000-qsh64.bin'):
        print('u32[0]=%d (0x%x), byte[4]=0x%02x, magic_88YBB at %d, YBBENC at %d' % (struct.unpack_from('<I',d,0)[0], struct.unpack_from('<I',d,0)[0], d[4], d.find(b'\x88YBB'), d.find(b'YBBENC')))
        for kw in [b'map<str, pair<int,int>>',b'vec<str>',b'vec< pair<int,int>>',b'atnaofsh']:
            print('  tag',repr(kw.decode()),'at',d.find(kw))
    if rel=='transformer_e2c/model.dat':
        print('u32[0]=%d (0x%x), magic_88YBB at %d, YBBENCI at %d' % (struct.unpack_from('<I',d,0)[0], struct.unpack_from('<I',d,0)[0], d.find(b'\x88YBB'), d.find(b'YBBENCI')))
    if rel=='transformer_e2c/model.bin':
        print('u32[0]=%d (0x%x), 0xff bytes [4:24]=%d, magic_88YBB at %d, YBBENCI at %d' % (struct.unpack_from('<I',d,0)[0], struct.unpack_from('<I',d,0)[0], d[4:24].count(0xff), d.find(b'\x88YBB'), d.find(b'YBBENCI')))
# e2c shared prefix
mb=open(os.path.join(N,'transformer_e2c/model.bin'),'rb').read(); md=open(os.path.join(N,'transformer_e2c/model.dat'),'rb').read()
i=0
while md[4+i]==mb[24+i]: i+=1
print()
print('=== e2c compare: align model.dat[4:] with model.bin[24:]')
print('common_prefix_bytes=%d; first_diff at md offset %d / mb offset %d' % (i, 4+i, 24+i))
print('model.dat[%d:%d]=%s' % (4+i,4+i+8,md[4+i:4+i+8].hex(' ')))
print('model.bin[%d:%d]=%s' % (24+i,24+i+8,mb[24+i:24+i+8].hex(' ')))
# entropy proxy: byte histogram of payload after first 4096
import math, collections
for rel in ['transformer_c2e/model-140000-qsh64.bin','transformer_e2c/model.bin','transformer_e2c/model.dat']:
    d=open(os.path.join(N,rel),'rb').read()
    s=d[4096:4096+262144]; c=collections.Counter(s); H=-sum(v/len(s)*math.log2(v/len(s)) for v in c.values())
    print('payload_entropy_bits_per_byte %s = %.3f (sample 262144 B from offset 4096)' % (rel, H))