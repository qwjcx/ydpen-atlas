import struct, os, re, json, hashlib
import os
ROOT=os.environ['ROOTFS_X']
N=ROOT+'/oem/YoudaoDictPen/output/nmt/transformer_c2e'
def u32(b,o): return struct.unpack_from('<I',b,o)[0]
def sha(p):
    h=hashlib.sha256(); h.update(open(p,'rb').read()); return h.hexdigest()
def analyze(name, off_start, count, blob_start, blob_end):
    p=os.path.join(N,name); b=open(p,'rb').read()
    arr=[u32(b,off_start+4*k) for k in range(count)]
    blob=b[blob_start:blob_end]
    toks=[];
    prev=0
    for v in arr[:14]:
        toks.append(blob[prev:v].decode('utf-8','replace')); prev=v
    last=[]; prev=arr[-8] if count>8 else 0
    for v in arr[-8:]:
        last.append(blob[prev:v].decode('utf-8','replace') if v<=len(blob) else None); prev=v
    return {'file':name,'size':len(b),'sha256':sha(p),'header16_hex':b[:16].hex(' '),
            'tags_in_header':[t.decode() for t in [b'vocab.id2word',b'vocab.word2id',b'bpe_codecs',b'meta_map',b'map<str, pair<int,int>>',b'vec<str>',b'vec< pair<int,int>>'] if t in b[:300]],
            'offsets_array':{'start':off_start,'entries':count,'first8':arr[:8],'last8':arr[-8:],'strictly_nondecreasing':all(arr[i]>=arr[i-1] for i in range(1,len(arr))),'violations':sum(1 for i in range(1,len(arr)) if arr[i]<arr[i-1])},
            'id2word_blob':{'start':blob_start,'end':blob_end,'length':blob_end-blob_start},'first_tokens':toks,'last_tokens':last}
out={}
b=open(os.path.join(N,'en.vocab.bin'),'rb').read()
out['en.vocab.bin']=analyze('en.vocab.bin',262,76296,305446,305446+471827)
b=open(os.path.join(N,'truecase.vocab.bin'),'rb').read()
out['truecase.vocab.bin']=analyze('truecase.vocab.bin',262,144,838,838+2285)
c=open(os.path.join(N,'cnen.codec.bin'),'rb').read()
ca=[u32(c,302+4*k) for k in range(64000)]
out['cnen.codec.bin']={'file':'cnen.codec.bin','size':len(c),'sha256':sha(os.path.join(N,'cnen.codec.bin')),'header16_hex':c[:16].hex(' '),'tags_in_header':['bpe_codecs','meta_map','map<str, pair<int,int>>','map<str,int>','vec<str>','vec< pair<int,int>>'],'u32_at_298':u32(c,298),'offsets_array':{'start':302,'entries':64000,'first8':ca[:8],'last8':ca[-8:],'strictly_nondecreasing':all(ca[i]>=ca[i-1] for i in range(1,len(ca))),'violations':sum(1 for i in range(1,len(ca)) if ca[i]<ca[i-1])},'first_ascii_blob':{'start':256302,'end':634349},'scope_note':'偏移表覆盖范围大于首个 ASCII 串区，第二段用途未解码' }
print(json.dumps(out,ensure_ascii=False,indent=1))